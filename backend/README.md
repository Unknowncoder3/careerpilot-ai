# Backend

## Requirements

- Python 3.11+
- PostgreSQL 15+
- Optional Redis for background tasks (introduced in a later phase)

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
```

For local development outside Docker, change `DATABASE_URL` in your shell or environment file to point to localhost, for example:

```text
DATABASE_URL=postgresql+psycopg://careerpilot:careerpilot_dev_only@localhost:5432/careerpilot
```

Run:

```bash
uvicorn app.main:app --reload
```

Tests:

```bash
pytest
```

## Initial endpoints

- `GET /api/v1/health`
- `GET /api/v1/candidate/profile`
- `PUT /api/v1/candidate/profile`
- `POST /api/v1/candidate/resume`

The initial development schema is created automatically at startup. Before production, replace this with versioned Alembic migrations.
