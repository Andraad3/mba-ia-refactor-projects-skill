================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 4 | HIGH: 8 | MEDIUM: 8 | LOW: 4

## Findings

### [CRITICAL] Número de cartão e chave do gateway gravados no log (AP-06)
File: src/AppManager.js:45
Description: Cada checkout com curso válido escreve no console o número completo do cartão (`cc`) e a chave do gateway de pagamento (`config.paymentGatewayKey`), inclusive quando o pagamento é recusado.
Impact: Quem lê os logs (operação, agregadores, backups) obtém dados de cartão e a credencial de produção do gateway. Armazenar o número de cartão em log em texto puro viola o PCI DSS.
Recommendation: Remover os dois valores do log; registrar apenas identificadores internos (curso, usuário, matrícula). (PB-06)

### [CRITICAL] Credenciais de produção no código-fonte (AP-02)
File: src/utils.js:2-4
Description: Usuário e senha de banco (`admin_master` / `senha_sup…`) e chave do gateway (`pk_live_12…`) estão escritos no código versionado. `dbUser` e `dbPass` não são usados; a chave só é usada no log da linha 45 do `AppManager.js`. A porta também é fixa (src/utils.js:6).
Impact: Qualquer pessoa com acesso ao repositório tem as credenciais. Apagá-las do arquivo não basta, pois continuam no histórico do git.
Recommendation: Remover as credenciais (nada funcional depende delas) e ler `PORT` do ambiente, com padrão 3000. **Rotacionar a senha e a chave, ação manual sua.** (PB-02)

### [CRITICAL] Hash de senha caseiro, senha padrão e seed em texto puro (AP-05)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha, sem salt. Só os 12 primeiros bits da senha importam. Quem não envia `pwd` recebe a senha `"123456"`, e o usuário do seed é gravado em texto puro (`'123'`).
Impact: Existem no máximo 4.096 hashes possíveis. Confirmado executando a função isolada: `123456`, `123` e `1999abc` geram o mesmo `MTMTMTMTMT`; `senhaforte` e `segredo` geram `c2c2c2c2c2`.
Recommendation: Usar `crypto.scrypt` assíncrono, com salt por usuário e comparação em tempo constante, também no seed. Sem senha enviada, gravar um valor inutilizável. Não há hashes antigos a migrar, pois o banco é em memória. (PB-05)

### [CRITICAL] God Class `AppManager` (AP-01)
File: src/AppManager.js:4-139
Description: Uma única classe abre a conexão, cria o schema, insere o seed, registra rotas, valida entrada, processa pagamento, grava em cinco tabelas e monta o relatório financeiro.
Impact: Não há separação de responsabilidades. Nenhuma regra pode ser testada sem subir HTTP e banco, e qualquer mudança mexe no mesmo arquivo.
Recommendation: Dividir em config, database, models, services, controllers, routes e middlewares, e remover `AppManager.js` e `utils.js`. (PB-01)

### [HIGH] Uma requisição anônima derruba o processo (AP-13)
File: src/AppManager.js:46, src/AppManager.js:68, src/AppManager.js:93
Description: Com `card` numérico, `cc.startsWith` lança `TypeError`. Com `pwd` numérico (usuário novo), `Buffer.from(pwd)` lança `TypeError`. No relatório, `enrollments.length` falha se a consulta retornar erro. As três exceções ocorrem dentro de callbacks do sqlite3, fora do alcance do Express.
Impact: Um POST com `"card": 4111222233334444` encerra o servidor. Como o banco é em memória (src/AppManager.js:7), todos os dados são perdidos junto.
Recommendation: Validar os tipos na entrada e usar async/await, com toda rejeição chegando ao middleware de erro. (PB-10, PB-13)

### [HIGH] Rotas administrativas sem proteção (AP-04)
File: src/AppManager.js:80-129, src/AppManager.js:131-137
Description: O relatório financeiro (receita, nomes de alunos e valores pagos) e a exclusão de usuários não verificam identidade.
Impact: Qualquer cliente lê o faturamento e pode excluir todos os usuários, iterando os ids.
Recommendation: Exige definir autenticação e papéis, uma decisão de produto. Ver `Out of Scope`. (PB-04)

### [HIGH] Checkout em nome de usuário existente sem conferir a senha (AP-07)
File: src/AppManager.js:40-43, src/AppManager.js:73-75
Description: Se o e-mail já existe, a matrícula e o pagamento são registrados para esse usuário e `pwd` é ignorado.
Impact: Quem conhece o e-mail de alguém cria matrículas e pagamentos na conta dessa pessoa.
Recommendation: Conferir a senha com `scrypt` quando o e-mail já existir e responder 401 se não bater. (PB-04, PB-05)

### [HIGH] Checkout grava em quatro tabelas sem transação (AP-11)
File: src/AppManager.js:50-63, src/AppManager.js:69-72
Description: Os INSERTs em `users`, `enrollments`, `payments` e `audit_logs` são independentes. Além disso, o usuário é criado (linha 69) antes da decisão de pagamento (linhas 46-48).
Impact: Falha no pagamento deixa matrícula sem pagamento. Pagamento recusado deixa um usuário novo gravado sem compra.
Recommendation: Decidir o pagamento antes da primeira escrita e gravar tudo em uma transação com rollback. Como a conexão é única, serializar as transações. (PB-09)

### [HIGH] Integridade referencial ausente e reutilização de ids (AP-19)
File: src/AppManager.js:12-16, src/AppManager.js:133-135
Description: Nenhuma tabela tem `FOREIGN KEY`, `email` não tem `UNIQUE` e a exclusão deixa `enrollments.user_id` apontando para um usuário inexistente. O SQLite reutiliza o maior id excluído em `INTEGER PRIMARY KEY` sem `AUTOINCREMENT`.
Impact: Severidade elevada por corromper dados. Ao excluir o usuário 1 logo após o boot, o próximo cadastrado recebe o id 1 e **herda a matrícula e o pagamento de R$ 997** do anterior. Dois checkouts simultâneos com o mesmo e-mail novo podem criar usuários duplicados.
Recommendation: Ativar `PRAGMA foreign_keys`, declarar as chaves e `UNIQUE` em `email`. Usar `ON DELETE SET NULL` em `enrollments.user_id`: preserva o registro financeiro e mantém o relatório mostrando `Unknown`, como hoje. (PB-09)

### [HIGH] Erros de banco ignorados ou mascarados (AP-13)
File: src/AppManager.js:38, src/AppManager.js:57-60, src/AppManager.js:104-115, src/AppManager.js:133-135
Description: A exclusão e o log de auditoria não verificam `err` e respondem sucesso. Erro na consulta de curso vira 404. No relatório, erros de usuário e pagamento viram `Unknown` e `0`.
Impact: O cliente recebe confirmação de exclusão que não ocorreu, a auditoria pode se perder sem aviso e o relatório pode mostrar receita errada.
Recommendation: Propagar toda falha ao middleware de erro (500) e incluir a auditoria na transação. (PB-10)

### [HIGH] Regra de negócio dentro das rotas (AP-08)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: Os handlers de checkout (~50 linhas) e do relatório (~50 linhas) contêm aprovação de pagamento, criação de usuário, matrícula, cálculo de receita e SQL.
Impact: As regras só podem ser exercitadas por HTTP e não podem ser reutilizadas.
Recommendation: Extrair `CheckoutService` e `ReportService`; os controllers ficam só com entrada e resposta. (PB-07)

### [HIGH] Dependências concretas criadas e importadas internamente (AP-10)
File: src/AppManager.js:1-2, src/AppManager.js:5-8, src/AppManager.js:46
Description: O construtor instancia `sqlite3.Database(':memory:')`, a configuração é importada como módulo global e a decisão do gateway está embutida no handler.
Impact: Não é possível trocar banco ou gateway em testes, nem integrar um gateway real sem reescrever o checkout.
Recommendation: Criar as dependências no composition root e injetá-las por construtor, incluindo um `PaymentGateway` simulado. (PB-08)

### [MEDIUM] N+1 no relatório financeiro (AP-14)
File: src/AppManager.js:83-128
Description: Há uma consulta por curso e mais duas por matrícula (usuário e pagamento).
Impact: O custo é 1 + C + 2×M consultas. Com 10 cursos de 100 alunos cada, são 2.011 consultas por requisição.
Recommendation: Uma única consulta com `LEFT JOIN` e ordem definida. (PB-11)

### [MEDIUM] Sem tratamento central de erros; stack trace exposto (AP-18)
File: src/app.js:5-10, src/AppManager.js:35-55, src/AppManager.js:84
Description: Cada callback monta sua própria resposta de erro e não há middleware de erro. JSON malformado cai no handler padrão do Express, que devolve HTML com o stack trace quando `NODE_ENV` não é `production`.
Impact: Respostas inconsistentes e exposição de caminhos internos do servidor.
Recommendation: Criar erros de domínio e um middleware único, mantendo o formato atual em texto puro. (PB-10)

### [MEDIUM] Validação de entrada incompleta (AP-16)
File: src/AppManager.js:29-35, src/AppManager.js:132-133
Description: O checkout só testa presença: não verifica tipos nem formato de e-mail, e ignora `pwd` ausente. A exclusão aceita qualquer `:id` e responde sucesso mesmo se o usuário não existir.
Impact: Causa as quedas descritas em AP-13 e permite dados inválidos no banco (ex.: `eml: "x"`).
Recommendation: Exigir texto em `card` e `pwd` (400). As demais regras rejeitariam requisições hoje aceitas; ver `Out of Scope`. (PB-14)

### [MEDIUM] Matrícula e cobrança duplicadas (custom)
File: src/AppManager.js:14, src/AppManager.js:43-63
Description: O checkout não verifica se o usuário já está matriculado no curso, e a tabela não impede a repetição.
Impact: Reenviar a requisição (duplo clique, retry) registra outra matrícula e outro pagamento, inflando a receita.
Recommendation: Depende de regra de negócio (recompra é permitida?). Ver `Out of Scope`.

### [MEDIUM] Callback hell e contadores manuais (AP-21)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:83-128
Description: Há até seis níveis de callbacks, `self = this` e contadores (`coursesPending`, `enrPending`) para detectar o fim do trabalho, com o bloco de conclusão duplicado (linhas 96-98 e 119-121).
Impact: Fluxo difícil de seguir. A ordem do relatório depende de qual consulta termina primeiro.
Recommendation: Adaptar o driver para Promises uma única vez e usar `async/await`. (PB-13)

### [MEDIUM] Dependências transitivas obsoletas (AP-15)
File: package.json:11, package-lock.json:37, package-lock.json:164, package-lock.json:767, package-lock.json:831, package-lock.json:1078, package-lock.json:1482, package-lock.json:1573, package-lock.json:1722, package-lock.json:2117
Description: Nove pacotes marcados como `deprecated` no lockfile, todos trazidos por `sqlite3` 5.1.7.
Impact: O próprio aviso de `tar` 6.2.1 e `glob` 7.2.3 menciona vulnerabilidades conhecidas. Atuam principalmente na instalação e compilação do módulo nativo, não ao atender requisições.
Recommendation: Exige trocar ou subir a versão principal do driver. Ver `Out of Scope`. (PB-12)

### [MEDIUM] Relatório sem limite e agregação em memória (AP-20)
File: src/AppManager.js:83, src/AppManager.js:92, src/AppManager.js:108-110
Description: O relatório carrega todos os cursos e matrículas, sem paginação, e soma a receita em JavaScript.
Impact: Memória e tamanho da resposta crescem com o total de matrículas.
Recommendation: Selecionar só as colunas usadas, na consulta única do AP-14. A soma aproveita as mesmas linhas, pois a resposta já lista cada aluno. Paginação: ver `Out of Scope`. (PB-11)

### [MEDIUM] Estado global mutável (AP-09)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:59
Description: `globalCache` recebe uma entrada por usuário que compra e nunca é lido. `totalRevenue` é um primitivo exportado que nunca é atualizado.
Impact: Severidade reduzida porque nada lê esse estado. O efeito é consumo de memória crescente.
Recommendation: Remover os dois, em vez de encapsular. (PB-08)

### [LOW] Magic numbers e strings (AP-22)
File: src/AppManager.js:21, src/AppManager.js:46, src/AppManager.js:48, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:19-22
Description: Prefixo de cartão `"4"`, status `"PAID"`/`"DENIED"`, senha padrão e parâmetros do hash aparecem como literais na lógica.
Impact: A regra de aprovação fica implícita e a repetição favorece divergências.
Recommendation: Extrair constantes nomeadas. (PB-15)

### [LOW] Nomenclatura ruim (AP-23)
File: src/AppManager.js:4, src/AppManager.js:29-33, src/AppManager.js:52, src/AppManager.js:89, src/AppManager.js:102, src/utils.js:12, src/utils.js:17
Description: Há variáveis como `u`, `e`, `p`, `cid`, `cc`, `enr` e nomes genéricos como `AppManager`, `logAndCache` e `badCrypto`.
Impact: Leitura mais lenta e intenção pouco clara.
Recommendation: Renomear internamente e manter os campos JSON (`usr`, `eml`, `pwd`, `c_id`, `card`). (PB-15)

### [LOW] Código morto (AP-24)
File: src/AppManager.js:2, src/AppManager.js:104, src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:25
Description: Não são usados: o import `totalRevenue`, a coluna `email` consultada no relatório, `dbUser`, `dbPass`, `smtpUser` e a exportação de `globalCache`.
Impact: Sugere integrações (SMTP, banco externo) que não existem.
Recommendation: Remover. (PB-15)

### [LOW] Log com console (AP-25)
File: src/app.js:13, src/AppManager.js:45, src/utils.js:13
Description: `console.log` é o único mecanismo de log, sem nível nem data.
Impact: Não é possível separar erros de mensagens informativas.
Recommendation: Criar um módulo fino de log com nível e data, sem nova dependência. (PB-15)

## Deprecated APIs

Nenhuma API obsoleta encontrada no código de `src/` (`express.json()`, `Buffer.from()` e `substring()` são atuais). Os avisos vêm de dependências transitivas; o lockfile não informa a data da obsolescência.

| API | File | Deprecated since | Replacement |
|---|---|---|---|
| `@npmcli/move-file` 1.1.2 | package-lock.json:37 | aviso no lockfile | `@npmcli/fs` |
| `are-we-there-yet` 3.0.1 | package-lock.json:164 | aviso no lockfile | sem substituto indicado |
| `gauge` 4.0.4 | package-lock.json:767 | aviso no lockfile | sem substituto indicado |
| `glob` 7.2.3 | package-lock.json:831 | aviso no lockfile | versão atual de `glob` |
| `inflight` 1.0.6 | package-lock.json:1078 | aviso no lockfile | `lru-cache` |
| `npmlog` 6.0.2 | package-lock.json:1482 | aviso no lockfile | sem substituto indicado |
| `prebuild-install` 7.1.3 | package-lock.json:1573 | aviso no lockfile | depende do autor do módulo nativo |
| `rimraf` 3.0.2 | package-lock.json:1722 | aviso no lockfile | `rimraf` 4 ou superior |
| `tar` 6.2.1 | package-lock.json:2117 | aviso no lockfile | versão atual de `tar` |

## Proposed Structure

```
ecommerce-api-legacy/
├── .env.example
├── README.md
├── api.http
├── package.json
└── src/
    ├── app.js                      composition root (npm start continua igual)
    ├── config/settings.js
    ├── database/
    │   ├── database.js             Promises + transação serializada
    │   ├── schema.js
    │   └── seed.js
    ├── models/
    │   ├── userModel.js
    │   ├── courseModel.js
    │   ├── enrollmentModel.js
    │   ├── paymentModel.js
    │   └── auditLogModel.js
    ├── services/
    │   ├── checkoutService.js
    │   ├── reportService.js
    │   └── paymentGateway.js       gateway simulado
    ├── controllers/
    │   ├── checkoutController.js
    │   ├── reportController.js
    │   └── userController.js
    ├── routes/
    │   ├── checkoutRoutes.js
    │   ├── reportRoutes.js
    │   └── userRoutes.js
    ├── middlewares/
    │   ├── asyncHandler.js
    │   └── errorHandler.js
    └── utils/
        ├── errors.js
        ├── logger.js
        └── password.js
```

## Contract Changes
- POST /api/checkout, e-mail já cadastrado: `pwd` ignorado → senha ausente ou incorreta responde 401 em texto puro (AP-07). **Atenção:** quem se cadastrou sem `pwd` não conseguirá comprar de novo com o mesmo e-mail, pois não há redefinição de senha. Este item pode ser recusado separadamente.
- POST /api/checkout, `card` ou `pwd` que não seja texto: `card` não textual e `pwd` numérico derrubavam o processo → 400 `Bad Request` (AP-13, AP-16). `pwd` não textual que hoje é aceito, como lista ou qualquer valor para usuário existente, também passa a dar 400.
- POST /api/checkout, falha interna: erro ao buscar o curso respondia 404 e erro na auditoria respondia 200 → ambos 500 (AP-13).
- DELETE /api/users/:id, falha no banco: 200 com mensagem de sucesso → 500 (AP-13).
- GET /api/admin/financial-report, falha parcial: queda do processo ou dados incorretos → 500 (AP-13).
- GET /api/admin/financial-report, ordem: cursos e alunos na ordem em que as consultas terminam → ordem crescente de id (AP-14, AP-21). Campos e valores não mudam.
- Qualquer rota com JSON malformado: 400 em HTML com stack trace → 400 `Bad Request` em texto puro (AP-18).

Continuam iguais: as três rotas, seus campos, as mensagens existentes e as respostas de sucesso.

## Out of Scope
- Autenticação do relatório e da exclusão de usuários (AP-04): não há login nem papéis no sistema. **As duas rotas continuarão públicas após a Fase 3**; não exponha a API sem resolver isso.
- Destino de matrículas e pagamentos ao excluir usuário (AP-19): serão mantidos e desvinculados, sem apagar registro financeiro. A mensagem atual da rota também é mantida.
- Matrícula duplicada (custom): falta definir se a recompra é permitida.
- 404 ao excluir usuário inexistente, formato de e-mail e tipos de `usr`/`eml` (AP-16): rejeitariam requisições hoje aceitas.
- Paginação do relatório (AP-20): muda o contrato da resposta.
- Dependências obsoletas do `sqlite3` (AP-15): exige trocar ou subir a versão principal do driver.
- Rotação das credenciais expostas (AP-02): ação manual, fora do código.

================================
Total: 24 findings
================================
