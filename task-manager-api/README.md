# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. O código está organizado em camadas MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

O seed apaga os dados existentes antes de inserir os de exemplo.

## Configuração

Nenhuma variável é obrigatória em desenvolvimento. Veja `.env.example` para a lista completa e como carregá-la.

- Por padrão, a API só aceita conexões da própria máquina. Defina `HOST=0.0.0.0` para expô-la na rede ou em contêiner.
- Com `APP_ENV=production`, `SECRET_KEY` é obrigatória.
- As rotas **não exigem autenticação**. O login devolve um token assinado, mas nenhuma rota o verifica ainda.

## Estrutura

```
app.py          create_app() e inicialização
config/         configuração lida do ambiente
database.py     instância do SQLAlchemy, transação e busca por id
models/         entidades e consultas
services/       relatórios e token de login
controllers/    leitura da entrada, validação e resposta
routes/         URL e verbo HTTP para o controller
middlewares/    conversão de erros em JSON
utils/          constantes, datas, validação e exceções
```
