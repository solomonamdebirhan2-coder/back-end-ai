# Solomon Chat - Portfolio Case Study

## Project summary

Solomon Chat is a full-stack, web-first AI chat application. It demonstrates how to build and deploy an API-backed product with authentication, persistent conversations, streamed responses, and interchangeable AI providers.

**Live application:** https://solomon-chat-frontend.onrender.com  
**Backend API:** https://solomon-chat-api.onrender.com  
**Frontend repository:** https://github.com/solomonamdebirhan2-coder/solomon-chat-frontend  
**Backend repository:** https://github.com/solomonamdebirhan2-coder/back-end-ai

## Product capabilities

- Email/password account registration and login.
- JWT-based authenticated API access.
- User-owned conversations and persistent message history.
- Streaming assistant responses using Server-Sent Events.
- Conversation creation, listing, history retrieval, and deletion.
- Request limits, input limits, provider timeouts, and usage accounting.
- Health and database-readiness endpoints.
- Provider adapters for mock, Google Gemini, Anthropic, and OpenAI.
- Responsive Next.js interface with a same-origin API proxy.

Google and Microsoft sign-in flows are implemented, but they require production OAuth credentials and provider-console configuration before they can be offered as active sign-in methods.

## Architecture

The backend uses a layered design:

Web client -> Next.js application and API proxy -> FastAPI routes -> Application services.

Application services use the AI provider interface, which has Mock, Gemini, Anthropic, and OpenAI adapters. Application services use repositories for database access. Repositories use SQLAlchemy models and PostgreSQL in production (SQLite for local development).

Architecture rules:
- Routes handle HTTP concerns and delegate business work.
- Application services depend on the provider interface, not a vendor SDK.
- Only provider adapters import AI vendor SDKs.
- Repositories own database access.
- Alembic manages schema migrations.
- Secrets are supplied through environment variables and are not stored in source control.

## Technology

| Area | Tools |
|---|---|
| Frontend | Next.js 16, React, TypeScript |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Authentication | Argon2, JWT, OpenID Connect |
| AI integration | Provider interface and vendor adapters |
| Quality | pytest, ESLint, TypeScript |
| Deployment | Render, GitHub |

## Verification

The current local verification recorded for this portfolio release:
- Backend: 106 tests passed.
- Frontend: ESLint passed.
- Frontend: TypeScript check passed.
- Frontend: optimized production build passed.

These checks verify the local source at the time of this release. The hosted service must still be checked after each deployment.

## Current demo limitations

The live backend is configured to use the Gemini Developer API. The free tier has a daily request limit, and the current project has reached that limit. As a result, AI replies can temporarily fail with a provider rate-limit response even while the web application and backend are online.

The app also supports a mock provider for no-cost development and demonstrations. A mock response is not a real language-model answer. Do not describe it as a live AI model.

The current deployment is a prototype, not a production service for confidential or high-risk organizational data. Review authentication/session storage, privacy, monitoring, backups, and operational controls before onboarding real organizations.

## Future direction

The provider interface is already in place. When funding is available, configure paid Anthropic and OpenAI credentials on the backend host and select the provider through server-side environment settings. No provider secret should ever be placed in the frontend or committed to Git.

A later product phase may reshape Solomon Chat into an organization assistant. That phase should begin with product requirements and architecture decisions for organizations, membership, roles, permissions, knowledge sources, auditability, and data isolation. Those capabilities are not claimed as complete in this version.

## Running locally

See the README files in the frontend and backend repositories for setup instructions. Use the mock provider for local development when no paid provider key is available.

## Security note

Never commit .env files, API keys, OAuth secrets, access tokens, production database dumps, or real user data. The repositories include environment examples; configure actual secrets only in a private local environment or the hosting provider's secret settings.