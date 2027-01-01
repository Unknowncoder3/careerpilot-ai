# Local Setup (macOS)

## Prerequisites
- Git
- Docker Desktop
- Node.js 20+
- Python 3.11+ (3.12 recommended)

## Docker Compose
From repository root:

```bash
cp .env.example .env
docker compose -f infrastructure/docker-compose.yml up --build
```

Visit http://localhost:5173 and http://localhost:8000/docs.

Stop services:

```bash
docker compose -f infrastructure/docker-compose.yml down
```

Remove local database and upload volumes (destructive):

```bash
docker compose -f infrastructure/docker-compose.yml down -v
```

## Local backend
Start PostgreSQL and Redis with Compose, then:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL='postgresql+psycopg://careerpilot:careerpilot_dev_only@localhost:55434/careerpilot'
export REDIS_URL='redis://localhost:6380/0'
uvicorn app.main:app --reload
```

## Local frontend

```bash
cd frontend
npm install
npm run dev
```

## Tests

```bash
cd backend
pytest
```

Endpoints:
- API health: http://localhost:8000/api/v1/health
- Swagger: http://localhost:8000/docs
- Dashboard: http://localhost:5173
- Candidate profile: http://localhost:8000/api/v1/candidate/profile
