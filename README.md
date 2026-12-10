# Solomon Chat — AI Backend API

A modular, asynchronous AI chat backend built with **Python, FastAPI, SQLAlchemy, and Pydantic**. Solomon Chat provides authentication, user-owned conversations, persistent message history, AI provider integration, streamed responses, and usage guardrails.

> **Project status:** This repository contains the backend API. Provider adapters for mock, Anthropic, OpenAI, and Google Gemini are included. The active provider is selected through configuration. Google and Microsoft social sign-in are implemented in the codebase but require valid provider credentials and a successful production configuration before they are available to end users.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [AI providers](#ai-providers)
- [API reference](#api-reference)
- [Database migrations](#database-migrations)
- [Docker Compose](#docker-compose)
- [Testing](#testing)
- [Deployment](#deployment)
- [Security](#security)

## Features

- User registration and password login with Argon2 hashing
- JWT bearer-token authentication
- Google and Microsoft OpenID Connect sign-in flow (provider credentials required)
- User-owned conversations and persistent message history
- SQLAlchemy persistence and Alembic schema migrations
- Common asynchronous interface for multiple AI providers
- Mock, Anthropic Claude, OpenAI, and Google Gemini adapters
- Server-Sent Events (SSE) response streaming
- Per-user request and input-usage limits
- Provider timeout handling and usage/token accounting
- Optional model-based estimated-cost tracking
- Health and database-readiness endpoints
- Request IDs and security-related response headers

## Architecture

The codebase is organized into layers to keep transport, business logic, AI integrations, and persistence separate.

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

### Architectural rules

- API routes handle HTTP concerns and delegate work to application services.
- Repositories own database access; routes and domain logic do not issue SQL directly.
- Only AI adapter modules integrate provider SDKs.
- The application depends on a provider interface rather than a specific vendor.
- Secrets and deployment-specific settings come from environment variables.
- Database schema changes are managed through Alembic migrations.

## Technology stack

| Area | Technology |
|---|---|
| Runtime | Python 3.11+ |
| API | FastAPI, Uvicorn |
| Validation/settings | Pydantic, pydantic-settings |
| Persistence | SQLAlchemy, SQLite for local development; PostgreSQL for deployment |
| Migrations | Alembic |
| Authentication | Argon2, JWT, Authlib / OpenID Connect |
| AI integrations | Anthropic, OpenAI, Google Gemini SDKs |
| Testing | pytest |
| Hosting | Render; Docker Compose for local PostgreSQL development |

## Getting started

### Requirements

- Python 3.11 or newer
- Git
- pip
- Optional: Docker Desktop for PostgreSQL via Docker Compose

### Windows PowerShell setup

```powershell
git clone -b feature/practice https://github.com/solomonamdebirhan2-coder/back-end-ai.git
cd back-end-ai

py -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

Copy-Item .env.example .env
```

Review `.env` and set a unique `JWT_SECRET_KEY` before running outside a disposable local environment. Keep `AI_PROVIDER=mock` for local development without a paid AI provider key.

Apply database migrations and start the API:

```powershell
alembic upgrade head
python -m uvicorn solomon_chat.main:app --reload --app-dir src
```

Open http://127.0.0.1:8000/docs for local interactive API documentation. Production configuration disables interactive documentation and the OpenAPI schema.

## Configuration

Use `.env.example` as the configuration reference. Common settings include:

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | Runtime environment, such as development or production |
| `DATABASE_URL` | SQLAlchemy database connection URL |
| `JWT_SECRET_KEY` | Secret used to sign application tokens |
| `AI_PROVIDER` | Active provider: `mock`, `anthropic`, `openai`, or `gemini` |
| `ALLOWED_HOSTS` | JSON array of permitted Host values |
| `CORS_ALLOWED_ORIGINS` | JSON array of explicitly permitted browser origins |
| `MAX_REQUESTS_PER_MINUTE` | Per-user request limit |
| `MAX_DAILY_REQUESTS` | Per-user daily request limit |
| `MAX_DAILY_INPUT_CHARS` | Per-user daily input-character limit |
| `PROVIDER_TIMEOUT_SECONDS` | Maximum provider request duration |

Additional optional cost-estimation settings and provider-specific model/key settings are documented in `.env.example`.

## AI providers

Set `AI_PROVIDER` to select the provider:

- `mock` — local demo provider; no external API key required.
- `anthropic` — requires `ANTHROPIC_API_KEY`; optionally configure `ANTHROPIC_MODEL`.
- `openai` — requires `OPENAI_API_KEY`; optionally configure `OPENAI_MODEL`.
- `gemini` — requires `GEMINI_API_KEY`; optionally configure `GEMINI_MODEL`.

Only the selected provider is initialized. Provider API usage may incur charges. Keep all keys in your private environment configuration; never commit them to Git.

## API reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `GET` | `/ready` | Database readiness check |
| `POST` | `/v1/auth/register` | Register an account |
| `POST` | `/v1/auth/login` | Authenticate with email and password |
| `GET` | `/v1/usage` | Get authenticated usage summary |
| `POST` | `/v1/conversations` | Create a conversation |
| `GET` | `/v1/conversations` | List the current user's conversations |
| `GET` | `/v1/conversations/{id}` | Get a conversation |
| `DELETE` | `/v1/conversations/{id}` | Delete a conversation |
| `GET` | `/v1/conversations/{id}/messages` | Read message history |
| `POST` | `/v1/conversations/{id}/messages` | Send a message and receive a complete response |
| `POST` | `/v1/conversations/{id}/messages/stream` | Stream a response using SSE |

Protected endpoints require `Authorization: Bearer <access_token>`. Social sign-in endpoints are provider-specific and are configured through the OAuth settings described below.

## Social sign-in: Google and Microsoft

The API includes OpenID Connect login flows for Google and Microsoft. The callback creates a short-lived, single-use authorization code; the frontend exchanges it for the regular application session token. Existing password accounts are not automatically linked solely because an email address matches.

Configure these variables on the API host:

```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
MICROSOFT_CLIENT_ID=...
MICROSOFT_CLIENT_SECRET=...
MICROSOFT_TENANT=common
PUBLIC_API_URL=https://solomon-chat-api.onrender.com
FRONTEND_URL=https://solomon-chat-frontend.onrender.com
```

Register the following redirect URIs in the identity-provider application settings:

```text
https://solomon-chat-api.onrender.com/v1/auth/google/callback
https://solomon-chat-api.onrender.com/v1/auth/microsoft/callback
```

Run `alembic upgrade head` after deploying schema changes. Store client secrets only in the backend hosting provider's secret/environment settings. Never add them to the frontend, Git, or chat messages.

## Database migrations

After changing SQLAlchemy models, generate and apply a migration:

```powershell
alembic revision --autogenerate -m "describe the schema change"
alembic upgrade head
```

Inspect migration state and history:

```powershell
alembic current
alembic history
```

Review generated migration files before applying them to production data.

## Docker Compose

Docker Compose starts the API and PostgreSQL for local development. Set unique, private values for `JWT_SECRET_KEY` and `POSTGRES_PASSWORD` in `.env` before starting:

```powershell
docker compose up --build -d
docker compose logs -f api
```

Stop the services with `docker compose down`. The database volume is retained. `docker compose down -v` permanently deletes the database volume and its data.

## Testing

Install dependencies and run the test suite:

```powershell
python -m pytest -q
```

The repository also includes GitHub Actions checks for dependency consistency, Alembic migration validation, and automated tests on configured branches and pull requests.

## Deployment

The repository includes a `render.yaml` Blueprint for Render deployment. Configure production environment variables and secret values in the Render dashboard. The deployment must:

1. Connect the API to a managed PostgreSQL database.
2. Set a strong, unique `JWT_SECRET_KEY`.
3. Configure `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` for the actual service and frontend domains.
4. Select the intended AI provider and configure its key securely.
5. Configure OAuth credentials and callback URLs if social sign-in is enabled.
6. Apply Alembic migrations before serving application traffic.
7. Verify `/health`, `/ready`, authentication, conversation access, and message streaming after deployment.

Production API documentation is disabled by configuration. Free hosting plans may sleep when idle, so the first request after inactivity can take longer.

## Security

- Never commit `.env`, API keys, OAuth secrets, access tokens, production database files, or real user data.
- Use HTTPS and a managed PostgreSQL database in production.
- Use a unique, high-entropy JWT secret and rotate credentials if exposed.
- Restrict allowed hosts, CORS origins, and trusted proxy configuration to known infrastructure.
- Review `docs/architecture/threat-list.md` before production use.
- Treat usage and cost limits as safeguards, not billing guarantees; estimated cost is not an invoice.

This project should receive a dedicated security review before handling sensitive or high-value production data.

## Roadmap

Development priorities include production deployment verification, stronger operational monitoring and cost controls, voice and image capabilities, and systematic English/Amharic evaluation. Roadmap items should be marked complete only after implementation and verification.

## License

No license has been declared yet. All rights are reserved unless a license is added to this repository.

---

Built as a practical project for learning and demonstrating Python, backend engineering, API design, database systems, authentication, and AI integration.


## Portfolio case study

See [the Solomon Chat portfolio case study](docs/PORTFOLIO_CASE_STUDY.md) for the product overview, architecture, verified checks, current limitations, and future direction.
