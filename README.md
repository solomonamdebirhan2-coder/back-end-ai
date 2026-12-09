# Solomon Chat

A modular AI chat backend built with **FastAPI**. This learning and portfolio project separates API routes, application logic, AI providers, domain rules, repositories, and infrastructure.

## MVP features

- User registration and login with Argon2 password hashing
- JWT bearer authentication
- User-owned conversations and persistent message history
- SQLite persistence through SQLAlchemy
- Alembic database migrations
- Common asynchronous AI provider interface
- Mock, Anthropic Claude, OpenAI GPT, and Google Gemini provider adapters
- Server-sent events (SSE) for streaming responses
- Message limits, per-user request quotas, success/failure usage records, and a usage summary endpoint
- Interactive API documentation at /docs

## Architecture

```text
src/solomon_chat/
├── api/             # HTTP routes and authentication dependencies
├── application/     # Use cases and application services
├── ai/              # Provider interface and provider adapters
├── domain/          # Framework-independent business rules
├── data/            # SQLAlchemy models and repositories
├── infrastructure/  # Security and technical integrations
├── config/          # Environment-based settings
└── schemas/         # Request and response validation
```

Routes do not contain SQL queries. Repositories own database access. AI SDKs stay inside provider adapters. Secrets come from environment variables.

## Run locally (Windows CMD)

```bat
cd /d C:\Users\HP\projects\solomon-chat
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python -m uvicorn solomon_chat.main:app --reload --app-dir src
```

Open http://127.0.0.1:8000/docs. The default mock provider works without an AI API key.

For a new local database, run migrations once before starting the API. The development startup also creates missing tables as a convenience; production deployments must run alembic upgrade head as a release step.

## Run with Docker Compose (PostgreSQL)

Docker Compose starts the FastAPI service and PostgreSQL. Set a unique JWT_SECRET_KEY and POSTGRES_PASSWORD in your private .env file before running it. Use unique, non-empty values; do not use example or shared secrets.

```bat
docker compose up --build -d
docker compose logs -f api
```

The API is bound to 127.0.0.1:8001 by default so it is not exposed directly to the public internet. Put it behind an HTTPS reverse proxy for remote access. Set API_BIND_ADDRESS=0.0.0.0 only when you intentionally need direct network exposure and have configured a firewall and TLS termination. The production container disables interactive API documentation. The container runs Alembic migrations before starting the API. The mock provider works without paid AI credentials.

Stop the services with `docker compose down`. The PostgreSQL volume is retained. To permanently delete the database volume, use `docker compose down -v` (this deletes its data).

## Select an AI provider

Set exactly one provider as active in your local .env using AI_PROVIDER:

- AI_PROVIDER=mock — local demo; no external API call or key required.
- AI_PROVIDER=anthropic — set ANTHROPIC_API_KEY and optionally ANTHROPIC_MODEL.
- AI_PROVIDER=openai — set OPENAI_API_KEY and optionally OPENAI_MODEL.
- AI_PROVIDER=gemini — set GEMINI_API_KEY and optionally GEMINI_MODEL.

Only the selected provider is initialized. Keep all API keys in the untracked local .env file. Never paste keys into chat or commit them to GitHub. Provider API usage may incur charges.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Liveness check |
| GET | /ready | Database readiness check |
| GET | /v1/usage | Your request and input-usage summary |
| POST | /v1/auth/register | Create account |
| POST | /v1/auth/login | Get access token |
| POST | /v1/conversations | Create conversation |
| GET | /v1/conversations | List your conversations |
| GET | /v1/conversations/{id} | Get conversation |
| DELETE | /v1/conversations/{id} | Delete conversation |
| GET | /v1/conversations/{id}/messages | Read message history |
| POST | /v1/conversations/{id}/messages | Send message and receive full response |
| POST | /v1/conversations/{id}/messages/stream | Receive streamed SSE response |

Protected endpoints require Authorization: Bearer <access_token>.

## Database migrations

Create a migration after changing SQLAlchemy models:

```bat
alembic revision --autogenerate -m "describe the schema change"
alembic upgrade head
```

Check the current migration:

```bat
alembic current
alembic history
```

## Usage guardrails

The initial per-user defaults are 10 requests per minute, 200 requests per rolling 24 hours, and 200,000 input characters per rolling 24 hours. These limits are configurable through MAX_REQUESTS_PER_MINUTE, MAX_DAILY_REQUESTS, and MAX_DAILY_INPUT_CHARS. Login attempts are also throttled per email and source IP (defaults: 5 and 20 failed attempts per 15 minutes); configure MAX_LOGIN_ATTEMPTS_PER_EMAIL, MAX_LOGIN_ATTEMPTS_PER_IP, and LOGIN_RATE_WINDOW_MINUTES. Email and IP identifiers are stored as keyed fingerprints rather than plaintext. The API also rejects unlisted Host headers. Set ALLOWED_HOSTS as a JSON array for your deployment and CORS_ALLOWED_ORIGINS as a JSON array for the exact frontend origins. When deploying behind a reverse proxy, configure Uvicorn to trust only that proxy so the source-IP limit uses the real client address. Character counts are only a rough usage guardrail. Anthropic, OpenAI, and Gemini responses (including streaming) store provider-reported input/output token counts. Mock responses have no provider token counts, and unavailable values are reported separately. Optional cost estimates use INPUT_COST_PER_MILLION_USD and OUTPUT_COST_PER_MILLION_USD for the active model. Set both from the provider's current pricing page; leave both unset to disable cost estimates. You can optionally set MAX_DAILY_ESTIMATED_COST_USD to block new requests after the recorded daily estimate reaches that threshold. Because a request's final cost is known only after it completes, a single request can take the total above the threshold. These are estimates, not invoices, and the current schema does not separately price cached or other special token categories. Each AI response also has a 45-second total deadline by default (configurable with PROVIDER_TIMEOUT_SECONDS from 1 to 300). Timed-out requests return HTTP 504; streaming requests receive a timeout event. SDK retries are disabled for Anthropic and OpenAI, and Gemini is configured for a single attempt, so SDK retry behavior cannot quietly extend the application deadline. If a streaming client disconnects, the request is marked as cancelled and the cancellation is propagated. Provider failures return generic client-safe messages; logs record provider and error type without printing raw exception details.

## Tests

```bat
python -m pytest -q
```

## Continuous integration

GitHub Actions runs on pushes and pull requests to main. It installs dependencies, checks dependency consistency, applies and validates Alembic migrations, and runs the full test suite.

## Security

Never commit .env, API keys, real user data, or database files. Change JWT_SECRET_KEY before deployment. Use HTTPS and PostgreSQL in production. Read docs/architecture/threat-list.md. This MVP still needs a security review before real-world deployment.

## Roadmap

- [x] FastAPI foundation and domain tests
- [x] Registration, login, and JWT authentication
- [x] Conversation and message persistence
- [x] Common AI provider interface
- [x] Anthropic Claude adapter
- [x] OpenAI GPT adapter
- [x] Google Gemini adapter
- [x] Server-sent event streaming endpoint
- [x] Initial Alembic migration
- [x] Database-backed per-user request and daily input quotas
- [x] API liveness and database readiness checks
- [x] Authenticated usage summary endpoint
- [x] Provider response deadlines and timeout handling for normal and streaming requests
- [x] Provider-reported token accounting for normal and streaming responses
- [x] Optional model-specific estimated cost tracking using configured token rates
- [x] Optional daily estimated-cost threshold
- [ ] Hard pre-request cost reservation and richer cached/reasoning-token pricing
- [x] PostgreSQL Docker Compose configuration
- [ ] PostgreSQL deployment verification
- [ ] Stronger rate limits and cost controls
- [ ] Deployment, monitoring, and frontend
- [ ] Voice, image understanding, and Amharic evaluation

Solomon Chat is built to practice professional Python, backend engineering, API design, databases, authentication, and AI integration.


### HTTP request tracing and response headers

Every HTTP response includes an `X-Request-ID`. A valid incoming ID (1–64 letters, numbers, dots, underscores, or hyphens) is preserved; invalid or missing IDs are replaced with a generated UUID. Application logs record the request ID, method, URL path (not query parameters), response status, and duration. Failure logs include only the exception type, not its message or request body. Responses also include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`. Configure your frontend CORS origin explicitly; the request ID header is allowed and exposed when CORS is enabled. Interactive API documentation and the OpenAPI schema are disabled when `ENVIRONMENT=production`.

## Social sign-in (Google and Microsoft)

Email and password sign-in remains available. Google and Microsoft OpenID Connect sign-in are also supported. Social accounts are stored as provider identities, and OAuth callback codes are short-lived, hashed in the database, and single-use. Existing email/password accounts are not automatically linked to a social identity; sign in with the existing method first. This avoids unsafe account linking based only on matching email addresses.

Configure these environment variables on the API service:

- `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`
- `MICROSOFT_CLIENT_ID` and `MICROSOFT_CLIENT_SECRET`
- `MICROSOFT_TENANT=common` for personal Microsoft plus work/school accounts
- `PUBLIC_API_URL=https://solomon-chat-api.onrender.com`
- `FRONTEND_URL=https://solomon-chat-frontend.onrender.com`

Register these exact redirect URLs in the provider consoles:

- `https://solomon-chat-api.onrender.com/v1/auth/google/callback`
- `https://solomon-chat-api.onrender.com/v1/auth/microsoft/callback`

Run `alembic upgrade head` after deploying the backend code. Keep OAuth client secrets in Render environment settings only; never add them to Git, frontend environment variables, or chat messages. The frontend uses `NEXT_PUBLIC_AUTH_ORIGIN` only for the public API base URL, not for secrets.
