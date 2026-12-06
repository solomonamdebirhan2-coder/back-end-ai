# Solomon Chat — Initial Threat Model

This is an initial engineering checklist, not a completed security audit.

| Threat | Risk | Current mitigation | Remaining work |
|---|---|---|---|
| Password disclosure | Account takeover | Argon2 password hashing; plaintext passwords are not stored | Add login throttling and password reset flow |
| Token theft | Unauthorized API access | Short-lived JWT access tokens | Add refresh-token rotation and revocation |
| Cross-user data access | Private chat exposure | Conversation queries are scoped to the authenticated owner | Add broader authorization tests for every endpoint |
| Secret leakage | Provider account compromise | .env is ignored by Git; example file contains placeholders | Rotate any key that was ever committed or shared |
| Provider cost abuse | Unexpected API bills | Message and conversation size limits | Add per-user rate limits, monthly quotas, and spend alerts |
| Prompt injection | Untrusted content changes model behavior | No external tools are currently exposed to model output | Define tool permissions before adding tools or retrieval |
| Database loss | Data loss | SQLAlchemy persistence | Add tested migrations, backups, and restore procedures |
| Denial of service | Service unavailable or expensive | Basic payload limits | Add request throttling, timeouts, and deployment-level protections |
| Error information leakage | Internal details exposed | API returns exception class rather than raw provider exception text | Add structured logs and a generic client-facing error format |

## Before production

- Use PostgreSQL with a least-privilege database account.
- Run Alembic migrations as a deployment step.
- Use a strong unique JWT secret from a secret manager.
- Enforce HTTPS and trusted-host/origin settings at the deployment layer.
- Configure per-user and per-IP rate limits.
- Set provider timeouts and spending limits.
- Back up the database and test restoration.
- Add structured logs, monitoring, and alerting.
- Review data retention and privacy requirements.
- Run a security review before accepting real users.
