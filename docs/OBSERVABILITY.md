# Operational observability

## What is recorded

The Telegram gateway appends one row per relevant operation to SQLite table `execution_events`:

- `run_id`: non-identifying correlation ID for one message handling operation;
- `component` and `action`: the code path being exercised;
- `status`: `PASS`, `FAIL`, `BLOCKED`, `SKIPPED`, `NOT_RUN`, or `NOT_APPLICABLE`;
- `reason_code`: stable, non-free-form explanation;
- `duration_ms`: elapsed time when measured;
- `details_json`: allowlisted categorical or numeric metadata only.

Use:

```bash
python scripts/fitness_manager.py trace --limit 50
python scripts/fitness_manager.py trace --run-id fm-YYYYMMDDTHHMMSS-xxxxxxxx
```

The command prints the most recent events or one correlated execution. It does not print the ingestion payload or health records.

## What is deliberately excluded

Operational traces do not contain raw Telegram messages, transcripts, prompts, model responses, sender/chat IDs, tokens, or health payloads. The allowlist in `fitness_manager/observability.py` drops unknown fields and free-form strings. Do not weaken that allowlist to make debugging more convenient.

The three persistence layers have distinct purposes:

| Store | Purpose | Content |
|---|---|---|
| `execution_events` | Operational explainability | Correlation, stage/action, status, reason code, duration, safe metadata |
| `integration_events` | Ingestion workflow | Pending/unsupported/confirmed event and the structured data needed for explicit confirmation |
| `audit_log` | Domain persistence audit | Table, operation, and affected record ID |

## Bounded execution

- Telegram long polling waits up to 25 seconds and requests at most 50 updates per batch.
- Polling errors use exponential retry delay capped at 30 seconds.
- Audio input is limited by the existing 15 MB and 5-minute checks.
- Local model questions are limited to 3,000 characters; context is capped at 5,000 characters.
- Local model timeout is configurable from 5 to 120 seconds (default 90).
- Local model output budget is configurable from 64 to 1,200 tokens (default 700).
- Local model response bodies are limited to 64 KB.
- The model endpoint remains loopback-only. No remote fallback is introduced.

## Interpretation

A `PASS` on `await_confirmation` means the candidate was parsed and queued for human confirmation. It does **not** mean a health record was committed. A `PASS` on `confirm_record` means the confirmation transaction returned successfully. The domain audit log is the evidence for the actual database write.

No chain-of-thought is stored. Explanations consist of reason codes, validated outcomes, IDs, and measurable evidence.


## Alignment with the Kit execution contract

This project already implements bounded local execution and privacy-preserving traces. Keep the existing SQLite store and allowlisted details; do not add a remote telemetry stack solely for standardization. The project-specific mapping and current limits are documented in `KIT-EXECUTION-POLICY.md`.
