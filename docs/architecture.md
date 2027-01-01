# CareerPilot AI Architecture

## Architectural style
CareerPilot begins as a modular monolith for a single user. FastAPI owns the domain APIs and coordinates narrowly scoped modules. PostgreSQL is the source of truth; Redis is reserved for caching and background-task queues.

## Layers
1. **Sources:** Gmail, permitted job-platform exports/alerts, user-provided profile links, company career pages, and manual inputs.
2. **Ingestion:** Source-specific adapters convert incoming records into internal events.
3. **Normalization:** Parsers validate and normalize emails, job descriptions, recruiter information, and resumes.
4. **Intelligence:** Separate services classify email, extract jobs, match candidates, classify hiring professionals, and draft communication.
5. **Decision and approvals:** Deterministic eligibility rules and explainable scores produce recommendations. External actions require explicit approval.
6. **Persistence:** PostgreSQL stores profiles, jobs, recruiter records, messages, applications, and audit events. pgvector may be enabled for semantic retrieval.
7. **Presentation:** React dashboard and notification adapters display recommendations and pending approvals.

## Trust boundaries
- External email, documents, profile text, and job descriptions are untrusted data.
- LLM output is untrusted until schema validation and business-rule validation pass.
- AI agents do not receive unrestricted database or browser access.
- No automated bulk LinkedIn engagement, scraping that violates platform rules, or unattended job application submission.
- Gmail begins with read-only access. Sending mail is a separate, approval-gated capability.
- API keys and OAuth refresh tokens are never committed to Git.

## Initial deployment
Docker Compose runs PostgreSQL 16, Redis 7, FastAPI on port 8000, and Vite on port 5173.

The API creates development tables at startup for convenience. Production must use Alembic migrations, a strong secret key, TLS, restricted CORS, persistent encrypted storage, backups, and managed secrets.
