# Solomon Chat

A modular AI chat backend built with **FastAPI**. This learning and portfolio project separates API routes, application logic, AI providers, domain rules, repositories, and infrastructure.

## MVP features

- User registration and login with Argon2 password hashing
- JWT bearer authentication
- User-owned conversations and persistent message history
- SQLite persistence through SQLAlchemy
- Common asynchronous AI provider interface
- Mock, Anthropic Claude, OpenAI GPT, and Google Gemini provider adapters
- Server-sent events (SSE) for streaming responses
- Message limits and basic usage records
- Interactive API documentation at `/docs`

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

## Run locally (Windows PowerShell)

```powershell
cd C:\Users\HP\projects\solomon-chat
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn solomon_chat.main:app --reload --app-dir src
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The default `mock` provider works without an AI API key.

### Select an AI provider

Set exactly one provider as active in your local `.env` using `AI_PROVIDER`:

- `AI_PROVIDER=mock` — local demo; no external API call or key required.
- `AI_PROVIDER=anthropic` — set `ANTHROPIC_API_KEY` and optionally `ANTHROPIC_MODEL`.
- `AI_PROVIDER=openai` — set `OPENAI_API_KEY` and optionally `OPENAI_MODEL`.
- `AI_PROVIDER=gemini` — set `GEMINI_API_KEY` and optionally `GEMINI_MODEL`.

Only the selected provider is initialized. Keep all API keys in the untracked local `.env` file. Never paste keys into chat or commit them to GitHub. Provider API usage may incur charges.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/v1/auth/register` | Create account |
| POST | `/v1/auth/login` | Get access token |
| POST | `/v1/conversations` | Create conversation |
| GET | `/v1/conversations` | List your conversations |
| GET | `/v1/conversations/{id}` | Get conversation |
| DELETE | `/v1/conversations/{id}` | Delete conversation |
| GET | `/v1/conversations/{id}/messages` | Read message history |
| POST | `/v1/conversations/{id}/messages` | Send message and receive full response |
| POST | `/v1/conversations/{id}/messages/stream` | Receive streamed SSE response |

Protected endpoints require `Authorization: Bearer <access_token>`.

## Tests

```powershell
python -m pytest -q
```

## Security

Never commit `.env`, API keys, real user data, or database files. Change `JWT_SECRET_KEY` before deployment. Use HTTPS and PostgreSQL in production. This MVP needs further security review before real-world deployment.

## Roadmap

- [x] FastAPI foundation and domain tests
- [x] Registration, login, and JWT authentication
- [x] Conversation and message persistence
- [x] Common AI provider interface
- [x] Anthropic Claude adapter
- [x] OpenAI GPT adapter
- [x] Google Gemini adapter
- [x] Server-sent event streaming endpoint
- [ ] PostgreSQL and Alembic migrations
- [ ] Stronger rate limits and cost controls
- [ ] Deployment, monitoring, and frontend
- [ ] Voice, image understanding, and Amharic evaluation

Solomon Chat is built to practice professional Python, backend engineering, API design, databases, authentication, and AI integration.
