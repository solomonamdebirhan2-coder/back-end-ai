# Solomon Chat — Initial Threat Model

This is an initial engineering checklist, not a completed security audit.

| Threat | Risk | Current mitigation | Remaining work |
|---|---|---|---|
| Password disclosure | Account takeover | Argon2 password hashing; database-backed failed-login throttling by email and source IP | Add password reset flow and broader account recovery protections |
| Token theft | Unauthorized API access | Short-lived JWT access tokens | Add refresh-token rotation and revocation |
| Cross-user data access | Private chat exposure | Conversation queries are scoped to the authenticated owner | Add broader authorization tests for every endpoint |
| Secret leakage | Provider account compromise | .env is ignored by Git; example file contains placeholders | Rotate any key that was ever committed or shared |
| Provider cost abuse | Unexpected API bills | Per-user request/input quotas, provider-reported token usage, configurable model-rate estimates, optional daily estimated-cost threshold | Add hard pre-request cost reservation, special token-category pricing, and spend alerts |
| Prompt injection | Untrusted content changes model behavior | No external tools are currently exposed to model output | Define tool permissions before adding tools or retrieval |
| Database loss | Data loss | SQLAlchemy persistence and Alembic migrations | Add tested backups and restore procedures |
| Denial of service | Service unavailable or expensive | Payload limits, database-backed user quotas, provider deadlines, and optional estimated-cost threshold | Add IP-level throttling, distributed limits, and deployment-level protections |
| Error information leakage | Internal details exposed | Generic client-safe provider errors; logs record provider and error type without raw exception details | Add centralized monitoring, retention controls, and alerting |

## Before production

- Use PostgreSQL with a least-privilege database account.
- Run Alembic migrations as a deployment step.
- Use a strong unique JWT secret from a secret manager.
- Enforce HTTPS and trusted-host/origin settings at the deployment layer. Configure trusted proxy addresses explicitly; never trust arbitrary forwarded-IP headers.
- Add distributed IP/user rate limiting (for example, with Redis).
- Track provider-reported tokens and configure current model-specific estimated prices; estimates are not invoices and cached/reasoning token categories need separate pricing review.
- Keep provider timeouts enabled and configure the optional daily estimated-cost threshold; add hard pre-request budget reservation before production.
- Back up the database and test restoration.
- Add structured logs, monitoring, and alerting.
- Review data retention and privacy requirements.
- Run a security review before accepting real users.
