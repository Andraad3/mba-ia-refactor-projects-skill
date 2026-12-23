================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 7 | HIGH: 6 | MEDIUM: 10 | LOW: 4

## Findings

### [CRITICAL] SQL Injection em quase todas as consultas (AP-03)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-297
Description: O SQL é montado por concatenação. Textos da requisição entram direto na consulta em `login_usuario`, `buscar_produtos`, `criar_produto`, `atualizar_produto`, `criar_usuario` e `criar_pedido`. Nas linhas 28, 68, 92 e 174 o valor já chega como inteiro pela rota, e em 188, 192, 220 e 224 vem do banco: o risco é menor, mas o padrão é o mesmo.
Impact: Pior caso: `POST /login` com email `admin@loja.com' --` entra como administrador com qualquer senha. `GET /produtos/busca?q=` aceita `UNION SELECT` e devolve a tabela de usuários. Um apóstrofo legítimo no nome de um produto causa erro 500.
Recommendation: Usar consultas parametrizadas (`?`) em todos os acessos. (PB-03)

### [CRITICAL] Endpoint que executa SQL arbitrário (AP-04)
File: app.py:59-78
Description: `POST /admin/query` executa qualquer SQL recebido no corpo, sem verificar identidade.
Impact: Qualquer pessoa com acesso à porta lê, altera ou apaga o banco inteiro.
Recommendation: Exigir `X-Admin-Token` igual à variável `ADMIN_TOKEN` (sem a variável, sempre 403) e aceitar somente leitura, garantida pela conexão do banco. (PB-04)

### [CRITICAL] Reset do banco sem proteção (AP-04)
File: app.py:47-57
Description: `POST /admin/reset-db` apaga as quatro tabelas sem autenticação.
Impact: Uma única requisição anônima destrói todos os dados.
Recommendation: Exigir o mesmo `X-Admin-Token` e apagar tudo em uma transação. (PB-04)

### [CRITICAL] Senhas em texto puro (AP-05)
File: models.py:109-111, 126-129; database.py:75-83
Description: A senha é gravada como recebida e comparada dentro do próprio SQL. O seed também grava senhas legíveis.
Impact: Quem ler o `loja.db` obtém todas as senhas, muitas vezes reutilizadas em outros serviços.
Recommendation: Gravar com `generate_password_hash` (Werkzeug, já instalado com o Flask). No login, senhas antigas em texto puro continuam válidas e são regravadas com hash. (PB-05)

### [CRITICAL] Senhas e segredo expostos nas respostas (AP-06)
File: models.py:83, 99; controllers.py:287-289
Description: `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `senha`. `GET /health` devolve `secret_key`, `db_path` e `debug`.
Impact: Um visitante anônimo obtém a senha de todos os usuários, inclusive a do administrador, com um GET.
Recommendation: Serializar por lista de campos permitidos e remover esses quatro campos. (PB-06)

### [CRITICAL] SECRET_KEY no código-fonte (AP-02)
File: app.py:7; controllers.py:289
Description: A chave `minha-chave-…` está literal em dois arquivos.
Impact: Quem lê o repositório pode forjar qualquer dado que o Flask venha a assinar com ela (sessões, tokens). Hoje nada no código assina dados, mas a chave já está comprometida.
Recommendation: Ler `SECRET_KEY` do ambiente, com valor aleatório em desenvolvimento e obrigatória em produção. Trocar a chave, pois a atual continua no histórico do git. (PB-02)

### [CRITICAL] God Files sem separação por domínio (AP-01)
File: models.py:1-314; app.py:1-88
Description: `models.py` reúne consultas de quatro domínios, serialização, regra de pedido e cálculo de desconto. `app.py` mistura configuração, rotas, handlers, SQL e inicialização.
Impact: Mudar um domínio exige mexer em arquivo compartilhado por todos, e nenhuma regra pode ser testada isoladamente.
Recommendation: Dividir em camadas, com um arquivo por domínio, conforme `Proposed Structure`. (PB-01)

### [HIGH] Login sem efeito e rotas sem autorização (AP-07)
File: controllers.py:167-186; app.py:14-16, 18-19, 23-26, 28
Description: O login devolve os dados do usuário, mas não cria sessão nem token, e nenhuma rota verifica quem chama. `usuario_id` do pedido vem livre do corpo.
Impact: Qualquer pessoa altera produtos, lista dados pessoais, vê o faturamento e cria pedidos em nome de outro usuário.
Recommendation: Introduzir autenticação exige decisão de produto e quebraria os clientes atuais; ver `Out of Scope`. (PB-04)

### [HIGH] Quantidade do pedido sem validação corrompe estoque e total (AP-16)
File: controllers.py:195-201; models.py:139-146, 163-166
Description: A quantidade não é validada. Além disso, o estoque é conferido item a item, sem somar produtos repetidos no mesmo pedido.
Impact: Quantidade `-5` cria um pedido com total negativo e aumenta o estoque. Dois itens de 6 unidades do mesmo produto passam com estoque 10 e o deixam em -2. Severidade elevada porque corrompe dados.
Recommendation: Exigir quantidade inteira maior que zero e debitar com `UPDATE ... WHERE estoque >= ?`. (PB-14, PB-09)

### [HIGH] Pedido gravado sem transação segura (AP-11)
File: models.py:133-169
Description: A verificação de estoque é separada do débito e não há `rollback` se algo falhar entre o INSERT do pedido e o commit.
Impact: Duas compras simultâneas podem vender a mesma unidade. Uma falha no meio deixa o pedido parcial pendente na conexão compartilhada, e o próximo commit de qualquer rota o grava.
Recommendation: Usar uma transação única com débito condicional e rollback automático. (PB-09)

### [HIGH] Conexão global compartilhada e acoplada (AP-09, AP-10)
File: database.py:4-11; models.py:1; controllers.py:3; app.py:4
Description: Uma conexão SQLite global, com `check_same_thread=False`, atende todas as threads. As demais camadas importam `get_db` diretamente, e o caminho do banco é fixo.
Impact: Requisições simultâneas misturam transações. Não há como testar com outro banco sem monkeypatch.
Recommendation: Abrir uma conexão por requisição, fechada no teardown, com caminho vindo da configuração. Injetar models em services e controllers. (PB-08)

### [HIGH] Regra de negócio e SQL fora da camada correta (AP-08)
File: controllers.py:208-210, 247-250, 264-290; models.py:137-146, 256-262
Description: O controller dispara notificações e o health check executa SQL. As faixas de desconto e a montagem do pedido ficam dentro do acesso a dados.
Impact: Alterar desconto ou notificação exige mexer em HTTP ou SQL, e testar exige banco e servidor.
Recommendation: Criar services de pedido, relatório e notificação, e mover as consultas para os models. (PB-07)

### [HIGH] Debug fixo e servidor aberto à rede (AP-12)
File: app.py:8, 88
Description: `debug=True` está fixo e o servidor escuta em `0.0.0.0`.
Impact: O debugger do Werkzeug fica acessível pela rede. Ele expõe código em erros e, com o PIN obtido, permite executar Python no servidor.
Recommendation: Deixar debug desligado e host `127.0.0.1` por padrão, configuráveis por ambiente. (PB-02)

### [MEDIUM] Entrada inválida vira erro 500 ou sucesso falso (AP-16)
File: controllers.py:26-50, 66-92, 118-121, 148-158, 169-174, 190-201, 239-245; models.py:275-283, 294-297; app.py:61-62
Description: Tipos não são checados, corpo ausente quebra login e status, e `preco_min=abc` lança exceção. O PUT de produto não valida tamanho do nome nem categoria, ao contrário do POST. `preco_max=0` é ignorado. Atualizar o status de um pedido inexistente devolve sucesso.
Impact: Erros do cliente aparecem como falha do servidor, produtos inválidos entram pelo PUT e o cliente recebe confirmação de algo que não ocorreu.
Recommendation: Criar validadores únicos, preservando mensagens e ordem atuais, e devolver 404 para pedido inexistente. (PB-14)

### [MEDIUM] Tratamento de erros repetido que expõe detalhes internos (AP-18, AP-06)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78
Description: Todos os handlers de `controllers.py` repetem `except Exception` e devolvem `str(e)`. A maioria nem registra o erro. 404 e 405 do framework saem em HTML.
Impact: O cliente vê mensagens do SQLite, o que facilita a injeção, enquanto a equipe fica sem log para diagnosticar.
Recommendation: Usar exceções de domínio e um handler central, com log completo e mensagem genérica ao cliente. (PB-10)

### [MEDIUM] Queries N+1 em pedidos e contagens repetidas (AP-14)
File: models.py:139-166, 177-200, 209-232, 239-254
Description: A listagem faz uma consulta por pedido e outra por item. O relatório faz cinco consultas na mesma tabela.
Impact: 100 pedidos com 5 itens custam 601 consultas em `GET /pedidos`.
Recommendation: Carregar itens com `LEFT JOIN` e agregar o relatório em uma consulta. (PB-11)

### [MEDIUM] Integridade referencial ausente (AP-19)
File: database.py:26-53; models.py:65-70, 126-131, 148-151
Description: Não há chaves estrangeiras nem unicidade de email. Pedidos aceitam usuário inexistente, e excluir um produto deixa itens de pedido órfãos.
Impact: Surgem contas duplicadas, pedidos sem dono e itens exibidos como "Desconhecido".
Recommendation: Validar usuário e email na aplicação e declarar `FOREIGN KEY` de pedido para usuário e de item para pedido em bancos novos. Produtos excluídos mantêm o comportamento atual. (PB-09)

### [MEDIUM] Serialização e validação duplicadas (AP-17)
File: models.py:12-21, 31-40, 304-313, 79-86, 95-102, 171-201, 203-233; controllers.py:28-46, 72-90
Description: O produto é serializado em três lugares, o usuário em dois, e as duas listagens de pedidos são cópias. A validação de produto está copiada e já divergiu.
Impact: Um campo novo exige várias edições, e esquecer uma gera respostas inconsistentes.
Recommendation: Manter uma função de serialização por entidade e um validador de produto. (PB-14)

### [MEDIUM] CORS aberto e login sem limite de tentativas (AP-12)
File: app.py:9, 21
Description: `CORS(app)` aceita qualquer origem, e `/login` não limita tentativas.
Impact: Qualquer site pode consumir a API pelo navegador do visitante, e senhas podem ser testadas por força bruta.
Recommendation: Tornar as origens configuráveis por `CORS_ORIGINS`, mantendo `*` como padrão para não quebrar clientes. Limite de tentativas em `Out of Scope`. (PB-02)

### [MEDIUM] Dependências com vulnerabilidades conhecidas (AP-15)
File: requirements.txt:1-2
Description: `flask-cors==5.0.1` tem três avisos moderados (CVE-2024-6839, CVE-2024-6844, CVE-2024-6866), corrigidos na 6.0.0. `flask==3.1.1` tem um aviso baixo (CVE-2026-27205), corrigido na 3.1.3. Fonte: OSV.dev.
Impact: Exposição prática baixa: o projeto não usa regras de CORS por caminho nem sessão. O risco surge se passar a usar.
Recommendation: Atualizar para `flask==3.1.3` e `flask-cors==6.0.0`, validando os endpoints. A segunda é troca de versão principal. (PB-12)

### [MEDIUM] Seed cria administrador conhecido em qualquer ambiente (custom)
File: database.py:56-84
Description: Se a tabela de produtos estiver vazia no boot, são inseridos produtos e usuários, incluindo um administrador com senha fraca. A existência de usuários não é verificada.
Impact: Uma instalação de produção nasce com credencial pública. Esvaziar os produtos e reiniciar duplica os usuários.
Recommendation: Não executar o seed com `APP_ENV=production` e verificar cada tabela separadamente. Em desenvolvimento, o seed continua automático. (PB-02)

### [MEDIUM] Listagens sem paginação (AP-20)
File: models.py:7, 75, 206, 174, 299
Description: Todas as listagens carregam a tabela inteira.
Impact: Tempo e memória crescem junto com os dados.
Recommendation: Paginação obrigatória mudaria o contrato; ver `Out of Scope`. (PB-11)

### [MEDIUM] Regras de pedido incompletas (custom)
File: controllers.py:242-250; models.py:242-243, 275-283
Description: Cancelar um pedido só imprime "Devolver estoque", sem devolver. Qualquer transição de status é aceita, como de entregue para pendente. O faturamento soma pedidos cancelados.
Impact: O estoque fica menor que o real após cancelamentos e o relatório superestima a receita.
Recommendation: São regras de negócio a definir; ver `Out of Scope`.

### [LOW] Magic numbers e strings (AP-22)
File: models.py:257-262; controllers.py:47-52, 242, 285-286; app.py:36, 88
Description: Faixas de desconto, limites, categorias, status, versão e porta estão literais. `ambiente` é sempre "producao", mesmo em desenvolvimento.
Impact: O significado fica implícito, e o health check informa um ambiente falso.
Recommendation: Extrair constantes e obter `ambiente` da configuração. (PB-15)

### [LOW] Nomenclatura ruim (AP-23)
File: controllers.py:14, 56, 64, 98, 136, 160; models.py:24, 54, 65, 89, 187, 191, 219, 223
Description: `id` encobre a função nativa do Python, e `cursor2`/`cursor3` não dizem o que percorrem.
Impact: Leitura mais difícil e risco de confusão em manutenção.
Recommendation: Renomear para `produto_id`, `usuario_id` e afins, sem mudar os campos JSON. (PB-15)

### [LOW] Imports sem uso (AP-24)
File: models.py:2; database.py:2
Description: `sqlite3` e `os` são importados e nunca usados nesses arquivos.
Impact: Ruído que sugere dependências inexistentes.
Recommendation: Remover. (PB-15)

### [LOW] Log com print e dados pessoais (AP-25)
File: app.py:56, 83-86; controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250
Description: Todo o log usa `print`, sem nível. As linhas 161, 179 e 182 registram o email do usuário.
Impact: Não dá para filtrar por gravidade, e dados pessoais vão para a saída padrão.
Recommendation: Usar `logging`, registrando ids em vez de emails. (PB-15)

## Deprecated APIs
| API | File | Deprecated since | Replacement |
|---|---|---|---|
| Nenhuma encontrada | - | - | - |

As versões vulneráveis de dependências estão em finding próprio (AP-15).

## Proposed Structure
```
code-smells-project/
├── app.py                       entry point (python app.py continua valendo)
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── src/
    ├── app_factory.py           composition root
    ├── constants.py
    ├── errors.py                exceções de domínio
    ├── config/settings.py
    ├── database/                connection.py, schema.py, seed.py
    ├── models/                  produto, usuario, pedido, admin
    ├── services/                pedido, relatorio, notificacao
    ├── controllers/             produto, usuario, pedido, relatorio, sistema, admin
    ├── validators/              entrada por domínio
    ├── views/                   rotas (blueprints) por domínio
    └── middlewares/             error_handler, admin_auth
```

## Contract Changes

Segurança:
- POST /admin/query: aberto → exige `X-Admin-Token`, senão 403; comandos de escrita passam a ser recusados com 400 (execução de SQL arbitrário)
- POST /admin/reset-db: aberto → exige `X-Admin-Token`, senão 403 (destruição de dados)
- GET /usuarios e GET /usuarios/<id>: o campo `senha` é removido (exposição de credenciais)
- GET /health: `secret_key`, `db_path` e `debug` são removidos (exposição de segredo)
- Todas as rotas: erros 500 devolvem mensagem genérica em vez de `str(e)` (vazamento interno)

Correção de dados e validação:
- POST /pedidos: quantidade zero, negativa ou não inteira 201/500 → 400; soma de itens repetidos acima do estoque 201 → 400; usuário inexistente 201 → 400 (corrupção de dados)
- POST /usuarios: email já cadastrado 201 → 400 (conta duplicada)
- PUT /pedidos/<id>/status: pedido inexistente 200 → 404 (sucesso falso)
- PUT /produtos/<id>: nome com menos de 2 ou mais de 200 caracteres e categoria inválida 200 → 400 (mesma regra do POST)
- Rotas com corpo JSON ou filtro de preço: corpo malformado ou tipo errado 500 → 400 (erro do cliente)
- GET /produtos/busca: `preco_max=0` deixa de ser ignorado
- Rotas inexistentes ou método errado: 404/405 em HTML → mesmo status em JSON
- GET /health: `ambiente` reflete `APP_ENV` em vez de ser sempre "producao"

Operação:
- O servidor escuta em `127.0.0.1` por padrão; para expor na rede, definir `HOST=0.0.0.0`

## Out of Scope
- Autenticação e autorização das demais rotas (AP-07): exige decidir papéis, formato de token e adaptação dos clientes.
- Limite de tentativas no login (AP-12): exige armazenamento compartilhado ou dependência nova, ou regra no proxy.
- Paginação (AP-20): obrigatória quebraria clientes; pode entrar depois como parâmetro opcional.
- Devolução de estoque, transições de status e cancelados no faturamento (custom): dependem de regra de negócio.
- Chaves estrangeiras e email único em `loja.db` já existente (AP-19): exigem migração e limpeza dos dados. A validação na aplicação vale para todos os bancos.
- Trocar segredos já publicados e limpar o histórico do git (AP-02): ação manual do responsável.

================================
Total: 27 findings
================================
