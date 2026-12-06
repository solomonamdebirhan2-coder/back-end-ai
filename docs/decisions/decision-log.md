# Solomon Chat — Decision Log

1. **FastAPI:** typed request validation and automatic OpenAPI documentation.
2. **Six layers:** API, application, AI integration, domain, data, and infrastructure each have a clear responsibility.
3. **Provider interface:** application code depends on an AI provider contract, not a vendor SDK.
4. **Repository boundary:** repositories own database access.
5. **SQLite first:** simple local development; PostgreSQL is planned for deployment.
6. **Password storage:** passwords are hashed with Argon2; plaintext passwords are never stored.
7. **JWT access tokens:** protected endpoints use short-lived bearer tokens.
8. **Environment configuration:** secrets and provider settings come from environment variables.
9. **Mock provider:** local development works without paid AI API access.
10. **Anthropic adapter:** Anthropic is the first external provider; others can use the same interface.
11. **Conversation ownership:** every conversation query is scoped to the authenticated user.
12. **Context window:** only the latest 20 conversation messages are sent to the provider.
13. **MVP limits:** 4,000 characters per message and 200 messages per conversation.
