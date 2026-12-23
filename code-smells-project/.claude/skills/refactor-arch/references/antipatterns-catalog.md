# Catálogo de anti-patterns (Fase 2)

## Escala de severidade

| Nível | Critério |
|---|---|
| **CRITICAL** | Falha grave de segurança ou arquitetura: expõe dados sensíveis, permite invasão, impede o funcionamento correto ou ignora por completo a separação de responsabilidades |
| **HIGH** | Violação forte de MVC/SOLID que dificulta manutenção e testes, ou risco real de corromper dados |
| **MEDIUM** | Padronização, duplicação, validação ausente, gargalo moderado de performance |
| **LOW** | Legibilidade, nomenclatura, magic numbers, código morto |

A severidade do item é o padrão. Ajuste conforme o impacto no contexto e explique o ajuste em `Impact`. Exemplo: concatenar em SQL um valor já convertido para inteiro pelo framework é menos grave do que concatenar um texto vindo do corpo da requisição.

**Agrupamento:** o mesmo problema em vários pontos é **um** achado com todas as linhas listadas. Problemas com correções diferentes são achados separados.

## Índice

| ID | Anti-pattern | Severidade |
|---|---|---|
| AP-01 | God Class / God File | CRITICAL |
| AP-02 | Credenciais e segredos hardcoded | CRITICAL |
| AP-03 | Injeção (SQL, comando, NoSQL) | CRITICAL |
| AP-04 | Endpoint perigoso ou administrativo sem proteção | CRITICAL |
| AP-05 | Senha em texto puro ou hash fraco | CRITICAL |
| AP-06 | Exposição de dados sensíveis em resposta ou log | CRITICAL |
| AP-07 | Autenticação falsa ou contornável | CRITICAL / HIGH |
| AP-08 | Regra de negócio em controller ou rota | HIGH |
| AP-09 | Estado global mutável | HIGH |
| AP-10 | Acoplamento forte, sem injeção de dependência | HIGH |
| AP-11 | Escrita em múltiplas etapas sem transação | HIGH |
| AP-12 | Configuração insegura para produção | HIGH |
| AP-13 | Erro engolido ou que derruba o processo | HIGH / MEDIUM |
| AP-14 | Query N+1 | MEDIUM |
| AP-15 | APIs e dependências deprecated | MEDIUM |
| AP-16 | Validação de entrada ausente ou incompleta | MEDIUM |
| AP-17 | Código duplicado | MEDIUM |
| AP-18 | Tratamento de erros descentralizado | MEDIUM |
| AP-19 | Integridade referencial ignorada | MEDIUM |
| AP-20 | Consulta sem limite ou agregação em memória | MEDIUM |
| AP-21 | Callback hell / fluxo assíncrono manual | MEDIUM |
| AP-22 | Magic numbers e strings | LOW |
| AP-23 | Nomenclatura ruim | LOW |
| AP-24 | Código morto e imports sem uso | LOW |
| AP-25 | Log com print/console | LOW |

---

## CRITICAL

### AP-01 God Class / God File
- **Sinais:** um arquivo ou classe com 3 ou mais responsabilidades do mapa da Fase 1; model que atende vários domínios; método que recebe o `app` e registra rotas enquanto abre conexão com o banco.
- **Não confundir:** arquivo grande e coeso, ou app minúscula de um único recurso.
- **Playbook:** PB-01

### AP-02 Credenciais e segredos hardcoded
- **Sinais:** literal atribuído a nomes como `secret`, `password`, `pass`, `token`, `api_key`, `private_key`; URL de conexão com usuário e senha; prefixos conhecidos (`pk_live_`, `sk_`, `AKIA`, `ghp_`); valor padrão real em `getenv("X", "segredo")`.
- **Não confundir:** placeholder em `.env.example`, dado de seed para desenvolvimento.
- **Ao relatar:** recomende rotacionar o segredo, pois ele continua no histórico do git.
- **Playbook:** PB-02

### AP-03 Injeção
- **Sinais:** SQL montado com `+`, f-string, template string, `%` ou `format` contendo variável; `exec`, `eval`, `system`, `shell=True` com entrada externa; objeto do corpo da requisição passado direto a um filtro NoSQL.
- **Rastreie a origem:** siga a variável até a entrada HTTP. Liste as funções afetadas e destaque o pior caso (login, por exemplo, permite entrar sem senha).
- **Playbook:** PB-03

### AP-04 Endpoint perigoso ou administrativo sem proteção
- **Sinais:** rota que executa SQL ou comando recebido, apaga ou reinicia o banco, expõe relatório financeiro, exclui usuários ou altera papéis, sem nenhuma verificação de identidade no caminho.
- **Severidade:** CRITICAL quando executa código arbitrário ou destrói dados em massa; HIGH para as demais.
- **Playbook:** PB-04

### AP-05 Senha em texto puro ou hash fraco
- **Sinais:** senha gravada ou comparada diretamente; MD5, SHA-1 ou SHA-256 sem salt; "criptografia" caseira; codificação base64 usada como hash; senha padrão atribuída quando nenhuma é enviada.
- **Playbook:** PB-05

### AP-06 Exposição de dados sensíveis em resposta ou log
- **Sinais:** serializador que inclui senha ou hash; health check que devolve segredo, caminho de banco ou flag de debug; log com número de cartão, senha, token ou chave; stack trace ou mensagem interna de exceção (`str(e)`, `err.message`) devolvida ao cliente.
- **Severidade:** CRITICAL para credenciais e dados de pagamento; MEDIUM para mensagens internas de erro.
- **Playbook:** PB-06, PB-10

### AP-07 Autenticação falsa ou contornável
- **Sinais:** token previsível (texto fixo + id); login que devolve token que nenhuma rota verifica; operação em nome de um usuário existente sem conferir a senha; papel (`role`) definido livremente pelo cliente no cadastro.
- **Severidade:** CRITICAL se um token forjado dá acesso; HIGH se o token ainda não protege nada ou se a falha é de autorização.
- **Playbook:** PB-04

## HIGH

### AP-08 Regra de negócio em controller ou rota
- **Sinais:** handler com cálculo, decisão de domínio, várias consultas ao banco ou mais de ~30 linhas; a regra só pode ser testada por HTTP. Também vale para regra de negócio (desconto, notificação) escondida dentro de função de acesso a dados.
- **Playbook:** PB-07

### AP-09 Estado global mutável
- **Sinais:** `global x`; variável de módulo alterada em runtime (`cache = {}`, contador); conexão única compartilhada entre threads (`check_same_thread=False`); lista em memória usada como armazenamento; valor primitivo exportado que nunca reflete a atualização.
- **Playbook:** PB-08

### AP-10 Acoplamento forte, sem injeção de dependência
- **Sinais:** construtor que instancia banco, SMTP ou gateway concreto; módulo que importa a conexão global; impossível trocar a dependência em teste sem monkeypatch.
- **Playbook:** PB-08

### AP-11 Escrita em múltiplas etapas sem transação
- **Sinais:** dois ou mais INSERT/UPDATE/DELETE dependentes sem `BEGIN`/`COMMIT`/`ROLLBACK`; retorno antecipado depois da primeira escrita; verificação de saldo ou estoque separada do débito (condição de corrida); erro no meio que deixa a conexão compartilhada com escrita pendente.
- **Playbook:** PB-09

### AP-12 Configuração insegura para produção
- **Sinais:** `debug=True` fixo (em alguns frameworks o debugger permite executar código remotamente); CORS liberado para qualquer origem; servidor de desenvolvimento exposto em `0.0.0.0`; ausência de limite em endpoint de login.
- **Severidade:** HIGH para debug fixo; MEDIUM para CORS aberto.
- **Playbook:** PB-02

### AP-13 Erro engolido ou que derruba o processo
- **Sinais:** `except:` sem tipo; `catch {}` vazio; callback que recebe `err` e não verifica; mensagem de sucesso enviada sem conferir se a operação deu certo; exceção lançada dentro de callback assíncrono, fora do alcance do framework, encerrando o processo.
- **Severidade:** HIGH se uma requisição derruba o processo ou se o cliente recebe sucesso falso; MEDIUM nos demais casos.
- **Playbook:** PB-10, PB-13

## MEDIUM

### AP-14 Query N+1
- **Sinais:** consulta dentro de `for`, `forEach` ou `map`; relação lazy acessada em loop de serialização; série de `COUNT` por valor que um `GROUP BY` resolve.
- **Ao relatar:** estime o custo ("100 pedidos com 5 itens = 601 consultas").
- **Playbook:** PB-11

### AP-15 APIs e dependências deprecated
Verifique a versão instalada **e** a versão da linguagem. Indique desde quando está obsoleta e o equivalente moderno.

| Obsoleto | Desde | Usar |
|---|---|---|
| Python `datetime.utcnow()`, `utcfromtimestamp()` | 3.12 | `datetime.now(timezone.utc)` |
| Python `imp`, `distutils`, `asyncio.get_event_loop()` sem loop | 3.12 e 3.14 | `importlib`, `setuptools`, `asyncio.run()` |
| SQLAlchemy `Model.query.get()`, `Query.get()` | 2.0 (legacy) | `db.session.get(Model, id)` |
| SQLAlchemy / Flask-SQLAlchemy `Model.query` | 2.0 (legacy) | `db.session.execute(db.select(Model))` |
| SQLAlchemy `declarative_base` de `ext.declarative` | 2.0 | `DeclarativeBase` |
| Flask `before_first_request`, `FLASK_ENV` | removidos na 2.3 | inicialização na factory, `FLASK_DEBUG` |
| Pydantic `@validator`, `.dict()` | 2.0 | `@field_validator`, `.model_dump()` |
| FastAPI `@app.on_event` | 0.93 | `lifespan` |
| Node `new Buffer()` | 6 | `Buffer.from()` / `Buffer.alloc()` |
| Node `url.parse()`, `querystring` | 11 e 14 | `new URL()`, `URLSearchParams` |
| Node `crypto.createCipher` | removido na 22 | `createCipheriv` |
| JS `String.prototype.substr` | Anexo B | `slice` / `substring` |
| Express `body-parser` avulso | 4.16 | `express.json()` |
| Express `app.del`, `res.send(status)`, `res.json(obj, status)` | removidos na 5 | `app.delete`, `res.sendStatus`, `res.status().json()` |
| npm `request`, `moment` | 2020 | `fetch`, `Intl` / `date-fns` / `luxon` |
| Mongoose com callbacks | removidos na 7 | `async/await` |
| Java `new Date(y,m,d)`, `SimpleDateFormat` compartilhado | Java 8 | `java.time` |
| Spring `WebSecurityConfigurerAdapter` | 5.7 | bean `SecurityFilterChain` |
| Go `io/ioutil` | 1.16 | `io`, `os` |
| PHP `mysql_*`, `utf8_encode` | 5.5 e 8.2 | PDO, `mb_convert_encoding` |

A tabela não é exaustiva: verifique também outras APIs que você saiba estarem obsoletas. Para dependências, procure avisos `deprecated` no lockfile e versões principais sem suporte. Se nada for encontrado, declare isso no relatório.
- **Playbook:** PB-12

### AP-16 Validação de entrada ausente ou incompleta
- **Sinais:** campo do corpo usado sem checar presença ou tipo (`dados["x"]` que vira 500); comparação numérica com valor que pode ser texto; conversão sem tratamento (`int(arg)`); regra presente na criação e ausente na atualização; quantidade negativa aceita; atualização de registro inexistente que devolve sucesso.
- **Playbook:** PB-14

### AP-17 Código duplicado
- **Sinais:** mesmo bloco de serialização, validação ou cálculo em 2 ou mais lugares; lista de valores válidos repetida; helper pronto que ninguém usa enquanto a lógica é copiada.
- **Playbook:** PB-14

### AP-18 Tratamento de erros descentralizado
- **Sinais:** `try/except` idêntico em todos os handlers; respostas de erro em formatos diferentes; ausência de handler ou middleware global.
- **Playbook:** PB-10

### AP-19 Integridade referencial ignorada
- **Sinais:** exclusão que deixa registros órfãos; tabela sem `FOREIGN KEY`; coluna de e-mail sem `UNIQUE` quando o código supõe unicidade; SQLite sem `PRAGMA foreign_keys = ON`; criação de registro com id de usuário inexistente.
- **Playbook:** PB-09

### AP-20 Consulta sem limite ou agregação em memória
- **Sinais:** listagem sem paginação; carregar a tabela inteira para contar ou somar.
- **Atenção:** paginação obrigatória muda o contrato. Corrija a agregação e trate paginação como parâmetro opcional ou pendência.
- **Playbook:** PB-11

### AP-21 Callback hell / fluxo assíncrono manual
- **Sinais:** 3 ou mais níveis de callback; contador manual para saber quando tudo terminou; `self = this`; resposta que nunca é enviada se um ramo falha.
- **Playbook:** PB-13

## LOW

### AP-22 Magic numbers e strings
- **Sinais:** limites, percentuais, status ou papéis literais na lógica. Constante já declarada e não usada também conta.
- **Playbook:** PB-15

### AP-23 Nomenclatura ruim
- **Sinais:** variáveis de uma letra fora de loops curtos; abreviações (`cid`, `usr`); parâmetro que encobre função nativa (`id`, `type`, `list`); nome que contradiz o que o código faz.
- **Atenção:** nomes de campos JSON fazem parte do contrato. Renomeie internamente e mantenha o campo externo.
- **Playbook:** PB-15

### AP-24 Código morto e imports sem uso
- **Sinais:** import não referenciado; função, classe ou dependência que ninguém usa. Confirme com busca antes de relatar.
- **Playbook:** PB-15

### AP-25 Log com print/console
- **Sinais:** `print` ou `console.log` como mecanismo de log, sem nível nem configuração.
- **Playbook:** PB-15
