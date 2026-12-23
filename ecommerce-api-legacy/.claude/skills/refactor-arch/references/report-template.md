# Template do relatório de auditoria (Fase 2)

Regras de preenchimento:

- Ordem: CRITICAL → HIGH → MEDIUM → LOW. Dentro do nível, maior impacto primeiro.
- `File` traz caminho relativo ao projeto e linhas exatas (`a.py:10-24`, ou várias separadas por vírgula). Nunca "vários arquivos".
- `Description` diz o que o código faz de errado **neste projeto**. `Impact` diz a consequência concreta. `Recommendation` diz a correção que a Fase 3 aplicará.
- As contagens de `Summary` e `Total` têm de bater com a lista. Conte depois de escrever.
- `Deprecated APIs` é obrigatória, mesmo que o resultado seja "nenhuma encontrada".
- `Contract Changes` lista tudo que um cliente da API perceberá. É o que o usuário está aprovando.
- `Out of Scope` lista achados que a Fase 3 não vai resolver e por quê.

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome>
Stack:   <linguagem> + <framework e versão>
Files:   <n> analyzed | ~<n> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <Nome do anti-pattern> (<AP-xx>)
File: <arquivo:linhas>
Description: <o que está errado>
Impact: <consequência concreta>
Recommendation: <correção> (<PB-xx>)

### [HIGH] ...

### [MEDIUM] ...

### [LOW] ...

## Deprecated APIs
| API | File | Deprecated since | Replacement |
|---|---|---|---|

## Proposed Structure
<árvore da estrutura MVC que a Fase 3 criará>

## Contract Changes
- <método e rota>: <antes> → <depois> (<motivo>)

## Out of Scope
- <achado>: <motivo>

================================
Total: <n> findings
================================
```

Problema fora do catálogo usa `(custom)` no lugar do ID.
