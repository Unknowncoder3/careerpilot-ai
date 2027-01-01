# Backend

## Requirements

- Python 3.11+
- PostgreSQL 15+
- Optional Redis for future background jobs

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run:

```bash
uvicorn app.main:app --reload
```

Tests:

```bash
pytest
```

## API endpoints

### System
- `GET /api/v1/health`

### Candidate
- `GET /api/v1/candidate/profile`
- `PUT /api/v1/candidate/profile`
- `POST /api/v1/candidate/resume`
- `POST /api/v1/candidate/resume/{resume_id}/analyze`
- `GET /api/v1/candidate/skills`

### Job Intelligence
- `POST /api/v1/jobs`
- `GET /api/v1/jobs?q=&location=&min_score=&recommendation=`
- `GET /api/v1/jobs/{job_id}`

The job module uses a deterministic weighted scoring baseline. Review [Job Intelligence](../docs/job-intelligence.md) for the scoring method and limitations.

The development schema is created automatically at startup. Before production, add versioned Alembic migrations, authentication, per-user data isolation, rate limits, and encrypted secrets.


### Gmail Intelligence

- `GET /api/v1/integrations/gmail/status`
- `GET /api/v1/integrations/gmail/connect`
- `GET /api/v1/integrations/gmail/callback`
- `POST /api/v1/integrations/gmail/sync`
- `GET /api/v1/integrations/gmail/emails`
- `DELETE /api/v1/integrations/gmail/disconnect`

Configure Google OAuth credentials in the root `.env` file. Follow [Gmail Intelligence setup](../docs/gmail-intelligence.md). The integration uses Gmail read-only scope only. Do not commit OAuth credentials.
