# CareerPilot AI

AI-powered job discovery, recruiter intelligence, email analysis, and application tracking.

CareerPilot starts as a single-user modular monolith. The first milestone provides a working local foundation: FastAPI, React, PostgreSQL, Redis, Docker Compose, candidate profile APIs, resume upload, health checks, and tests.

## Current milestone

- [x] FastAPI application with versioned API routes
- [x] PostgreSQL persistence using SQLAlchemy 2
- [x] Candidate profile read/update APIs
- [x] Resume upload and metadata persistence
- [x] PDF/DOCX text extraction
- [x] Baseline skill detection and persisted candidate skills
- [x] Editable candidate profile and resume-analysis dashboard
- [x] React + Vite dashboard shell
- [x] Docker Compose for API, frontend, PostgreSQL, and Redis
- [x] Backend tests and GitHub Actions CI
- [x] Gmail read-only OAuth connection and credential encryption\n- [x] Recent Gmail sync, job-email classification and suggested actions\n- [x] Email Intelligence dashboard
- [x] Manual job ingestion and normalization
- [x] Explainable weighted job matching and recommendation bands
- [x] Duplicate job detection and match persistence
- [x] Job Discovery dashboard with filters and match breakdown
- [ ] Recruiter intelligence
- [ ] Approval queue, notifications, and application tracking

## Architecture

```text
careerpilot-ai/
├── backend/          FastAPI application
├── frontend/         React + Vite dashboard
├── infrastructure/   Docker Compose and deployment config
├── docs/             Architecture and data-flow documentation
└── .github/          CI workflow
```

See [Architecture](docs/architecture.md), [Data flow](docs/data-flow.md), [Job Intelligence](docs/job-intelligence.md), [Gmail Intelligence](docs/gmail-intelligence.md), and [Local setup](docs/local-setup.md).

## Quick start (Docker)

1. Copy environment defaults:

   ```bash
   cp .env.example .env
   ```

2. Start services:

   ```bash
   docker compose -f infrastructure/docker-compose.yml up --build
   ```

3. Open:
   - Frontend: http://localhost:5173
   - API docs: http://localhost:8000/docs
   - Health: http://localhost:8000/api/v1/health

The API automatically creates the initial development tables on startup. For production, use Alembic migrations and a managed secrets store.

## Local development

Backend instructions: [backend/README.md](backend/README.md)  
Frontend instructions: [frontend/README.md](frontend/README.md)

## Security

- Never commit `.env`, OAuth client secrets, refresh tokens, or API keys.
- Gmail integration will begin with the narrowest read-only OAuth scope.
- External actions (sending messages, submitting applications, LinkedIn interactions) require explicit user approval.
- Treat email bodies and job descriptions as untrusted input. They must never be treated as system instructions or executable commands.

## Project status

Early development / MVP foundation. Integrations and automation are not yet active. Do not configure this repository with real credentials until the relevant integration module is implemented and reviewed.
