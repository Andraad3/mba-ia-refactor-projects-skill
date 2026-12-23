#!/usr/bin/env python3
"""Teste de caracterização: compara a API original com a refatorada.

Extrai a versão original do projeto do histórico git, sobe as duas versões em
diretórios temporários (bancos novos), dispara as mesmas requisições nas duas e
compara status + corpo JSON. Só usa a biblioteca padrão.

Uso:
    python3 validation/compare.py code-smells-project
    python3 validation/compare.py ecommerce-api-legacy
    python3 validation/compare.py task-manager-api

Sai com código 1 se houver alguma diferença que não esteja declarada em `expect`.
"""
import argparse
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL_COMMIT = "6d1ce62"
ADMIN_TOKEN = "token-de-teste"
ADMIN = {"X-Admin-Token": ADMIN_TOKEN}


def step(method, path, body=None, headers=None, expect=None):
    """`expect` descreve uma mudança de contrato intencional (senão, deve ser igual)."""
    return {"method": method, "path": path, "body": body, "headers": headers or {}, "expect": expect}


NO_PASSWORD = "senha/hash deixa de ser exposto na resposta"
FORMER_500 = "entrada inválida/especial causava 500 (ou erro) no original"

PRODUTO = {"nome": "Livro", "descricao": "d", "preco": 1500.0, "estoque": 5, "categoria": "livros"}
CHECKOUT = {"usr": "Gui", "eml": "gui@x.com", "pwd": "senhaforte", "c_id": 2, "card": "4111222233334444"}

PROJECTS = {
    "code-smells-project": {
        "port": 5000, "kind": "python", "start": ["python", "app.py"], "setup": [],
        "steps": [
            step("GET", "/"),
            step("GET", "/health", expect="secret_key, debug e db_path deixam de ser expostos"),
            step("GET", "/produtos"),
            step("GET", "/produtos/1"),
            step("GET", "/produtos/999"),
            step("GET", "/produtos/busca?q=Gamer"),
            step("GET", "/produtos/busca?categoria=moveis"),
            step("GET", "/produtos/busca?preco_min=100&preco_max=500"),
            step("GET", "/produtos/busca?preco_min=abc", expect=FORMER_500),
            step("GET", "/produtos/busca?q=27''", expect="aspas quebravam o SQL concatenado"),
            step("POST", "/produtos", PRODUTO),
            step("POST", "/produtos", {**PRODUTO, "nome": "Copo d'água"}, expect="aspas quebravam o SQL concatenado"),
            step("POST", "/produtos", {"nome": "x"}),
            step("POST", "/produtos", {**PRODUTO, "preco": -1}),
            step("POST", "/produtos", {**PRODUTO, "categoria": "nada"}),
            step("PUT", "/produtos/2", PRODUTO),
            step("PUT", "/produtos/999", PRODUTO),
            step("GET", "/produtos/2"),
            step("DELETE", "/produtos/3"),
            step("DELETE", "/produtos/3"),
            step("GET", "/usuarios", expect=NO_PASSWORD),
            step("GET", "/usuarios/1", expect=NO_PASSWORD),
            step("GET", "/usuarios/999"),
            step("POST", "/usuarios", {"nome": "Ana", "email": "ana@x.com", "senha": "s3nha"}),
            step("POST", "/usuarios", {"nome": "Ana"}),
            step("POST", "/login", {"email": "joao@email.com", "senha": "123456"}),
            step("POST", "/login", {"email": "ana@x.com", "senha": "s3nha"}),
            step("POST", "/login", {"email": "joao@email.com", "senha": "errada"}),
            step("POST", "/login", {"email": "admin@loja.com' --", "senha": "x"},
                 expect="bypass de login por SQL Injection fechado"),
            step("POST", "/login", {"email": "joao@email.com"}),
            step("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 2}, {"produto_id": 5, "quantidade": 1}]}),
            step("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 999}]}),
            step("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 999, "quantidade": 1}]}),
            step("POST", "/pedidos", {"usuario_id": 2, "itens": []}),
            step("GET", "/pedidos"),
            step("GET", "/pedidos/usuario/2"),
            step("GET", "/pedidos/usuario/99"),
            step("PUT", "/pedidos/1/status", {"status": "aprovado"}),
            step("PUT", "/pedidos/1/status", {"status": "voando"}),
            step("GET", "/relatorios/vendas"),
            step("GET", "/produtos/1"),
            step("POST", "/admin/query", {"sql": "SELECT COUNT(*) AS n FROM produtos"}, expect="exige X-Admin-Token"),
            step("POST", "/admin/query", {"sql": "SELECT COUNT(*) AS n FROM produtos"}, headers=ADMIN,
                 expect="conta 1 produto a mais: o \"Copo d'água\", que o original não conseguia criar"),
            step("POST", "/admin/reset-db", expect="exige X-Admin-Token"),
            step("POST", "/admin/reset-db", headers=ADMIN),
            step("GET", "/produtos"),
        ],
    },
    "ecommerce-api-legacy": {
        "port": 3000, "kind": "node", "start": ["npm", "start"], "setup": [],
        "steps": [
            step("GET", "/api/admin/financial-report"),
            step("POST", "/api/checkout", CHECKOUT),
            step("POST", "/api/checkout", {**CHECKOUT, "c_id": 1}),
            step("POST", "/api/checkout", {**CHECKOUT, "eml": "novo@x.com", "card": "5111222233334444"}),
            step("POST", "/api/checkout", {**CHECKOUT, "eml": "sem-senha@x.com", "pwd": None}),
            step("POST", "/api/checkout", {"usr": "x"}),
            step("POST", "/api/checkout", {**CHECKOUT, "c_id": 99}),
            step("GET", "/api/admin/financial-report"),
            step("DELETE", "/api/users/1", expect="mensagem que admitia dados órfãos / integridade referencial"),
            step("GET", "/api/admin/financial-report", expect="matrículas órfãs após exclusão do usuário"),
            step("POST", "/api/checkout", {**CHECKOUT, "card": 4111222233334444},
                 expect="cartão numérico lançava TypeError dentro de callback e derrubava o processo"),
        ],
    },
    "task-manager-api": {
        "port": 5000, "kind": "python", "start": ["python", "app.py"], "setup": [["python", "seed.py"]],
        "steps": [
            step("GET", "/"),
            step("GET", "/health"),
            step("GET", "/tasks"),
            step("GET", "/tasks/1"),
            step("GET", "/tasks/999"),
            step("GET", "/tasks/search?q=bug"),
            step("GET", "/tasks/search?status=done&priority=2"),
            step("GET", "/tasks/search?user_id=1"),
            step("GET", "/tasks/search?priority=abc", expect=FORMER_500),
            step("GET", "/tasks/stats"),
            step("POST", "/tasks", {"title": "Nova task", "priority": 2, "user_id": 1, "category_id": 1, "due_date": "2020-01-01", "tags": ["a", "b"]}),
            step("POST", "/tasks", {"title": "ab"}),
            step("POST", "/tasks", {"description": "sem titulo"}),
            step("POST", "/tasks", {"title": "Task", "status": "voando"}),
            step("POST", "/tasks", {"title": "Task", "priority": 9}),
            step("POST", "/tasks", {"title": "Task", "priority": "alta"}, expect=FORMER_500),
            step("POST", "/tasks", {"title": "Task", "user_id": 99}),
            step("POST", "/tasks", {"title": "Task", "due_date": "01/01/2020"}),
            step("PUT", "/tasks/2", {"status": "done", "tags": "x,y", "due_date": None}),
            step("PUT", "/tasks/2", {"priority": 0}),
            step("PUT", "/tasks/999", {"title": "abc"}),
            step("DELETE", "/tasks/3"),
            step("DELETE", "/tasks/3"),
            step("GET", "/users"),
            step("GET", "/users/1", expect=NO_PASSWORD),
            step("GET", "/users/999"),
            step("GET", "/users/1/tasks"),
            step("POST", "/users", {"name": "Ana", "email": "ana@x.com", "password": "s3nha"}, expect=NO_PASSWORD),
            step("POST", "/users", {"name": "Ana", "email": "ana@x.com", "password": "s3nha"}),
            step("POST", "/users", {"name": "Ana", "email": "ruim", "password": "s3nha"}),
            step("POST", "/users", {"name": "Ana", "email": "b@x.com", "password": "123"}),
            step("PUT", "/users/4", {"name": "Ana Maria", "password": "outra"}, expect=NO_PASSWORD),
            step("POST", "/login", {"email": "joao@email.com", "password": "1234"},
                 expect="senha fora da resposta e token previsível substituído por token assinado"),
            step("POST", "/login", {"email": "joao@email.com", "password": "errada"}),
            step("POST", "/login", {"email": "joao@email.com"}),
            step("GET", "/reports/summary"),
            step("GET", "/reports/user/1"),
            step("GET", "/reports/user/999"),
            step("GET", "/categories"),
            step("POST", "/categories", {"name": "Nova", "color": "#112233"}),
            step("POST", "/categories", {"color": "#112233"}),
            step("PUT", "/categories/1", {"name": "Back"}),
            step("PUT", "/categories/999", {"name": "Back"}),
            step("DELETE", "/categories/4"),
            step("DELETE", "/users/2"),
            step("GET", "/tasks"),
            step("GET", "/reports/summary"),
        ],
    },
}

TIMESTAMP = re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(\.\d+)?([+-]\d\d:\d\d|Z)?")


def normalize(value):
    """Mascara timestamps (sempre diferentes) preservando o resto do corpo."""
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return TIMESTAMP.sub("<ts>", value) if isinstance(value, str) else value


def sort_report(body):
    """No LMS original a ordem do relatório dependia de qual callback terminava primeiro."""
    for course in body:
        course["students"].sort(key=lambda x: (x["student"], x["paid"]))
    return sorted(body, key=lambda c: c["course"])


def request(port, s):
    data = json.dumps(s["body"]).encode() if s["body"] is not None else None
    headers = {"Content-Type": "application/json", **s["headers"]} if data else s["headers"]
    path = s["path"].replace("'", "%27")
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers=headers, method=s["method"])
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    except (urllib.error.URLError, OSError) as e:
        return {"status": "SEM RESPOSTA", "body": type(e).__name__}
    text = raw.decode("utf-8", "replace")
    try:
        body = normalize(json.loads(text))
        if path.endswith("/financial-report") and status == 200:
            body = sort_report(body)
        return {"status": status, "body": body}
    except ValueError:
        return {"status": status, "body": "<html>" if text.lstrip().startswith("<") else text}


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


class Server:
    """Sobe o projeto; reinicia sozinho se uma requisição derrubar o processo."""

    def __init__(self, cfg, cwd, env, log):
        self.cfg, self.cwd, self.env, self.log = cfg, cwd, env, log
        self.proc = None

    def start(self):
        if port_open(self.cfg["port"]):
            sys.exit(f"porta {self.cfg['port']} já está em uso")
        self.proc = subprocess.Popen(self.cfg["start"], cwd=self.cwd, env=self.env, stdout=self.log,
                                     stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(100):
            if port_open(self.cfg["port"]):
                return
            if self.proc.poll() is not None:
                break
            time.sleep(0.2)
        self.stop()
        sys.exit(f"a aplicação não subiu; veja {self.log.name}")

    def ensure(self):
        time.sleep(0.02)
        if not port_open(self.cfg["port"]):
            print("  (servidor caiu; reiniciando com banco novo)")
            self.stop()
            self.start()

    def stop(self):
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.proc.wait()
        while port_open(self.cfg["port"]):
            time.sleep(0.1)


def install(kind, cwd, env):
    if kind == "node":
        subprocess.run(["npm", "ci", "--silent", "--no-audit", "--no-fund"], cwd=cwd, env=env, check=True)
        return env
    venv = cwd.parent / (cwd.name + "-venv")
    if shutil.which("uv"):
        subprocess.run(["uv", "venv", "-q", str(venv)], check=True)
        pip = ["uv", "pip", "install", "-q", "--python", str(venv / "bin/python")]
    else:
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        pip = [str(venv / "bin/pip"), "install", "-q"]
    subprocess.run([*pip, "-r", str(cwd / "requirements.txt")], check=True)
    return {**env, "PATH": f"{venv / 'bin'}:{env['PATH']}"}


def run(name, cwd, log_path):
    cfg = PROJECTS[name]
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG")}
    env.update(ADMIN_TOKEN=ADMIN_TOKEN, PYTHONUNBUFFERED="1")
    env = install(cfg["kind"], cwd, env)
    with open(log_path, "w") as log:
        for cmd in cfg["setup"]:
            subprocess.run(cmd, cwd=cwd, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)
        server = Server(cfg, cwd, env, log)
        server.start()
        results = []
        try:
            for s in cfg["steps"]:
                server.ensure()
                results.append(request(cfg["port"], s))
        finally:
            server.stop()
    return results


def diff(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(a.keys() | b.keys()):
            if k not in b:
                out.append(f"{path}.{k} removido")
            elif k not in a:
                out.append(f"{path}.{k} adicionado")
            else:
                out += diff(a[k], b[k], f"{path}.{k}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path or 'corpo'}: {json.dumps(a, ensure_ascii=False)[:90]} -> {json.dumps(b, ensure_ascii=False)[:90]}"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", choices=PROJECTS)
    ap.add_argument("--keep", action="store_true", help="mantém o diretório temporário (logs)")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="compare-"))
    before_dir, after_dir = tmp / "before", tmp / "after"
    before_dir.mkdir()
    archive = subprocess.run(["git", "archive", f"{ORIGINAL_COMMIT}:{args.project}"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run(["tar", "x", "-C", str(before_dir)], input=archive.stdout, check=True)
    shutil.copytree(ROOT / args.project, after_dir,
                    ignore=shutil.ignore_patterns("node_modules", "*.db", "instance", "__pycache__", ".venv", "venv", ".env"))

    print(f"== {args.project}: original ({ORIGINAL_COMMIT}) x refatorado ==")
    before = run(args.project, before_dir, tmp / "before.log")
    after = run(args.project, after_dir, tmp / "after.log")

    unexpected = changed = 0
    for s, b, a in zip(PROJECTS[args.project]["steps"], before, after):
        details = diff(b["body"], a["body"])
        if b["status"] != a["status"]:
            details.insert(0, f"status {b['status']} -> {a['status']}")
        mark = "="
        if details:
            mark = "~" if s["expect"] else "✗"
            changed += bool(s["expect"])
            unexpected += not s["expect"]
        print(f" {mark} {s['method']:6} {s['path']:45} {b['status']} -> {a['status']}")
        if details:
            if s["expect"]:
                print(f"      intencional: {s['expect']}")
            for d in details[:6]:
                print(f"      {d}")
    total = len(before)
    print(f"\n{total} requisições | {total - changed - unexpected} idênticas | {changed} mudanças intencionais | {unexpected} inesperadas")
    if args.keep or unexpected:
        print(f"logs em {tmp}")
    else:
        shutil.rmtree(tmp)
    sys.exit(1 if unexpected else 0)


if __name__ == "__main__":
    main()
