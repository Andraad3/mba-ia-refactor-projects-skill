# Skill `refactor-arch`: refatoração arquitetural automatizada

Skill para Claude Code que analisa, audita e refatora projetos de backend para o padrão MVC, em qualquer linguagem. Foi executada em três projetos legados: dois em Python/Flask e um em Node.js/Express.

Desafio do módulo Desenvolvimento de Software e Aplicações com IA (Full Cycle). Enunciado e código original: [devfullcycle/mba-ia-refactor-projects-skill](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).

| Projeto | Findings | Corrigidos | Requisições comparadas | Regressões |
|---|---|---|---|---|
| [`code-smells-project`](code-smells-project) | 27 | 22 (+2 parciais) | 46 | 0 |
| [`ecommerce-api-legacy`](ecommerce-api-legacy) | 24 | 19 (+2 parciais) | 11 | 0 |
| [`task-manager-api`](task-manager-api) | 23 | 18 (+3 parciais) | 47 | 0 |

**Sumário:** [Análise Manual](#análise-manual) · [Construção da Skill](#construção-da-skill) · [Resultados](#resultados) · [Como Executar](#como-executar)

---

## Análise Manual

Li o código dos três projetos antes de criar a skill, seguindo o caminho da requisição: rota → regra → banco → resposta. Para ordenar os problemas, usei três perguntas:

1. Alguém de fora consegue explorar isso hoje?
2. Isso corrompe dados ou derruba a aplicação?
3. Isso atrapalha quem for mexer no código depois?

Os itens marcados com 🔬 foram reproduzidos com a aplicação original no ar. As linhas se referem ao commit `6d1ce62`.

### Projeto 1: code-smells-project (Python/Flask, e-commerce)

**Primeira impressão:** os nomes `controllers.py` e `models.py` sugerem MVC, mas são só gavetas. `models.py` tem SQL, serialização, regra de estoque e cálculo de desconto de todos os domínios. O pior, porém, é a segurança: dá para virar admin de três formas (injeção no login, lendo a senha pela API ou via `/admin/query`), sem nenhuma ferramenta especial.

#### O que eu corrigiria primeiro

**[CRITICAL] SQL Injection no login** 🔬 `models.py:109-111`

O SQL é montado com `+`. Basta comentar o resto da consulta para entrar como admin com qualquer senha:

```
POST /login {"email": "admin@loja.com' --", "senha": "x"}
→ 200 {"dados": {"id": 1, "nome": "Admin", "tipo": "admin"}, "mensagem": "Login OK"}
```

O mesmo padrão se repete no arquivo quase todo. E não é só segurança: cadastrar um produto chamado `Copo d'água` dá erro 500.

**[CRITICAL] Senhas em texto puro e devolvidas pela API** 🔬 `models.py:83`, `99`, `126-129`

Nem é preciso atacar: `GET /usuarios/1` responde `"senha": "admin123"`. Como as pessoas repetem senha, o estrago passa desta aplicação.

**[CRITICAL] Rotas administrativas abertas** `app.py:47-78`

`/admin/query` executa qualquer SQL recebido e `/admin/reset-db` apaga tudo, as duas sem autenticação. Corrigir só o SQL Injection não adiantaria nada com essa porta aberta.

**[CRITICAL] `SECRET_KEY` no código e no health check** 🔬 `app.py:7`, `controllers.py:289`

`GET /health` devolve a chave, o caminho do banco e o modo debug. É uma rota que costuma ficar pública para monitoramento.

**[HIGH] Conexão SQLite global** `database.py:4-10`

O `check_same_thread=False` desliga justamente a proteção que avisaria do problema. Com uma conexão para todas as threads, o `commit` de uma requisição pode gravar o pedido pela metade de outra.

#### O que vem depois

| Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|
| HIGH | Regra de estoque e desconto dentro do acesso a dados | `models.py:133-169`, `256-262` | Testar uma faixa de desconto exige um banco |
| MEDIUM | N+1 na listagem de pedidos | `models.py:177-200`, `209-232` | 100 pedidos com 5 itens custam 601 consultas |
| MEDIUM | Validação copiada entre POST e PUT 🔬 | `controllers.py:28-54`, `72-90` | As cópias já divergiram: o PUT aceita a categoria `nada`, que o POST recusa |
| MEDIUM | `try/except` repetido que devolve `str(e)` 🔬 | `controllers.py`, todos os handlers | O cliente recebe `near "água": syntax error`, uma dica pronta para quem quer injetar SQL |
| LOW | Magic numbers no desconto | `models.py:257-262` | Nada explica de onde vêm 10000 e 0.1 |
| LOW | `print` como log | `controllers.py:8`, `57`, `208-210` | Não dá para filtrar por nível em produção |

### Projeto 2: ecommerce-api-legacy (Node.js/Express, LMS)

**Primeira impressão:** é o menor dos três (180 linhas) e o mais difícil de seguir. O checkout tem até seis níveis de callback, com variáveis `u`, `e`, `p`, `cid` e `cc`. Curiosamente, o SQL aqui é parametrizado: o perigo está no dinheiro e nos dados de cartão.

#### O que eu corrigiria primeiro

**[CRITICAL] Cartão e chave do gateway no log** 🔬 `src/AppManager.js:45`

Todo checkout com curso válido escreve isto no console:

```
Processando cartão 4111222233334444 na chave pk_live_1234567890abcdef
```

Log costuma ir para ferramentas de terceiros e backups, então o dado se espalha. Além de violar o PCI DSS, é o tipo de vazamento que ninguém percebe.

**[HIGH] Uma requisição derruba o servidor** 🔬 `src/AppManager.js:46`

Se `card` vier como número em vez de texto, `cc.startsWith` lança `TypeError` dentro de um callback do banco. O Express não captura, e o processo morre. Como o banco é em memória, todos os dados vão junto.

**[CRITICAL] Credenciais de produção no código** `src/utils.js:2-4`

Senha de banco e chave `pk_live_`. Apagar do arquivo não resolve, porque continuam no histórico do git: precisam ser trocadas.

**[CRITICAL] Hash caseiro** `src/utils.js:17-23`, `src/AppManager.js:68`

O laço de 10.000 voltas parece reforço, mas só repete os 2 primeiros caracteres do base64. Resultado: `123` e `123456` geram o mesmo hash. E quem não envia senha recebe `123456`.

**[CRITICAL] God Class** `src/AppManager.js:4-139`

Uma classe abre o banco, cria tabelas, registra rotas, cobra e monta relatório. É a causa de boa parte do resto: não há como testar o pagamento sem subir tudo.

**[HIGH] Checkout sem transação** `src/AppManager.js:50-63`

São escritas independentes em sequência. Se a do pagamento falhar, o aluno fica matriculado sem pagar.

#### O que vem depois

| Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|
| MEDIUM | Exclusão de usuário deixa registros órfãos | `src/AppManager.js:131-137` | A própria resposta admite: "ficaram sujos no banco" |
| MEDIUM | N+1 no relatório financeiro | `src/AppManager.js:89-127` | Duas consultas extras por matrícula |
| MEDIUM | Callback hell com contadores manuais | `src/AppManager.js:37-77`, `83-128` | Se um ramo falhar, a resposta pode nunca sair |
| LOW | Nomes de uma letra | `src/AppManager.js:29-33` | É preciso decorar o que é cada variável |
| LOW | Código morto (`totalRevenue`, `smtpUser`, `globalCache` nunca lido) | `src/utils.js:5-10` | Faz procurar um envio de e-mail que não existe |

### Projeto 3: task-manager-api (Python/Flask, tarefas)

**Primeira impressão:** é o mais organizado e, por isso, o mais traiçoeiro. As pastas `services/` e `utils/` passam confiança, mas ao procurar quem usa cada módulo descobri que `NotificationService` nunca é chamado e que os helpers são importados e ignorados. A lógica está toda nas rotas.

#### O que eu corrigiria primeiro

**[CRITICAL] Hash de senha na resposta, em MD5 sem salt** 🔬 `models/user.py:21`, `27-32`

São dois problemas que, juntos, equivalem a senha em texto puro. `GET /users/1` devolve:

```
"password": "81dc9bdb52d04dc20036dbd8313ed055"
```

Esse é o MD5 de `1234`, que qualquer busca na internet reverte.

**[CRITICAL] Segredos no código** `app.py:13`, `services/notification_service.py:9-10`

`SECRET_KEY` e senha SMTP. A do e-mail está em um serviço que nem é usado: risco sem nenhum benefício.

**[HIGH] Token de login falso** 🔬 `routes/user_routes.py:210`

O login devolve `fake-jwt-token-2`, ou seja, texto fixo + id. Hoje nenhuma rota confere o token. O perigo é alguém passar a confiar nele achando que é um JWT de verdade.

**[HIGH] Regra de negócio nas rotas** `routes/report_routes.py:12-101` e outras

`summary_report` tem 90 linhas de consultas e cálculos dentro do handler. Só dá para testar por HTTP.

#### O que vem depois

| Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|
| MEDIUM | Regra de "atrasada" copiada em 6 lugares | `routes/*.py` | `Task.is_overdue` já existe e ninguém chama. Mudar a regra exige lembrar dos 6 |
| MEDIUM | N+1 em tasks, relatório e categorias | `routes/task_routes.py:41-57`, `routes/report_routes.py:55-68` | 100 tasks podem gerar 201 consultas |
| MEDIUM | APIs deprecated: `datetime.utcnow()` e `Query.get()` | `models/`, `routes/` | Obsoletas no Python 3.12 e no SQLAlchemy 2.0; quanto mais tarde, mais cara a migração |
| MEDIUM | `except:` sem tipo | `routes/task_routes.py:62`, `236` e outras | Engole a causa: o cliente vê "Erro interno" e o log não mostra nada |
| LOW | Imports e módulos sem uso | `app.py:7`, `utils/helpers.py`, `services/` | Dão a impressão de recursos que não existem |
| LOW | Constantes declaradas e ignoradas | `utils/helpers.py:110-116` | Alguém começou a organizar e parou no meio |

### O que levei disso para a skill

| Observação | Virou |
|---|---|
| Pastas com nome certo e conteúdo errado (projetos 1 e 3) | Regra "nomes de pasta não provam arquitetura: verifique quem importa quem" |
| Falhas que só aparecem com entrada estranha (aspas, tipo errado) | Esses casos são obrigatórios no baseline |
| Problemas que se somam (hash exposto + MD5) | Severidade definida pelo contexto, não só pela tabela |
| Correções de segurança que mudam a resposta da API | Seção `Contract Changes`, aprovada antes de refatorar |

---

## Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                         fluxo das 3 fases e regras invioláveis
└── references/
    ├── project-analysis.md          detecção de stack, banco, arquitetura e endpoints
    ├── antipatterns-catalog.md      25 anti-patterns com sinais e severidade
    ├── report-template.md           formato do relatório
    ├── mvc-guidelines.md            camadas, regra de dependência e o que não muda
    ├── refactoring-playbook.md      15 transformações com antes e depois
    └── validation.md                baseline, comparação e resumo final
```

### Decisões de design

- **`SKILL.md` curto, conhecimento nas referências.** O `SKILL.md` diz *o que fazer e quando*. Cada referência é lida só na fase que precisa dela, o que poupa contexto.
- **Parada obrigatória na Fase 2.** A skill encerra o turno depois de perguntar `[y/n]`. Um pedido anterior para "fazer tudo" não vale como confirmação.
- **O relatório mostra o que vai mudar.** As seções `Contract Changes` e `Out of Scope` deixam claro o que a pessoa está aprovando e o que continuará pendente.
- **Baseline antes de editar.** A Fase 3 sobe a versão original, registra as respostas e compara depois. "Funciona" é resultado medido, não impressão.
- **Contrato preservado.** Rotas, campos e mensagens não mudam, exceto quando a correção de segurança exige.
- **Sem falso "zero problemas".** A skill só pode afirmar que não restam anti-patterns se a reauditoria confirmar. As pendências são listadas com o motivo.
- **Acionamento só manual** (`disable-model-invocation: true`), porque a skill reescreve o projeto.

### Catálogo de anti-patterns

| Severidade | Itens | Por que entraram |
|---|---|---|
| CRITICAL | God Class, segredos no código, injeção, endpoint perigoso, senha fraca, exposição de dados, autenticação falsa | Permitem invasão ou impedem qualquer evolução |
| HIGH | Regra em controller, estado global, acoplamento, falta de transação, configuração insegura, erro que derruba o processo | Violam MVC/SOLID ou corrompem dados |
| MEDIUM | N+1, **APIs deprecated**, validação, duplicação, erros descentralizados, integridade referencial, consulta sem limite, callback hell | Afetam performance e padronização |
| LOW | Magic numbers, nomes, código morto, `print` como log | Legibilidade |

Cada item traz sinais concretos de detecção, e alguns trazem ressalvas ("não confundir", "atenção") para reduzir falsos positivos. O de APIs deprecated tem uma tabela com a versão em que cada API ficou obsoleta e o substituto, para Python, Node, Java, Go e PHP.

### Como a skill se mantém agnóstica

- As heurísticas cobrem 9 famílias de linguagem e frameworks como Django, Spring, Laravel, Rails e Gin, além dos usados aqui.
- Os sinais descrevem comportamento ("consulta dentro de loop"), não sintaxe.
- Os exemplos do playbook usam domínios fictícios (clínica, biblioteca), sem nada dos três projetos.
- As convenções nativas do framework têm prioridade sobre a estrutura de pastas sugerida.
- A mesma cópia da skill está nos três projetos, sem nenhuma adaptação.

### Desafios encontrados

| Desafio | Solução |
|---|---|
| Corrigir segurança sem quebrar clientes | Política explícita no playbook: rota perigosa exige token, falta de login vira pendência documentada |
| Trocar o hash sem bloquear usuários antigos | Migração no login: a senha antiga é aceita uma vez e regravada com scrypt |
| Saber se algo quebrou, sem testes nos projetos | Baseline na skill e um [validador independente](validation/compare.py) |
| Execuções simultâneas dividiram a mesma pasta temporária, e uma sobrescreveu arquivos da outra (só na cópia, restaurada em seguida) | `validation.md` passou a exigir `mktemp -d`. Ajuste feito depois das execuções; não altera os resultados |
| Diferenças "falsas" na comparação | A ordem do relatório financeiro original variava entre execuções; o validador passou a ordenar antes de comparar |

---

## Resultados

### Findings por severidade

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|
| code-smells-project | 7 | 6 | 10 | 4 | **27** | [audit-project-1.md](reports/audit-project-1.md) |
| ecommerce-api-legacy | 4 | 8 | 8 | 4 | **24** | [audit-project-2.md](reports/audit-project-2.md) |
| task-manager-api | 3 | 4 | 11 | 5 | **23** | [audit-project-3.md](reports/audit-project-3.md) |

A skill encontrou todos os problemas da análise manual e outros que passaram despercebidos. Dois deles, confirmados depois no código original:

- **Projeto 1, quantidade negativa:** um pedido com `quantidade: -5` é aceito, gera total de R$ -29.999,95 e *aumenta* o estoque de 10 para 15.
- **Projeto 2, matrícula herdada:** o SQLite reutiliza o id de quem foi excluído. Criei a Ana com uma compra aprovada, excluí a conta e cadastrei o Bruno, que teve o **pagamento recusado**. O relatório financeiro passou a mostrar o Bruno como pagante de R$ 497.

### Antes e depois

**Projeto 1**: de 4 arquivos para camadas por domínio

```
ANTES                     DEPOIS
app.py                    app.py                  entry point
controllers.py            src/app_factory.py      composition root
models.py                 src/config/             ambiente
database.py               src/database/           conexão, schema, seed
                          src/models/             produto, usuario, pedido, admin
                          src/services/           pedido, relatorio, notificacao
                          src/validators/         entrada por domínio
                          src/controllers/        fluxo HTTP
                          src/views/              rotas
                          src/middlewares/        erros e token de admin
```

**Projeto 2**: a God Class foi dissolvida

```
ANTES                     DEPOIS
src/app.js                src/app.js              composition root
src/AppManager.js         src/config/             ambiente
src/utils.js              src/database/           Promises, transação, schema, seed
                          src/models/             um por tabela
                          src/services/           checkout, relatório, gateway
                          src/controllers/        entrada e resposta
                          src/routes/             URLs
                          src/middlewares/        erros
                          src/utils/              erros, log, senha
```

**Projeto 3**: a organização existente foi mantida e completada

```
ANTES                     DEPOIS
app.py, database.py       app.py, database.py     factory e transação
models/                   models/                 + consultas e regras
routes/ (com a lógica)    routes/                 só URL → controller
services/ (sem uso)       controllers/            novo
utils/ (sem uso)          services/               relatórios e token
                          config/, middlewares/   novos
                          utils/                  constantes, datas, validação, erros
```

### Validação antes × depois

O script [`validation/compare.py`](validation/compare.py) não faz parte da skill. Ele sobe a versão original e a refatorada, envia as mesmas requisições e compara status e corpo.

| Projeto | Requisições | Idênticas | Mudanças intencionais | Inesperadas | Log |
|---|---|---|---|---|---|
| 1 | 46 | 37 | 9 | **0** | [project-1.txt](validation/results/project-1.txt) |
| 2 | 11 | 10 | 1 | **0** | [project-2.txt](validation/results/project-2.txt) |
| 3 | 47 | 41 | 6 | **0** | [project-3.txt](validation/results/project-3.txt) |

As mudanças intencionais são correções de segurança ou de entradas que davam erro 500. Exemplos:

| Requisição | Antes | Depois |
|---|---|---|
| `POST /login` com `admin@loja.com' --` | 200, entra como admin | 401 |
| `POST /admin/query` sem token | 200 | 403 |
| `POST /produtos` com nome `Copo d'água` | 500 | 201 |
| `POST /api/checkout` com cartão numérico | servidor cai | 400 |
| `GET /tasks/search?priority=abc` | 500 | 400 |

<details>
<summary>Logs das aplicações rodando após a refatoração</summary>

```
# Projeto 1: python app.py
WARNING src.config.settings: SECRET_KEY não definida; usando valor aleatório nesta execução
 * Serving Flask app 'src.app_factory'
 * Debug mode: off
 * Running on http://127.0.0.1:5000

$ curl -X POST localhost:5000/login -d '{"email":"joao@email.com","senha":"123456"}' ...
{"dados":{"email":"joao@email.com","id":2,"nome":"João Silva","tipo":"cliente"},"mensagem":"Login OK","sucesso":true} 200

# Projeto 2: npm start
2026-12-23T01:06:15.556Z [INFO] Frankenstein LMS rodando na porta 3000...
2026-12-23T01:06:17.486Z [INFO] Checkout concluído: curso=2 usuário=2 matrícula=2

$ curl -X POST localhost:3000/api/checkout ...
{"msg":"Sucesso","enrollment_id":2}

# Projeto 3: python seed.py && python app.py
WARNING:config.settings:SECRET_KEY não definida; usando valor aleatório nesta execução
 * Serving Flask app 'app'
 * Debug mode: off
 * Running on http://127.0.0.1:5000
```

Nos projetos 1 e 3, os testes acima usaram um banco criado pela versão original: o login funcionou e a senha foi regravada com scrypt.
</details>

### Checklist de validação

| Fase 1: Análise | P1 | P2 | P3 |
|---|---|---|---|
| Linguagem detectada corretamente | ✅ | ✅ | ✅ |
| Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express 4.22.1 | ✅ Flask 3.0.0 |
| Domínio descrito corretamente | ✅ | ✅ | ✅ |
| Número de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |

| Fase 2: Auditoria | P1 | P2 | P3 |
|---|---|---|---|
| Relatório segue o template | ✅ | ✅ | ✅ |
| Findings com arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Ordenados de CRITICAL a LOW | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 27 | ✅ 24 | ✅ 23 |
| Detecção de APIs deprecated | ✅ nenhuma no código | ✅ 9 dependências | ✅ 3 APIs |
| Pausa e pede confirmação | ✅ | ✅ | ✅ |

| Fase 3: Refatoração | P1 | P2 | P3 |
|---|---|---|---|
| Estrutura de diretórios MVC | ✅ | ✅ | ✅ |
| Configuração extraída, sem segredos no código | ✅ | ✅ | ✅ |
| Models abstraem os dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ | ✅ | ✅ |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ | ✅ | ✅ |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem | ✅ 19 | ✅ 3 | ✅ 22 |

### Comportamento em stacks diferentes

- **Flask monolítico:** a maior parte do trabalho foi separar camadas e parametrizar SQL. A conexão passou a ser uma por requisição.
- **Express:** a skill tratou problemas próprios da stack. Trocou callbacks por `async/await`, criou um wrapper para erros assíncronos (o Express 4 não os captura) e manteve uma conexão única com fila de transações, porque o banco em memória só existe na conexão que o criou.
- **Flask parcialmente organizado:** manteve `models/`, `routes/` e `services/`, extraiu controllers e removeu módulos que ninguém chamava. Foi o único projeto com APIs deprecated no próprio código.

### O que ficou pendente

Decisões que a skill não toma sozinha, detalhadas em `Out of Scope` de cada relatório:

- **Autenticação das rotas de negócio** nos três projetos. É o maior risco restante: não exponha estas APIs publicamente assim.
- Paginação das listagens e limite de tentativas de login.
- Regras de negócio indefinidas, como devolver estoque ao cancelar um pedido ou permitir recompra de curso.
- Dependências obsoletas trazidas pelo `sqlite3` do Node.
- Rotação dos segredos antigos, que continuam no histórico do git.

---

## Como Executar

### Pré-requisitos

- [Claude Code](https://code.claude.com/docs) instalado e autenticado
- Python 3.10+ (com `venv` ou [`uv`](https://docs.astral.sh/uv/))
- Node.js 18+ e npm
- Portas 3000 e 5000 livres

### Executar a skill

O código da `main` já está refatorado. Para repetir a experiência com o código original, use o commit que contém apenas a skill:

```bash
git checkout 84cf345

cd code-smells-project
claude "/refactor-arch"

cd ../ecommerce-api-legacy
claude "/refactor-arch"

cd ../task-manager-api
claude "/refactor-arch"
```

A skill mostra a análise e o relatório e espera sua resposta: `y` inicia a refatoração, `n` encerra sem alterar nada. Para salvar o relatório, informe o caminho: `/refactor-arch ../reports/audit-project-1.md`.

Para usar em outro projeto, copie a pasta `.claude/skills/refactor-arch/` para dentro dele.

### Rodar as aplicações

```bash
# Projeto 1 (http://localhost:5000)
cd code-smells-project
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python app.py

# Projeto 2 (http://localhost:3000)
cd ecommerce-api-legacy
npm install
npm start

# Projeto 3 (http://localhost:5000)
cd task-manager-api
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python seed.py
python app.py
```

Nenhuma variável de ambiente é obrigatória em desenvolvimento. As opções estão no `.env.example` de cada projeto.

### Validar a refatoração

Na raiz do repositório:

```bash
python3 validation/compare.py code-smells-project
python3 validation/compare.py ecommerce-api-legacy
python3 validation/compare.py task-manager-api
```

Cada comando instala as dependências em um diretório temporário, compara as duas versões e termina com código 0 se não houver diferença inesperada.
