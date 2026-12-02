# Contratos de dados — Fitness Manager

## Versões

- `fitness.workout-entry.v1`: contrato aplicado antes de inserir séries.
- `fitness.execution-event.v1`: versão registrada em metadados de eventos operacionais.

## Contrato de série

| Campo | Tipo | Regra |
|---|---|---|
| `exercise` | string | obrigatório, 1–160 caracteres |
| `sets` | integer | 1–20 |
| `reps` | integer | 1–100 |
| `load_kg` | number/null | 0–500, finito |
| `rir` | number/null | 0–10, finito |
| `session_id` | integer | deve referenciar sessão existente |

Campos opcionais desconhecidos não devem ser reinterpretados. Alterações incompatíveis
exigem nova versão do contrato, testes de migração e atualização dos consumidores.

## Eventos

Eventos de observabilidade aceitam apenas campos operacionais permitidos, status
canônicos e códigos de motivo. Texto livre, prompts, transcrições, credenciais e
dados pessoais de saúde não são armazenados nos detalhes de telemetria.

## Responsabilidades

- CLI/UI: validar entrada antes de persistir.
- Camada de domínio: aplicar limites e regras de consistência.
- SQLite: manter constraints, integridade referencial e auditoria append-only.
- Consumidor: rejeitar eventos incompatíveis e registrar erro sem prosseguir silenciosamente.


## Contrato de estimativa nutricional por imagem

`fitness.meal-image-estimate.v1` está especificado em
`workflows/nutrition-image-intake.md`. Valores derivados de imagem permanecem
estimativas e exigem `review_status=confirmed` antes de persistir como refeição.
O payload inválido ou inconclusivo não avança para o banco.

