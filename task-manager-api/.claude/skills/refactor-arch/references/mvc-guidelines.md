# Guidelines de arquitetura MVC (Fase 3)

## Camadas

| Camada | Faz | Não faz |
|---|---|---|
| **Config** | Lê ambiente, define padrões seguros, expõe um objeto de configuração | Guardar segredo no código |
| **Models** | Entidades, consultas, persistência, invariantes do próprio dado | Conhecer request, response ou status HTTP |
| **Views / Routes** | Mapear URL + verbo para o controller; serializar saída | Regra de negócio, consulta ao banco |
| **Controllers** | Ler a entrada, validar, orquestrar models e services, escolher a resposta | SQL, cálculo de negócio extenso, `try/except` genérico |
| **Services** (opcional) | Regra que envolve vários models ou integração externa | HTTP |
| **Middlewares** | Tratamento de erros, autenticação, log de requisição | Regra de domínio |
| **Entry point** | Montar tudo (composition root) e iniciar | Qualquer lógica além disso |

Em uma API JSON, a "View" é a rota mais a serialização da resposta.

## Regra de dependência

```
entry point → routes → controllers → (services) → models → database
                                  config ← usada por todos, não depende de ninguém
```

A seta nunca volta: model não importa controller, service não importa rota. Erros sobem como exceções de domínio (`NotFoundError`, `ValidationError`) e o handler central as converte em HTTP.

## Quando criar services

Crie só quando a operação coordena mais de um model ou fala com sistema externo (checkout, notificação, relatório que cruza entidades). CRUD simples vai de controller a model. Service que só repassa chamadas é camada inútil.

## Estrutura de referência

Adapte nomes e local à convenção da stack.

```
<raiz ou src/>
├── config/          settings
├── database/        conexão, schema, seed
├── models/          um arquivo por entidade
├── services/        somente se necessário
├── controllers/     um arquivo por domínio
├── views/ ou routes/
├── middlewares/     error_handler, auth
└── app              composition root
```

Convenções nativas têm prioridade: Django (`apps/<nome>/{models,views,urls}.py`), Rails e Laravel (`app/...`), Spring (pacotes por camada), Go (`internal/...`), NestJS (módulos).

## Como adaptar ao ponto de partida

- **Monolítico:** crie as camadas e distribua o código. Os arquivos antigos desaparecem.
- **Parcialmente em camadas:** mantenha pastas e nomes que já funcionam. Extraia controllers das rotas, leve regra e consulta para models e services, integre ou remova módulos órfãos.
- **Já em camadas:** corrija só os achados. Não reorganize por gosto.

## O que não muda

- **Comando de start documentado.** Se o README diz `python app.py` ou `npm start`, continua funcionando a partir da mesma pasta. Um entry point fino na raiz pode delegar para `src/`.
- **Scripts auxiliares** (seed, migração) citados no README.
- **Contrato HTTP:** rotas, métodos, status, campos e mensagens.
- **Banco existente:** o schema precisa continuar compatível com dados já gravados. Mudança que `CREATE TABLE IF NOT EXISTS` não aplica em banco antigo exige migração ou vira pendência.
- **Framework e banco de dados.** Trocar a tecnologia não faz parte da refatoração. Evite dependências novas quando a biblioteca padrão ou o próprio framework resolve.

## Configuração

- Todo valor que varia por ambiente vem de variável de ambiente.
- A aplicação sobe em desenvolvimento **sem nenhuma variável definida**: segredo ausente recebe valor aleatório por processo, com aviso no log.
- Em produção (`APP_ENV=production` ou equivalente da stack), segredo ausente impede o boot.
- Debug desligado por padrão.
- Não crie variável para configuração que nada no código usa: remova o valor morto.
