from src.database.connection import transacao
from src.errors import ValidationError
from src.security import gerar_hash, verificar_senha

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_LOGIN = ("id", "nome", "email", "tipo")
COLUNAS = ", ".join(CAMPOS_PUBLICOS)


def _serializar(linha, campos=CAMPOS_PUBLICOS):
    return {campo: linha[campo] for campo in campos}


class UsuarioModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        linhas = self._get_db().execute(f"SELECT {COLUNAS} FROM usuarios ORDER BY id")
        return [_serializar(linha) for linha in linhas]

    def obter(self, usuario_id):
        linha = (
            self._get_db().execute(f"SELECT {COLUNAS} FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        )
        return _serializar(linha) if linha else None

    def criar(self, nome, email, senha):
        senha_hash = gerar_hash(senha)
        with transacao(self._get_db()) as db:
            if db.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone():
                raise ValidationError("Email já cadastrado")
            cursor = db.execute(
                "INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)", (nome, email, senha_hash)
            )
            return cursor.lastrowid

    def autenticar(self, email, senha):
        db = self._get_db()
        # Bancos antigos podem ter mais de uma conta com o mesmo email.
        contas = db.execute(
            "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
        ).fetchall()
        for conta in contas:
            valida, precisa_regravar = verificar_senha(conta["senha"], senha)
            if valida:
                if precisa_regravar:
                    db.execute(
                        "UPDATE usuarios SET senha = ? WHERE id = ?", (gerar_hash(senha), conta["id"])
                    )
                return _serializar(conta, CAMPOS_LOGIN)
        return None
