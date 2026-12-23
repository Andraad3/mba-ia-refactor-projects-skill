================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1)
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 11 | LOW: 5

## Findings

### [CRITICAL] Hash de senha exposto nas respostas (AP-06)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui o campo `password`. O hash sai em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
Impact: Qualquer pessoa, sem autenticação, percorre os ids e coleta os hashes de todos os usuários. Como são MD5 sem salt, senhas fracas são recuperadas rapidamente.
Recommendation: Serializar com lista de campos permitidos, sem `password`. (PB-06)

### [CRITICAL] Senhas com MD5 sem salt (AP-05)
File: models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd)` e `check_password` compara o hash com `==`.
Impact: Senhas iguais geram hashes iguais e podem ser revertidas com tabelas prontas. Somado ao achado anterior, compromete todas as contas.
Recommendation: Usar `generate_password_hash`/`check_password_hash` do Werkzeug, já instalado com o Flask. Hashes MD5 existentes continuam aceitos e são regravados no primeiro login. (PB-05)

### [CRITICAL] Segredos no código-fonte (AP-02)
File: app.py:13, services/notification_service.py:9-10
Description: `SECRET_KEY` fixa (`super-sec…`) e usuário e senha SMTP (`senh…`) escritos no código.
Impact: Quem lê o repositório obtém os dois. A `SECRET_KEY` ainda não assina nada, mas passará a assinar o token de login; mantê-la fixa permitiria forjá-lo. Os valores continuam no histórico do git.
Recommendation: Ler `SECRET_KEY` do ambiente, com valor aleatório em desenvolvimento e boot recusado em produção se faltar. Remover a credencial SMTP junto com o serviço sem uso. Rotacionar ambos se forem reais. (PB-02)

### [HIGH] Rotas administrativas sem autenticação nem autorização (AP-04)
File: routes/user_routes.py:42-151, routes/task_routes.py:85-238, routes/report_routes.py:12-223
Description: Nenhuma rota verifica identidade. Qualquer cliente exclui usuários com suas tasks, troca a senha de terceiros, lê relatórios e define o próprio `role` como `admin` (user_routes.py:52, 71-78, 119-122).
Impact: Qualquer pessoa com acesso à rede pode assumir uma conta ou apagar dados. HIGH, e não CRITICAL, porque não há execução de código nem exclusão em massa em uma única chamada.
Recommendation: Fica pendente: exigir login quebraria todos os clientes atuais e depende de decisão de produto (ver `Out of Scope`). (PB-04)

### [HIGH] Token de login previsível (AP-07)
File: routes/user_routes.py:207-211
Description: O login devolve `'fake-jwt-token-' + str(user.id)`, e nenhuma rota verifica esse valor.
Impact: O token pode ser adivinhado. HIGH porque ainda não protege nada, mas qualquer serviço que passe a confiar nele aceitará tokens forjados.
Recommendation: Manter o campo `token` e trocar o valor por um token assinado com data de emissão, gerado com `itsdangerous`, já instalado com o Flask. A expiração é aplicada na verificação, por uma função pronta para uso futuro. (PB-04)

### [HIGH] Debug fixo e exposto em todas as interfaces (AP-12)
File: app.py:34
Description: `app.run(debug=True, host='0.0.0.0')` está fixo no comando de start documentado.
Impact: Um erro 500 mostra stack trace e o debugger do Werkzeug a qualquer máquina da rede. O console desse debugger executa Python e é protegido apenas por um PIN.
Recommendation: Debug desligado e host `127.0.0.1` por padrão, configuráveis por `APP_DEBUG`, `HOST` e `PORT`. (PB-02)

### [HIGH] Regra de negócio e consultas dentro das rotas (AP-08)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:240-299, routes/user_routes.py:42-132, routes/user_routes.py:134-151, routes/user_routes.py:185-211, routes/report_routes.py:12-155
Description: Os handlers validam, consultam o banco, calculam atraso e produtividade e montam a resposta. `summary_report` sozinho tem 90 linhas. Não existe camada de controller, e os métodos de regra de `Task` nunca são chamados.
Impact: As regras só podem ser testadas por HTTP, e cada mudança precisa ser repetida em várias rotas.
Recommendation: Criar controllers, levar consultas e invariantes para os models e criar um service para os relatórios, que cruzam entidades. (PB-07)

### [MEDIUM] Consultas N+1 e COUNTs em série (AP-14)
File: routes/task_routes.py:16-57, routes/task_routes.py:275-279, routes/user_routes.py:14-22, routes/report_routes.py:15-28, routes/report_routes.py:53-56, routes/report_routes.py:161-163
Description: `GET /tasks` busca usuário e categoria task a task. `GET /users`, `GET /categories` e o resumo fazem uma consulta por registro. As contagens por status e prioridade usam um `COUNT` por valor.
Impact: `GET /tasks` faz até 2N+1 consultas: 100 tasks podem gerar 201.
Recommendation: Carregar as relações junto com as tasks e contar com `GROUP BY`. (PB-11)

### [MEDIUM] Agregação em memória (AP-20)
File: routes/task_routes.py:281-287, routes/report_routes.py:30-43, routes/report_routes.py:56-61, routes/report_routes.py:109-135, routes/user_routes.py:22
Description: O código carrega tabelas ou coleções inteiras de tasks apenas para contar atrasadas, concluídas ou o total por usuário.
Impact: Memória e tempo crescem com a tabela em endpoints que devolvem poucos números.
Recommendation: Contar e filtrar no banco. A paginação das listagens fica pendente. (PB-11)

### [MEDIUM] APIs deprecated (AP-15)
File: models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:14-281, routes/user_routes.py:12-197, routes/report_routes.py:15-213, services/notification_service.py:35, utils/helpers.py:38, seed.py:11-13, seed.py:66-74, seed.py:94-96
Description: 23 usos de `datetime.utcnow()`, 16 de `Query.get()` e outros 41 da interface legada `Model.query`. As linhas exatas estão na tabela `Deprecated APIs`.
Impact: O Python da máquina é 3.14, no qual `utcnow()` emite `DeprecationWarning` e tem remoção prevista. A interface `Query` é legada no SQLAlchemy 2.0.
Recommendation: Função única `utcnow()` com `datetime.now(timezone.utc)`, sem tzinfo para manter o formato gravado, além de `db.session.get` e `db.select`. (PB-12)

### [MEDIUM] Validação de entrada incompleta (AP-16)
File: routes/task_routes.py:92-114, routes/task_routes.py:140-144, routes/task_routes.py:166-184, routes/task_routes.py:209-213, routes/task_routes.py:260-264, routes/user_routes.py:49-65, routes/user_routes.py:102-125, routes/user_routes.py:191-201, routes/report_routes.py:173-180, routes/report_routes.py:196-202
Description: Os tipos não são conferidos. `priority: "alta"`, `title: 123`, `title: null` no PUT, `?priority=abc` na busca, senha numérica no login e corpo `null` em `PUT /categories/<id>` geram exceção.
Impact: Um erro do cliente vira 500. Além disso, a atualização aceita dados que a criação recusa, como nome de usuário vazio.
Recommendation: Validação única por entidade, compartilhada entre criação e atualização. Entradas que hoje dão 500 passam a receber 400; as aceitas hoje continuam aceitas. (PB-14)

### [MEDIUM] Código duplicado (AP-17)
File: routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:96-114, routes/task_routes.py:167-184, routes/task_routes.py:283-287, routes/task_routes.py:296, routes/user_routes.py:61-65, routes/user_routes.py:106-116, routes/user_routes.py:162-180, routes/report_routes.py:33-36, routes/report_routes.py:67, routes/report_routes.py:132-135, routes/report_routes.py:151, models/task.py:38-60, utils/helpers.py:14-23, utils/helpers.py:57-116
Description: A regra de atraso está copiada em 6 pontos das rotas, embora `Task.is_overdue` exista. Também se repetem a serialização de task, as validações, a regex de e-mail, a taxa de conclusão e a lista de status.
Impact: Mudar a definição de "atrasada" ou incluir um status exige editar vários arquivos, com risco de divergência.
Recommendation: Uma implementação de cada regra, no model ou no validador. (PB-14)

### [MEDIUM] Exceções engolidas (AP-13)
File: routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:221-223, routes/task_routes.py:236-238, routes/user_routes.py:130-132, routes/user_routes.py:149-151, routes/report_routes.py:186-188, routes/report_routes.py:207-209, routes/report_routes.py:221-223, utils/helpers.py:46-50, utils/helpers.py:88
Description: Há `except:` sem tipo e exceções descartadas sem nenhum registro.
Impact: Falhas de banco viram um "Erro interno" sem pista da causa. O `except:` também captura `SystemExit` e `KeyboardInterrupt`.
Recommendation: Capturar tipos específicos e registrar a exceção no handler central. (PB-10)

### [MEDIUM] Tratamento de erros descentralizado (AP-18)
File: app.py:9-28, routes/task_routes.py:146-154, routes/task_routes.py:217-223, routes/task_routes.py:231-238, routes/user_routes.py:80-90, routes/user_routes.py:127-132, routes/user_routes.py:144-151, routes/report_routes.py:182-188, routes/report_routes.py:204-209, routes/report_routes.py:217-223
Description: O bloco try/commit/rollback se repete em 9 handlers, e o app não registra nenhum `errorhandler`.
Impact: Os erros têm dois formatos: JSON nas rotas e HTML para JSON malformado, rota inexistente, método errado e falhas não capturadas.
Recommendation: Exceções de domínio e um handler central que responde `{"error": ...}`. (PB-10)

### [MEDIUM] Chaves estrangeiras não aplicadas pelo SQLite (AP-19)
File: database.py:1-3, models/task.py:13-14, routes/task_routes.py:116-124, routes/task_routes.py:186-198
Description: As FKs são declaradas, mas o SQLite só as aplica com `PRAGMA foreign_keys = ON`, que não é ativado. As rotas testam `if user_id:`, então `user_id: 0` passa sem verificação e é gravado.
Impact: É possível criar tasks que apontam para usuário ou categoria inexistente.
Recommendation: Fica pendente: ativar a checagem faria falhar entradas aceitas hoje (ver `Out of Scope`). (PB-09)

### [MEDIUM] App sem factory, com efeitos colaterais no import (AP-10)
File: app.py:9-31, seed.py:2
Description: Importar `app` configura tudo, fixa a URI do banco e executa `create_all()`. O seed depende disso.
Impact: Não dá para criar um app com outro banco ou configuração em teste. MEDIUM, e não HIGH, porque o `db` global é a convenção do Flask-SQLAlchemy.
Recommendation: Criar `create_app(settings)` e ler a URI de `DATABASE_URL`, mantendo o padrão atual. (PB-08)

### [MEDIUM] Categorias dentro do módulo de relatórios (custom)
File: routes/report_routes.py:157-223
Description: O CRUD de categorias está registrado no blueprint `reports`.
Impact: Dois domínios no mesmo arquivo dificultam localizar e alterar as categorias.
Recommendation: Criar rotas e controller próprios, mantendo as URLs. (PB-01)

### [MEDIUM] CORS aberto e login sem limite de tentativas (AP-12)
File: app.py:15, routes/user_routes.py:185-211
Description: `CORS(app)` aceita qualquer origem, e `POST /login` aceita tentativas ilimitadas.
Impact: Qualquer site pode chamar a API pelo navegador de quem tem acesso a ela, e senhas de 4 caracteres ficam expostas a força bruta.
Recommendation: Tornar as origens configuráveis por `CORS_ORIGINS`, mantendo `*` como padrão. O limite de tentativas fica pendente. (PB-02)

### [LOW] Seed destrutivo em vários commits (AP-11)
File: seed.py:11-14, seed.py:37, seed.py:63, seed.py:92
Description: O seed apaga as três tabelas e confirma a exclusão antes de inserir os dados novos.
Impact: Uma falha no meio deixa o banco vazio ou incompleto. LOW porque é um script manual de desenvolvimento, mas o risco cresce quando o banco passa a ser configurável.
Recommendation: Uma única transação e recusa quando `APP_ENV=production`. (PB-09)

### [LOW] Magic numbers e strings (AP-22)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:104, routes/task_routes.py:110, routes/task_routes.py:113, routes/task_routes.py:167-182, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180
Description: Limites, status, papéis, prioridades e a janela de 7 dias são literais. As constantes de utils/helpers.py:110-116 existem e ninguém as usa.
Impact: Os valores podem divergir, e a intenção de números como `<= 2` não fica clara.
Recommendation: Constantes nomeadas e usadas em todos os pontos. (PB-15)

### [LOW] Nomes pouco descritivos (AP-23)
File: routes/report_routes.py:24-28, routes/report_routes.py:33, routes/report_routes.py:55, routes/report_routes.py:161, routes/report_routes.py:191-202, routes/task_routes.py:16, routes/task_routes.py:51, routes/task_routes.py:122, routes/user_routes.py:14, routes/user_routes.py:37, models/user.py:27, models/user.py:31, models/task.py:45, models/category.py:14, seed.py:16-78
Description: Uso de `p1`…`p5`, `t`, `u`, `c`, `cat`, `cat_id`, `pwd`, `p`, `d` e `td`.
Impact: Leitura mais lenta em funções longas.
Recommendation: Renomear internamente, sem alterar os campos JSON. (PB-15)

### [LOW] Código morto, imports e dependências sem uso (AP-24)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-60, models/user.py:34-38, services/notification_service.py:1-48, utils/helpers.py:1-116, requirements.txt:4-6
Description: `NotificationService` nunca é importado. As funções de `helpers.py` não são usadas pela aplicação, inclusive as duas importadas em report_routes.py. Os métodos de regra dos models, vários imports e os pacotes `marshmallow`, `requests` e `python-dotenv` também não têm uso.
Impact: Sugere recursos inexistentes, como o envio de e-mail, e aumenta a superfície de dependências.
Recommendation: Remover o que não for aproveitado. `is_overdue` e as constantes passam a ser usadas; `NotificationService` sai, pois integrá-lo criaria envio de e-mail que hoje não ocorre. (PB-15)

### [LOW] Log com print (AP-25)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: Eventos e erros são escritos com `print`, incluindo nome de usuário e título de task.
Impact: Não há nível, filtro nem destino configurável, e dados pessoais vão para a saída padrão.
Recommendation: Usar `logging` e registrar apenas identificadores. (PB-15)

## Deprecated APIs
| API | File | Deprecated since | Replacement |
|---|---|---|---|
| `datetime.utcnow()` | models/task.py:15, 16, 52; models/user.py:14; models/category.py:11; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; services/notification_service.py:35; utils/helpers.py:38; seed.py:66, 67, 69, 70, 74 | Python 3.12 | `datetime.now(timezone.utc)` |
| `Model.query.get()` | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | SQLAlchemy 2.0 (legacy) | `db.session.get(Model, id)` |
| `Model.query` | routes/task_routes.py:14, 247, 275-279, 281; routes/user_routes.py:12, 35, 67, 109, 140, 159, 197; routes/report_routes.py:15-17, 19-22, 24-28, 30, 46, 48, 53, 56, 109, 159, 163; seed.py:11-13, 94-96 | SQLAlchemy 2.0 (legacy) | `db.session.execute(db.select(Model))` |

## Proposed Structure
```
task-manager-api/
├── app.py                    create_app() e start (python app.py)
├── database.py               instância do SQLAlchemy (mantido)
├── seed.py                   mesmo comando, em uma transação
├── requirements.txt          sem dependências não usadas
├── .env.example              novo: variáveis de ambiente suportadas
├── config/
│   └── settings.py           novo: configuração lida do ambiente
├── models/                   task, user, category: dados, consultas e invariantes
├── services/
│   ├── report_service.py     novo: relatórios que cruzam entidades
│   └── token_service.py      novo: token assinado
├── controllers/              novo: task, user, category, report
├── routes/                   só URL → controller (category_routes.py é novo)
├── middlewares/
│   └── error_handler.py      novo: erros convertidos em JSON
└── utils/                    constantes, datas, validação e exceções de domínio
```
Removidos: `services/notification_service.py` e `utils/helpers.py`.

## Contract Changes
- `GET /users/<id>`, `POST /users`, `PUT /users/<id>`: resposta com `password` → sem `password` (exposição do hash)
- `POST /login`: `user.password` presente → ausente (exposição do hash)
- `POST /login`: `token` igual a `fake-jwt-token-<id>` → token assinado no mesmo campo (token previsível)
- Todas as rotas: erro não tratado com página HTML ou debugger → 500 em JSON `{"error": ...}` (exposição de stack trace)
- Todas as rotas: 400, 404, 405 e 415 gerados pelo framework em HTML → mesmo status em JSON (formato único de erro)
- Rotas que recebem corpo e `GET /tasks/search`: entrada de tipo inválido com 500 → 400 em JSON (validação)
- `python app.py`: escuta em `0.0.0.0` com debug → `127.0.0.1` sem debug. Para acesso pela rede ou em contêiner, definir `HOST=0.0.0.0`

## Out of Scope
- Autenticação e autorização nas rotas (AP-04), incluindo a escolha livre de `role`: exige decisão de produto e quebraria todos os clientes atuais. **É o maior risco que permanece após a Fase 3.**
- Aplicação das chaves estrangeiras (AP-19): faria falhar entradas aceitas hoje, como `user_id: 0`, e bancos existentes podem ter registros órfãos.
- Limite de tentativas no login (AP-12): exige armazenamento compartilhado ou dependência nova; pode ficar no proxy.
- Restrição do CORS por padrão (AP-12): fica configurável, mas a lista de origens é decisão do usuário.
- Paginação das listagens (AP-20): sem ela as listas seguem sem limite; torná-la obrigatória mudaria o contrato.
- Regras novas para dados aceitos hoje (AP-16), como formato de `color` e nome vazio no `PUT`: recusá-los mudaria o contrato.
- Vulnerabilidades conhecidas nas versões fixadas: não verificadas, pois a consulta externa não foi autorizada. Recomenda-se rodar `pip-audit`.

================================
Total: 23 findings
================================
