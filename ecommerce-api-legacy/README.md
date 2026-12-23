# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

Nenhuma variável é obrigatória.

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |

O `npm start` não carrega o `.env` sozinho. Defina a variável no ambiente (`PORT=4000 npm start`) ou, no Node 20.6+, copie `.env.example` para `.env` e use `node --env-file=.env src/app.js`.

## Estrutura

```
src/
├── app.js         monta as dependências e inicia o servidor
├── config/        leitura do ambiente
├── database/      conexão, transações, schema e seed
├── models/        acesso a dados, um arquivo por entidade
├── services/      checkout, relatório e gateway de pagamento (simulado)
├── controllers/   entrada, validação e resposta HTTP
├── routes/        URL + verbo → controller
├── middlewares/   erros
└── utils/         erros de domínio, log e hash de senha
```

## Comportamentos a conhecer

- **Checkout com e-mail já cadastrado exige a senha (`pwd`) da conta.** Senha ausente ou incorreta responde 401. Quem se cadastrou sem senha não consegue comprar de novo com o mesmo e-mail, pois não há redefinição de senha.
- **O relatório financeiro e a exclusão de usuários não têm autenticação.** Não exponha a API publicamente sem resolver isso.
- Excluir um usuário mantém suas matrículas e pagamentos, que passam a aparecer como `Unknown` no relatório.
