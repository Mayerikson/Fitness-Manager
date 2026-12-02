# Aplicação da política de execução do Kit

O Fitness Manager já possui controles locais e específicos para seus fluxos. Esta integração é documental e de verificação: não introduz orquestrador externo, banco remoto, worker novo ou telemetria em nuvem.

## Mapeamento dos limites existentes

| Operação | Limite / mecanismo | Evidência |
|---|---|---|
| Telegram long polling | Até 50 updates por lote; long polling de até 25 s | `scripts/telegram_gateway.py` e `docs/OBSERVABILITY.md` |
| Retry de polling | Backoff exponencial limitado a 30 s | `scripts/telegram_gateway.py` |
| Áudio | Até 15 MB e 5 minutos | `fitness_manager/ingestion.py` e testes de ingestão |
| Pergunta ao modelo local | Até 3.000 caracteres; contexto até 5.000 | `fitness_manager/local_llm.py` |
| Modelo local | Timeout configurável de 5–120 s; saída 64–1.200 tokens; resposta HTTP limitada a 64 KB | `fitness_manager/local_llm.py` e testes do modelo local |
| Observabilidade | SQLite append-only, `run_id`, status canônico, reason code, duração e detalhes allowlist | `fitness_manager/observability.py` e `tests/test_observability.py` |

## Decisão de arquitetura

- Manter SQLite e o modo offline/local-first.
- Não adicionar LangGraph, Kestra, Redis, PostgreSQL, Prometheus ou Grafana ao aplicativo apenas para padronização.
- Não persistir mensagens brutas, transcrições, payloads de saúde, prompts, respostas do modelo, tokens ou IDs de chat nos traces operacionais.
- Manter o endpoint do modelo local restrito a loopback; sem fallback remoto automático.
- Manter confirmação explícita antes de gravar dados extraídos de áudio/imagem ou enviar mensagens.

## Interpretação dos status

Um `PASS` de parsing ou de fila de confirmação não significa que um registro de domínio foi persistido. A transação confirmada e o `audit_log` são a evidência da gravação efetiva. Valores estimados devem continuar identificados como estimados.

## Verificação

Execute `python -m pytest -q` no ambiente do projeto. Os testes de observabilidade, ingestão, modelo local e gateway Telegram devem permanecer no gate de regressão. Nenhuma integração externa é ativada por este documento.
