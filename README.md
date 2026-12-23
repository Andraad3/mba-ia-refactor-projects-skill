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

Problemas levantados pela leitura do código antes da criação da skill. As linhas se referem ao código original (commit `6d1ce62`).

### Projeto 1: code-smells-project (Python/Flask, e-commerce)

| Severidade | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | SQL Injection por concatenação | `models.py:109-111`, `289-297` e outras | O login aceita `admin@loja.com' --` com qualquer senha |
| CRITICAL | Endpoints `/admin/query` e `/admin/reset-db` abertos | `app.py:47-78` | Qualquer pessoa executa SQL ou apaga o banco |
| CRITICAL | Senhas em texto puro, devolvidas pela API | `models.py:83`, `99`, `126-129` | Um `GET /usuarios` entrega todas as credenciais |
| CRITICAL | `SECRET_KEY` no código e exposta em `/health` | `app.py:7`, `controllers.py:289` | O segredo fica público no repositório e na API |
| HIGH | Conexão SQLite global compartilhada entre threads | `database.py:4-10` | Requisições simultâneas misturam transações |
| HIGH | Regra de desconto e estoque dentro do acesso a dados | `models.py:133-169`, `256-262` | Não dá para testar a regra sem banco |
| MEDIUM | Queries N+1 na listagem de pedidos | `models.py:177-200`, `209-232` | 100 pedidos com 5 itens geram 601 consultas |
| MEDIUM | Validação duplicada e divergente entre POST e PUT | `controllers.py:28-54`, `72-90` | O PUT aceita categoria inválida que o POST recusa |
| MEDIUM | `try/except` repetido que devolve `str(e)` | `controllers.py` (todos os handlers) | Vaza detalhes internos e dificulta padronizar erros |
| LOW | Magic numbers nas faixas de desconto | `models.py:257-262` | A regra fica implícita |
| LOW | `print` usado como log | `controllers.py:8`, `57`, `208-210` | Sem nível nem filtro |

### Projeto 2: ecommerce-api-legacy (Node.js/Express, LMS)

| Severidade | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | God Class com banco, rotas, regra e pagamento | `src/AppManager.js:4-139` | Nada pode ser testado ou alterado isoladamente |
| CRITICAL | Credenciais de produção no código | `src/utils.js:2-4` | Senha do banco e chave do gateway expostas |
| CRITICAL | Número do cartão e chave do gateway no log | `src/AppManager.js:45` | Vazamento de dado de pagamento (PCI DSS) |
| CRITICAL | Hash caseiro (`badCrypto`) e senha padrão `123456` | `src/utils.js:17-23`, `src/AppManager.js:68` | `123` e `123456` geram o mesmo hash |
| HIGH | Checkout em várias escritas sem transação | `src/AppManager.js:50-63` | Uma falha no meio deixa matrícula sem pagamento |
| HIGH | Cartão enviado como número derruba o servidor | `src/AppManager.js:46` | Uma requisição anônima tira a API do ar |
| MEDIUM | N+1 no relatório financeiro | `src/AppManager.js:89-127` | Duas consultas extras por matrícula |
| MEDIUM | Callback hell com contadores manuais | `src/AppManager.js:37-77`, `83-128` | Fluxo frágil e ordem de resposta imprevisível |
| MEDIUM | Exclusão de usuário deixa registros órfãos | `src/AppManager.js:131-137` | A própria mensagem de resposta admite o problema |
| LOW | Nomes como `u`, `e`, `p`, `cid`, `cc` | `src/AppManager.js:29-33` | Leitura difícil |
| LOW | Código morto (`totalRevenue`, `globalCache`, `smtpUser`) | `src/utils.js:5-10` | Sugere recursos que não existem |

### Projeto 3: task-manager-api (Python/Flask, tarefas)

| Severidade | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | Hash de senha devolvido pela API | `models/user.py:21` | Exposto em `GET /users/<id>`, no cadastro e no login |
| CRITICAL | Senhas em MD5 sem salt | `models/user.py:27-32` | Reversível com tabelas prontas |
| CRITICAL | `SECRET_KEY` e senha SMTP no código | `app.py:13`, `services/notification_service.py:9-10` | Segredos públicos |
| HIGH | Token de login previsível (`fake-jwt-token-<id>`) | `routes/user_routes.py:210` | Pode ser adivinhado |
| HIGH | Regra de negócio nas rotas, sem controllers | `routes/report_routes.py:12-101` e outras | As pastas sugerem camadas que não existem de fato |
| MEDIUM | N+1 em tasks, relatório e categorias | `routes/task_routes.py:41-57`, `routes/report_routes.py:55-68` | O custo cresce com o número de registros |
| MEDIUM | Cálculo de atraso copiado em 6 lugares | `routes/*.py` | `Task.is_overdue` existe e ninguém usa |
| MEDIUM | APIs deprecated: `datetime.utcnow()` e `Query.get()` | `models/`, `routes/` | Obsoletas no Python 3.12 e no SQLAlchemy 2.0 |
| MEDIUM | `except:` sem tipo | `routes/task_routes.py:62`, `236` e outras | Esconde a causa das falhas |
| LOW | Imports e módulos sem uso | `app.py:7`, `utils/helpers.py`, `services/` | `NotificationService` nunca é chamado |
| LOW | Constantes declaradas e não usadas | `utils/helpers.py:110-116` | Os mesmos valores aparecem literais nas rotas |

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

A skill encontrou todos os problemas da análise manual e outros que passaram despercebidos. O melhor exemplo está no projeto 2: o SQLite reutiliza ids, então excluir o usuário 1 fazia o próximo cadastrado **herdar a matrícula e o pagamento dele**.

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
