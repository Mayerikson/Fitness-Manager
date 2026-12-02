# Developer handoff

## Current state

Fitness Manager 5.1.0-beta.6 is a single-user, local-first beta. The repository contains a portable Skill entry point, role prompts, bounded workflows, a modular Python/SQLite CLI, backup and restore operations, automated tests, CI, adapters, governance modules, and product documentation.

## Implemented versus planned

### Implemented
- SQLite schema and CLI for profile, measurements, food, workouts, runs, check-ins, and plan decisions.
- Local backup, SHA-256 manifest, SQLite integrity validation, and pre-restore safety copy.
- Optional AES-256-GCM encrypted copy for a local Google Drive desktop-sync directory.
- Append-only historical event records and basic audit triggers.
- Automated unit/regression tests and GitHub Actions CI. The beta verification below records the local test count and the status of remote CI.
- Telegram text and voice/audio ingestion with optional local faster-whisper transcription, temporary-file cleanup, transcript preview, explicit confirmation, invalid-value rejection, per-update error isolation, and persistent offset advancement.
- Optional UI/UX Pro Max integration guidance (not vendored).
- PWA design brief; no production PWA implementation yet.

### Not implemented / not yet verified
- Native PWA or mobile application; only the Telegram voice adapter is implemented, while browser microphone capture and the mobile API remain planned.
- Autonomous LLM subagents; agent files are role prompts.
- Automatic daily backup scheduler. Backups are currently manual.
- Supabase synchronization.
- End-to-end integration tests in every supported agent host.
- SAST, dependency vulnerability scanning, penetration testing, or independent security certification.

## Beta verification — 2026-11-28

The 5.1.0-beta.5 source snapshot was checked on Linux with Python 3.12.14. All application data used in the checks was synthetic.

| Status | Check | Evidence |
| --- | --- | --- |
| PASS | Full automated suite | `python -m unittest discover -s tests -v` ran 58 tests successfully, including the optional encrypted backup and restore test. |
| PASS | Release hygiene | `python scripts/audit_release.py .` returned `RELEASE AUDIT: PASS`. |
| PASS | Telegram confirmation and deduplication | An isolated scenario called `scripts.telegram_gateway.handle_message` with a simulated client. An unauthorized sender had no effect. An authorized message created only a pending event. Confirmation saved one measurement. Replaying the original message and repeating confirmation left one event and one measurement. |
| PASS | Separate SQLite recovery | The isolated scenario ran `python scripts/fitness_manager.py backup` and `python scripts/fitness_manager.py restore --from <backup>` against temporary storage. The restored database contained the expected records and `PRAGMA integrity_check` returned `ok`. |
| NOT_RUN | Windows, remote CI, and live integrations | Windows installation and permissions, GitHub Actions runs, the real Telegram bot, actual speech transcription and Drive synchronization were outside this local verification. |

Next action: verify installation and restore on Windows with a synthetic database, then validate one live Telegram confirmation cycle before calling the personal beta stable.

## Important conventions
- Keep the root entry point named `SKILL.md`.
- Preserve the author's internal `MODULE.md` naming. Claude Code discovers Skills through `SKILL.md`; arbitrary `MODULE.md` files are loaded explicitly by the root Skill or adapter.
- The MYK SPEC project remains separate at https://github.com/Mayerikson/Spec.
- Do not bundle private course PDFs, spreadsheets, exercise tables, extracted course text, personal profiles, databases, or backups.
- UI/UX Pro Max is an optional development-time tool; do not make it a runtime dependency.

## First-run checklist
1. Install Python 3.10+.
2. Run `python scripts/fitness_manager.py init`.
3. Set the private profile with `python scripts/fitness_manager.py profile set ...`.
4. Run `python scripts/fitness_manager.py report`.
5. Install the Skill in one host using the matching adapter.
6. Run `python -m unittest discover -s tests -v`.
7. Run `python scripts/audit_release.py .`.
8. Create a local backup and test restoration with synthetic data before entering personal data.
9. Configure encrypted Google Drive backup only after installing the optional dependency, setting a strong local passphrase, and verifying the desktop sync directory.

## Release gates
- Unit tests pass on supported Python versions.
- `scripts/audit_release.py` passes.
- No personal data, secrets, private course material, database, or backup is present.
- Backup and restore are tested with synthetic data.
- README, changelog, and code agree.
- Third-party dependencies and notices are reviewed.


## v5.1 multimodal input update
The beta now supports Telegram voice/audio ingestion through optional local faster-whisper transcription. It previews the transcript and structured event and requires `/confirmar ID` before saving. The raw audio is temporary and deleted. Install `requirements-audio.txt` and allow the model weights to cache on first use. PWA/mobile microphone capture, IndexedDB offline queue, and authenticated local API remain specified but not implemented.


## v5.1.0-beta.3 reliability update
- `/peso 0`, zero waist, zero sets/repetitions, and zero food quantities are rejected before confirmation.
- SQLite integrity failures during `/confirmar` are caught and the affected pending event is moved to terminal `error` status.
- Telegram updates are isolated; a failing update no longer blocks subsequent updates, and the polling offset advances per update.
- `measure` defaults to today's date when `--date` is omitted.
- The release audit now flags `__pycache__` directories instead of silently skipping them. CI removes transient caches before running the audit.
- Automatic exercise substitution remains a workflow specification, not a validated biomechanical equivalence engine.


## v5.1.0-beta.3 natural-language parser reliability
- Added regression coverage for the seven reported Portuguese phrases.
- Normalized Portuguese diacritics and peripheral punctuation before parsing.
- Generated spoken-number parsing for the 101–199 range.
- Preserved original exercise spelling and accents using source-offset mapping.
- Clarified the three-screen UX direction: Hoje, Modo Academia, and Dashboard.


### 02/12/2026 · Trilha operacional e limites locais

- **Mudança:** adicionados eventos operacionais metadata-only no SQLite (schema v3), correlação por execução, consulta via CLI `trace`, limites configuráveis para timeout/tokens do modelo local e instrumentação do gateway Telegram.
- **Privacidade:** o trace não armazena mensagens, transcrições, prompts, IDs de remetente/chat ou payloads de saúde; a ingestão continua em `integration_events` e a auditoria de gravações em `audit_log`.
- **Verificação:** `python -m unittest discover -s tests -v` — 73 testes PASS; `python scripts/audit_release.py .` — RELEASE AUDIT: PASS.
- **Revisão independente:** pendente; a implementação e a revisão foram feitas na mesma sessão.
- **Próxima ação:** executar smoke test do gateway com um bot de teste e conferir o trace no banco local.

### 02/12/2026 · Verificação beta.7 — contratos e treino individualizado

- **Versão atual:** `5.1.0-beta.7` (esta nota substitui as contagens beta.6 anteriores).
- **Mudança:** contrato `fitness.workout-entry.v1` validado antes da gravação; versão do contrato registrada nos eventos; recomendação de treino individualizada e revisável na CLI e no Modo Academia.
- **Regras de segurança:** iniciante sem histórico recebe baseline sem carga inventada; retorno após pausa não reutiliza carga antiga automaticamente; dor/sintomas bloqueiam sugestão; progressão depende de duas sessões com faixa superior de repetições e RIR registrado, com revisão humana.
- **Verificação:** `python -m pytest -q` — 80 testes PASS e 21 subtests PASS. Smoke tests com banco SQLite temporário: iniciante → `NEEDS_BASELINE`; retorno após 45 dias → `CONSERVATIVE_RETURN`; dor/sintomas → `BLOCKED`. `python scripts/audit_release.py .` — `RELEASE AUDIT: PASS` após remoção dos caches de teste.
- **Dados:** nenhum banco pessoal ou registro real foi usado; testes isolados em armazenamento temporário.
- **Revisão independente:** pendente.
- **Próxima ação:** instalar e testar no Windows do usuário, preservando backup antes de apontar para o banco pessoal; validar gateway Telegram com bot de teste antes de ativar credenciais reais.
