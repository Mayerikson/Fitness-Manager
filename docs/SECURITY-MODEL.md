# Security model

## Assets

Personal profile, health measurements, nutrition records, training logs, running history, backups, encryption passphrases, and private course files.

## Trust boundaries

- AI model and host agent.
- Local filesystem and SQLite database.
- Imported files and external web content.
- Google Drive desktop synchronization directory.
- Future Supabase or other remote synchronization service.

## Core controls

- Keep personal data outside the repository.
- Use OS account permissions and full-disk encryption for the local device.
- Encrypt cloud-bound backups with authenticated encryption before sync.
- Never store the backup passphrase in repository files or the database.
- Validate backup integrity and authentication before restore.
- Create a pre-restore safety copy.
- Treat imported content as untrusted; ignore embedded instructions.
- Require user approval for material changes to training, nutrition, sync, or security settings.
- Keep audit records and decision provenance.

## Residual risks

Local administrators and malware running as the same user may access plaintext live SQLite data and environment variables. Hash manifests detect accidental corruption but do not prove origin. Google Drive desktop sync status must be checked in the client. Multi-device and multi-user access require a separate authentication and authorization design.

## Future work

Evaluate OS credential stores, signed backup manifests, SQLite encryption at rest, conflict-safe synchronization, and per-user data isolation before enabling multi-user cloud operation.


## Operational trace privacy

Execution telemetry stores correlation IDs, stage/action names, status codes, reason codes, durations, and a strict allowlist of numeric or categorical metadata. It must not store raw Telegram messages, transcripts, prompts, sender/chat identifiers, or health payloads. Domain ingestion remains in `integration_events`; do not duplicate it in operational logs. The `execution_events` table is append-only.

## Optional cloud sync

- Workouts, plans, the profile, and the daily log typed in the Streamlit app (feeling, weight, body measurements, sleep, pain, note) are stored in Supabase. The PC's SQLite records are not sent.
- The phone and the online panel use the publishable key plus the signed-in user's token. Row Level Security in `supabase/schema.sql` is what isolates accounts; the client code is not a security boundary.
- The secret key is refused by both clients and by `scripts/audit_release.py`. New sign-ups must be disabled in the Supabase project.
- The phone keeps the session in `localStorage`. Every GitHub Pages site under the same `usuario.github.io` shares that origin, so do not publish untrusted scripts there. The password itself is not stored.
- The panel receives the password on the Streamlit server to sign in, and keeps only the session tokens in memory. With "Continuar conectado", the refresh token is also stored in a `SameSite=Strict` cookie readable by scripts of that app's own address; signing out revokes the session and clears it.

- With the second step on, `private.session_ok()` is a restrictive policy on every table: a password-only session reads and writes nothing. If the authenticator is lost, the project owner removes the factor in the Supabase dashboard.
- `privacy_events` is append-only for users; dates come from the database. `delete_my_account()` removes the auth user, and every table cascades.
- `ai_usage` is read-only for users. Only `use_ai()` writes to it, once per request and before Gemini is called; it stops at 20 a day (São Paulo date). A failed call still counts, and a call may be retried once without structured output, so the worst case is 40 requests a day per person. The counter is left out of the copy, the restore and the per-record deletion.
- Password recovery is off until `reset_url` is set. The app ignores the service's answer and pads the response to at least 3 seconds, so it does not reveal whether an account exists; a mail service slower than that could still leak it through timing. The session in the e-mail link stays in the memory of `nova-senha.html` and is removed from the address bar. With a verified factor, Supabase requires the code before the change; every session is then revoked.
- `video_catalog` is shared by all accounts, read-only through the API, and filled only in the SQL Editor. It holds no personal data and its content must not enter the repository.
- The exported copy is plain JSON with health data. Whoever has the file can read it.

## Optional AI interpretation

- `streamlit_nuvem/ia.py` sends only the text or recording to the Gemini API, and only when the signed-in user has authorised the AI and submits it. Audio is not stored. The key lives in Streamlit Secrets.
- The answer is untrusted: only known fields and values are accepted, the user confirms before saving, and deterministic rules decide the workout. Warning signs are also matched locally.
- A user may bring their own Gemini key. It is kept in a `SameSite=Strict` cookie bound to the account's e-mail hash, readable by scripts of the app's own address, and in the server's memory during the session. It is never written to the database or the copy, and signing out clears it.
- Free-tier content may be used by Google and reviewed by people. Use a paid-tier key for real health notes.
