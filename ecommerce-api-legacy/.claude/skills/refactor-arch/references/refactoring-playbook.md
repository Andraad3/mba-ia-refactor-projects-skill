# Playbook de refatoração (Fase 3)

Cada padrão traz o antes e o depois. Os exemplos usam domínios fictícios e linguagens variadas: copie a ideia, não o código.

| ID | Transformação | Resolve |
|---|---|---|
| PB-01 | Dividir God Class em camadas por domínio | AP-01 |
| PB-02 | Extrair configuração e segredos | AP-02, AP-12 |
| PB-03 | Parametrizar consultas | AP-03 |
| PB-04 | Proteger endpoints e assinar tokens | AP-04, AP-07 |
| PB-05 | Hash de senha adequado, com migração | AP-05 |
| PB-06 | Serializar com lista de campos permitidos | AP-06 |
| PB-07 | Tirar regra de negócio do handler | AP-08 |
| PB-08 | Injetar dependências, eliminar estado global | AP-09, AP-10 |
| PB-09 | Transação e integridade referencial | AP-11, AP-19 |
| PB-10 | Centralizar tratamento de erros | AP-06, AP-13, AP-18 |
| PB-11 | Eliminar N+1 e agregar no banco | AP-14, AP-20 |
| PB-12 | Atualizar APIs deprecated | AP-15 |
| PB-13 | Callbacks para async/await | AP-13, AP-21 |
| PB-14 | Unificar validação e remover duplicação | AP-16, AP-17 |
| PB-15 | Constantes, nomes, código morto e logging | AP-22 a AP-25 |

---

## PB-01 Dividir God Class em camadas por domínio

**Antes** (Node)
```js
class Clinic {
  constructor() { this.db = new Database('clinic.db'); }
  setup(app) {
    app.get('/patients/:id', (req, res) => {
      this.db.get('SELECT * FROM patients WHERE id = ?', [req.params.id], (err, row) => res.json(row));
    });
    // ...mais 20 rotas de 4 domínios
  }
}
```

**Depois**
```js
// models/patientModel.js
class PatientModel {
  constructor(db) { this.db = db; }
  findById(id) { return this.db.get('SELECT id, name FROM patients WHERE id = ?', [id]); }
}

// controllers/patientController.js
class PatientController {
  constructor(patients) { this.patients = patients; }
  show = async (req, res) => {
    const patient = await this.patients.findById(req.params.id);
    if (!patient) throw new NotFoundError('Paciente não encontrado');
    res.json(patient);
  };
}

// routes/patientRoutes.js
const patientRoutes = (controller) => Router().get('/patients/:id', asyncHandler(controller.show));

// app.js (composition root)
const db = createDatabase(config.dbPath);
app.use(patientRoutes(new PatientController(new PatientModel(db))));
```

**Como fazer:** separe primeiro por domínio, depois por camada. Mova um domínio por vez.

## PB-02 Extrair configuração e segredos

**Antes** (Python)
```python
app.config["SECRET_KEY"] = "segredo-fixo"
app.run(host="0.0.0.0", debug=True)
```

**Depois**
```python
# config/settings.py
import logging, os, secrets

logger = logging.getLogger(__name__)

class Settings:
    def __init__(self, env=os.environ):
        self.is_production = env.get("APP_ENV") == "production"
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.host = env.get("HOST", "127.0.0.1")
        self.port = int(env.get("PORT", "5000"))
        self.secret_key = env.get("SECRET_KEY") or self._ephemeral("SECRET_KEY")

    def _ephemeral(self, name):
        if self.is_production:
            raise RuntimeError(f"{name} é obrigatória em produção")
        logger.warning("%s não definida; usando valor aleatório nesta execução", name)
        return secrets.token_hex(32)
```

**Cuidados:** nunca use o segredo antigo como valor padrão. Se o projeto lê `.env`, confira se algo realmente o carrega e se ele está no `.gitignore`. CORS: torne as origens configuráveis; restringir por padrão muda o comportamento de clientes de navegador, então registre no relatório.

## PB-03 Parametrizar consultas

**Antes** (Python)
```python
cur.execute("SELECT * FROM books WHERE title LIKE '%" + term + "%' AND price > " + str(minimum))
```

**Depois**
```python
clauses, params = [], []
if term:
    clauses.append("title LIKE ?")
    params.append(f"%{term}%")
if minimum is not None:
    clauses.append("price >= ?")
    params.append(minimum)
where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
cur.execute(f"SELECT id, title, price FROM books{where}", params)
```

**Cuidados:** nomes de coluna e direção de ordenação não aceitam parâmetro; valide contra lista fixa. O marcador varia por driver (`?`, `%s`, `$1`, `:nome`). Preserve o comportamento de filtros vazios.

## PB-04 Proteger endpoints e assinar tokens

**Antes** (Node)
```js
app.post('/admin/wipe', (req, res) => { db.run('DELETE FROM orders'); res.send('ok'); });
```

**Depois**
```js
// middlewares/requireAdmin.js
const digest = (value) => crypto.createHash('sha256').update(value).digest();

const requireAdmin = (adminToken) => (req, res, next) => {
  const sent = req.get('X-Admin-Token') || '';
  if (!adminToken || !crypto.timingSafeEqual(digest(sent), digest(adminToken))) {
    throw new ForbiddenError('Acesso negado');
  }
  next();
};
router.post('/admin/wipe', requireAdmin(config.adminToken), controller.wipe);
```

**Política para não quebrar clientes:**

| Situação | Ação na Fase 3 |
|---|---|
| Executa SQL/código recebido ou destrói dados em massa | Mantém a rota, exige `X-Admin-Token` igual à variável `ADMIN_TOKEN`; sem variável definida, sempre 403. Execução de SQL fica restrita a leitura, garantida pelo banco (conexão read-only), não por prefixo de texto |
| Demais rotas sem autenticação | Não invente um sistema de login. Registre em `Out of Scope`: exige decisão de produto |
| Token previsível devolvido no login | Mantém o campo, troca o valor por token assinado e com expiração (utilitário do framework ou HMAC da biblioteca padrão) |

## PB-05 Hash de senha adequado, com migração

**Antes** (Python)
```python
user.password = hashlib.md5(password.encode()).hexdigest()
```

**Depois**
```python
from werkzeug.security import check_password_hash, generate_password_hash

HASH_PREFIXES = ("scrypt:", "pbkdf2:")

def verify_password(stored, given):
    """Retorna (válida, precisa_regravar)."""
    if stored.startswith(HASH_PREFIXES):
        return check_password_hash(stored, given), False
    legacy = hashlib.md5(given.encode()).hexdigest()   # formato antigo deste projeto
    return hmac.compare_digest(stored.encode(), legacy.encode()), True
```
No login, se a senha antiga conferir, grave o hash novo. Assim ninguém perde acesso.

**Outras stacks:** Node `crypto.scrypt` (nativo, versão assíncrona, salt aleatório por usuário, `timingSafeEqual`), PHP `password_hash`, Java `BCryptPasswordEncoder`, Go `x/crypto/bcrypt`, Ruby `has_secure_password`.

**Cuidados:** confira se o tamanho da coluna comporta o hash. Se o hash antigo não é verificável com segurança, exija redefinição e registre. Sem senha enviada, não atribua uma padrão: grave um valor inutilizável.

## PB-06 Serializar com lista de campos permitidos

**Antes** (Python)
```python
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```

**Depois**
```python
PUBLIC_FIELDS = ("id", "email")

def to_dict(self):
    return {field: getattr(self, field) for field in PUBLIC_FIELDS}
```

**Cuidados:** nas consultas, evite `SELECT *` em tabelas com dado sensível. Em logs, registre identificadores, nunca segredo, cartão ou senha.

## PB-07 Tirar regra de negócio do handler

**Antes** (Python)
```python
@app.route("/loans", methods=["POST"])
def create_loan():
    data = request.get_json()
    book = db.execute("SELECT * FROM books WHERE id = ?", (data["book_id"],)).fetchone()
    if book["available"] < 1:
        return jsonify({"error": "Indisponível"}), 400
    fee = 5 if data["days"] > 14 else 0
    db.execute("INSERT INTO loans ...")
    smtp.send("Empréstimo criado")
    return jsonify({"fee": fee}), 201
```

**Depois**
```python
# services/loan_service.py: testável sem HTTP
class LoanService:
    def __init__(self, books, loans, notifier):
        self.books, self.loans, self.notifier = books, loans, notifier

    def create(self, book_id, days):
        if not self.books.is_available(book_id):
            raise ValidationError("Indisponível")
        loan = self.loans.create(book_id, days, fee=late_fee(days))
        self.notifier.loan_created(loan)
        return loan

# controllers/loan_controller.py
def create(self):
    data = parse_loan(request.get_json(silent=True))
    loan = self.service.create(data.book_id, data.days)
    return jsonify({"fee": loan.fee}), 201
```

**Cuidado:** notificação só depois do commit, e sua falha não desfaz a operação principal.

## PB-08 Injetar dependências, eliminar estado global

**Antes** (Python)
```python
connection = None
def get_db():
    global connection
    if connection is None:
        connection = sqlite3.connect("app.db", check_same_thread=False)
    return connection
```

**Depois** (uma conexão por requisição)
```python
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

app.teardown_appcontext(close_db)
```

Em classes, receba a dependência no construtor em vez de instanciá-la:
```js
// antes:  constructor() { this.gateway = new StripeGateway('chave'); }
constructor({ gateway, orders }) { this.gateway = gateway; this.orders = orders; }
```

**Cuidados:** banco em memória existe só na conexão que o criou; nesse caso mantenha uma única conexão, criada no composition root e injetada. Cache global que ninguém lê deve ser removido, não encapsulado.

## PB-09 Transação e integridade referencial

**Antes** (Node)
```js
await db.run('INSERT INTO orders ...');
await db.run('UPDATE stock SET qty = qty - 1 WHERE id = ?', [id]); // se falhar, pedido órfão
```

**Depois**
```js
await db.transaction(async (tx) => {
  const { changes } = await tx.run('UPDATE stock SET qty = qty - ? WHERE id = ? AND qty >= ?', [n, id, n]);
  if (changes === 0) throw new ValidationError('Sem estoque');
  await tx.run('INSERT INTO orders (item_id, qty) VALUES (?, ?)', [id, n]);
});
```

**Cuidados:**
- A condição `AND qty >= ?` no próprio UPDATE elimina a corrida entre verificar e debitar. Faça toda a validação antes da primeira escrita.
- Com uma única conexão compartilhada em ambiente assíncrono, duas transações simultâneas se misturam. Serialize-as (fila ou mutex) e garanta que outras escritas também passem por ela.
- Não segure a transação aberta durante chamada externa lenta.
- Ao excluir um registro pai, decida entre remover os filhos na mesma transação, bloquear ou anonimizar. Registros financeiros costumam exigir preservação: se a regra não for clara, mantenha o efeito atual e registre a pendência.
- Chave estrangeira em banco SQLite existente não surge com `CREATE TABLE IF NOT EXISTS`.

## PB-10 Centralizar tratamento de erros

**Antes** (Python, repetido em cada rota)
```python
try:
    ...
except Exception as e:
    return jsonify({"error": str(e)}), 500
```

**Depois**
```python
class AppError(Exception):
    status = 500
    def __init__(self, message):
        super().__init__(message)
        self.message = message

class ValidationError(AppError): status = 400
class NotFoundError(AppError): status = 404

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({"error": error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        logger.exception("Erro não tratado")
        return jsonify({"error": "Erro interno"}), 500
```

**Cuidados:** mantenha o formato de erro que o projeto já usa, inclusive texto puro. No Express, o middleware de erro tem 4 parâmetros, é registrado por último e, na versão 4, handler `async` precisa de wrapper que repasse a rejeição para `next`. Desfaça a transação pendente antes de responder.

## PB-11 Eliminar N+1 e agregar no banco

**Antes** (Python)
```python
for author in db.execute("SELECT * FROM authors"):
    books = db.execute("SELECT * FROM books WHERE author_id = ?", (author["id"],)).fetchall()
```

**Depois**
```python
rows = db.execute("""
    SELECT a.id AS author_id, a.name, b.id AS book_id, b.title
    FROM authors a LEFT JOIN books b ON b.author_id = a.id
    ORDER BY a.id, b.id
""")
```
Com ORM, carregue a relação junto; para contagens, use `GROUP BY`:
```python
db.select(Author).options(selectinload(Author.books))
db.select(Book.status, db.func.count()).group_by(Book.status)
```

**Cuidados:** use `LEFT JOIN` para não perder pais sem filhos. Preserve a ordem da resposta. Valores ausentes no `GROUP BY` precisam voltar como zero.

## PB-12 Atualizar APIs deprecated

**Antes** (Python)
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
user = User.query.get(user_id)
```

**Depois**
```python
def utcnow():
    """UTC sem tzinfo: mantém compatibilidade com colunas DateTime já gravadas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
user = db.session.get(User, user_id)
```

**Cuidado:** misturar datas com e sem fuso lança `TypeError` na comparação e altera o texto serializado. Substitua todas as ocorrências de uma vez. Não suba versão principal de dependência só por isso, a menos que esteja no relatório aprovado.

## PB-13 Callbacks para async/await

**Antes** (Node)
```js
db.get(sqlA, [id], (err, a) => {
  db.get(sqlB, [a.id], (err, b) => {
    db.run(sqlC, [b.id], (err) => res.send('ok'));
  });
});
```

**Depois**
```js
// database.js: adapta o driver uma única vez
const run = (sql, params = []) => new Promise((resolve, reject) => {
  db.run(sql, params, function onRun(err) {
    if (err) return reject(err);
    resolve({ lastID: this.lastID, changes: this.changes });
  });
});

// controller
const a = await get(sqlA, [id]);
const b = await get(sqlB, [a.id]);
await run(sqlC, [b.id]);
res.send('ok');
```

**Cuidados:** `this.lastID` exige `function`, não arrow. Toda rejeição precisa chegar ao middleware de erro.

## PB-14 Unificar validação e remover duplicação

**Antes** (Python: validações copiadas em criar e atualizar, já divergentes)
```python
if data["rating"] < 1 or data["rating"] > 5: ...   # TypeError se vier texto
```

**Depois**
```python
def validate_rating(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("Nota inválida")
    if not MIN_RATING <= value <= MAX_RATING:
        raise ValidationError(f"Nota deve ser entre {MIN_RATING} e {MAX_RATING}")
    return value
```

**Cuidados:** mantenha as mensagens e a ordem das validações existentes, porque definem qual erro o cliente vê. Aplicar na atualização uma regra que só existia na criação muda o contrato: registre no relatório. Corpo que não é objeto JSON deve dar 400, não 500.

## PB-15 Constantes, nomes, código morto e logging

**Antes** (JavaScript)
```js
if (t > 1000) d = t * 0.1;
console.log('ok ' + u);
```

**Depois**
```js
const DISCOUNT_THRESHOLD = 1000;
const DISCOUNT_RATE = 0.1;

const discount = total > DISCOUNT_THRESHOLD ? total * DISCOUNT_RATE : 0;
logger.info('Desconto calculado para o usuário %d', userId);
```

**Cuidados:** nomes de campos JSON são contrato; traduza na borda (`const { usr: name } = req.body`). Antes de apagar algo como morto, busque usos no projeto todo, incluindo scripts. Em stack sem logger nativo, um módulo fino sobre a saída padrão basta; não adicione dependência só para isso.
