# Análise de projeto (Fase 1)

## 1. Linguagem e gerenciador de dependências

Procure primeiro o manifesto; ele vale mais do que a contagem de extensões.

| Manifesto | Linguagem |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python |
| `package.json` (`tsconfig.json` → TypeScript) | JavaScript / TypeScript |
| `pom.xml`, `build.gradle(.kts)` | Java / Kotlin |
| `go.mod` | Go |
| `composer.json` | PHP |
| `Gemfile` | Ruby |
| `*.csproj`, `*.sln` | C# |
| `Cargo.toml` | Rust |
| `mix.exs` | Elixir |

Sem manifesto, use a extensão predominante e os imports. Com vários manifestos, trate como monorepo e pergunte qual é o alvo se não for evidente.

## 2. Framework e versão

Confirme no manifesto **e** no uso real; dependência declarada e nunca importada é um achado, não o framework.

| Sinal no código | Framework |
|---|---|
| `Flask(__name__)`, `Blueprint`, `add_url_rule` | Flask |
| `FastAPI()`, `APIRouter` | FastAPI |
| `urlpatterns`, `INSTALLED_APPS` | Django |
| `express()`, `express.Router()` | Express |
| `fastify()`, `new Koa()`, `@Controller()` + `@Module()` | Fastify, Koa, NestJS |
| `@RestController`, `@SpringBootApplication` | Spring Boot |
| `gin.Default()`, `echo.New()`, `http.HandleFunc` | Gin, Echo, net/http |
| `Route::get`, `artisan` | Laravel |
| `Rails.application.routes` | Rails |
| `WebApplication.CreateBuilder`, `[ApiController]` | ASP.NET Core |

Versão: a do lockfile, se houver; senão a do manifesto, indicando o intervalo (`^4.18`).

## 3. Banco de dados

- Driver ou ORM nas dependências (sqlite3, psycopg, mysql, SQLAlchemy, Sequelize, Prisma, TypeORM, Mongoose, Hibernate, GORM, Eloquent, ActiveRecord).
- Tabelas: `CREATE TABLE`, `__tablename__`, `@Entity`, `schema.prisma`, migrations.
- Observe onde a conexão nasce, quem a compartilha e se o banco é arquivo, memória ou servidor.

## 4. Mapa da arquitetura atual

Para cada arquivo, anote quais responsabilidades ele tem:

| Responsabilidade | Sinais |
|---|---|
| Roteamento | registro de URL e verbo HTTP |
| Fluxo HTTP | leitura de request, montagem de response, status |
| Regra de negócio | cálculos, decisões, transições de estado |
| Acesso a dados | SQL, chamadas de ORM, conexão |
| Configuração | portas, URLs, credenciais, flags |
| Integração | e-mail, pagamento, filas, HTTP externo |

Classifique:

- **Monolítica**: um ou poucos arquivos acumulam 3 ou mais responsabilidades.
- **Parcialmente em camadas**: há pastas de camadas, mas a responsabilidade vaza (ex.: regra de negócio na rota, model que só declara colunas, serviço que ninguém chama).
- **Em camadas**: cada arquivo tem um papel e a dependência aponta em uma direção.

Nomes de pasta não provam arquitetura: uma pasta `services/` pode estar vazia ou nunca ser importada. Verifique quem importa quem.

## 5. Domínio

Deduza pelas tabelas, rotas e nomes. Descreva em uma linha: tipo de sistema + entidades principais.

## 6. Inventário de endpoints

Liste todos os pares método + caminho, incluindo os registrados por loop, decorator ou prefixo de blueprint/router. Esse inventário é a base da validação na Fase 3.

## 7. Contagem de arquivos

Conte arquivos de código-fonte da aplicação com um comando, não de cabeça. Exclua dependências, ambientes virtuais, build, cache, lockfiles, bancos, documentação e `.claude/`. Conte linhas do mesmo conjunto.

## Formato do resumo

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework e versão>
Dependencies:  <principais dependências>
Domain:        <tipo de sistema (entidades)>
Architecture:  <classificação: justificativa em uma linha>
Source files:  <n> files analyzed (~<n> lines)
DB:            <banco e forma de acesso>
DB tables:     <tabelas>
Endpoints:     <n>
Start command: <comando documentado>
================================
```
