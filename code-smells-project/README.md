# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (exceto com `APP_ENV=production`).

## Configuração

Nenhuma variável é obrigatória em desenvolvimento. As opções estão em `.env.example`; os valores são lidos do ambiente:

| Variável | Padrão | Uso |
|---|---|---|
| `APP_ENV` | desenvolvimento | `production` exige `SECRET_KEY` e desliga os dados de exemplo |
| `APP_DEBUG` | `false` | Modo debug do Flask |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Endereço do servidor |
| `DATABASE_PATH` | `loja.db` | Arquivo do SQLite |
| `CORS_ORIGINS` | `*` | Origens permitidas, separadas por vírgula |
| `SECRET_KEY` | aleatória por execução | Chave do Flask |
| `ADMIN_TOKEN` | nenhum | Libera as rotas `/admin/*` |

As rotas `/admin/reset-db` e `/admin/query` exigem o cabeçalho `X-Admin-Token` com o valor de `ADMIN_TOKEN`. A segunda aceita somente leitura.

## Estrutura

```
app.py               entry point
src/
├── app_factory.py   monta a aplicação e injeta as dependências
├── config/          leitura do ambiente
├── database/        conexão, tabelas e dados de exemplo
├── models/          consultas e persistência
├── services/        regras de pedido, relatório e notificação
├── validators/      validação da entrada
├── controllers/     fluxo HTTP
├── views/           rotas (blueprints)
└── middlewares/     erros e proteção administrativa
```
