# Validação (Fase 3)

O objetivo é provar, comparando antes e depois, que a refatoração não quebrou a aplicação.

## 1. Baseline (antes de editar)

1. Crie um diretório temporário novo e exclusivo desta execução com `mktemp -d` (ou equivalente) e copie para ele o projeto original, sem bancos locais nem dependências. Não reutilize pastas com nome fixo (`orig/`, `baseline/`): outra execução pode estar usando o mesmo local.
2. Instale as dependências em ambiente isolado, também fora do projeto (venv temporário, `npm ci` na cópia). Nunca instale no sistema. Se a ferramenta padrão não estiver disponível, tente uma equivalente (ex.: `uv` no lugar de `venv`).
3. Confira se a porta está livre. Não encerre processos que você não iniciou; use outra porta se for preciso.
4. Rode o seed, se houver, e suba com o comando documentado.
5. Escreva um script temporário que chama **todos** os endpoints do inventário e grava status e corpo. Cubra por endpoint:
   - caso de sucesso;
   - recurso inexistente, quando houver id;
   - entrada inválida (campo ausente, tipo errado, valor fora do limite);
   - texto com aspas simples nos campos que chegam ao banco.
6. Deixe requisições destrutivas (exclusão, reset) e as que derrubam o processo para o fim.
7. Encerre o servidor pelo PID que você iniciou.

Se a aplicação original não sobe, registre o motivo. Nesse caso a comparação fica restrita à leitura do código, e isso precisa constar no resumo.

## 2. Depois de editar

1. **Boot:** suba com o comando documentado, com banco novo e sem variáveis de ambiente. O log não pode ter erro.
2. **Endpoints:** rode o mesmo script, na mesma ordem, e compare status e corpo. Ignore apenas valores voláteis (timestamps, tokens).
3. **Classifique cada diferença:**
   - prevista em `Contract Changes` do relatório: aceita;
   - entrada que dava 500 ou derrubava o processo e agora recebe 4xx, ou agora funciona: correção;
   - qualquer outra: regressão. Corrija e rode tudo de novo.
4. **Proteções:** teste os endpoints protegidos sem token, com token errado e com o correto.
5. **Banco antigo:** se o projeto persiste em arquivo, teste o código novo com um banco criado pela versão original (login de usuário antigo incluído).
6. **Falha no meio:** para operações transacionais, force um erro e confirme que nada foi gravado.
7. **Reauditoria:** percorra de novo o catálogo sobre o código final. Buscas úteis: segredos literais, SQL concatenado, APIs deprecated, consulta em loop, `except:` sem tipo, imports sem uso.
8. **Limpeza:** encerre os processos que iniciou e remova do projeto bancos, caches e scripts temporários gerados na validação.

## 3. Resumo final

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore com uma linha explicando cada pasta>

## Findings Resolved
<n> de <total>: <por severidade>

## Validation
  ✓ Application boots without errors (<comando>)
  ✓ All endpoints respond correctly (<n> requisições: <n> idênticas, <n> mudanças previstas)
  ✓ <demais verificações executadas>

## Contract Changes
<lista final, igual à do relatório ou com as diferenças explicadas>

## Remaining Issues
<pendências com o motivo, ou "nenhuma">

## Next Steps
<ações do usuário: rotacionar segredos, definir variáveis de ambiente>
================================
```

Só escreva "Zero anti-patterns remaining" se a reauditoria realmente não encontrou nada e não há pendências.
