from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import settings
from app.core.database import Base, engine
from app.modules.candidate import models as candidate_models  # noqa: F401
from app.modules.applications import models as application_models  # noqa: F401
from app.modules.email_intelligence import models as email_models  # noqa: F401
from app.modules.jobs import models as job_models  # noqa: F401


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Development convenience only. Use Alembic migrations before production.
    if settings.app_env == "development":
        Base.metadata.create_all(bind=engine)
        # Idempotent development migration: preserve existing opportunity rows
        # while allowing several distinct job links from the same email.
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE email_opportunities "
                "ADD COLUMN IF NOT EXISTS source_key VARCHAR(64)"
            ))
            connection.execute(text(
                "UPDATE email_opportunities SET source_key = id::text "
                "WHERE source_key IS NULL"
            ))
            connection.execute(text(
                "ALTER TABLE email_opportunities ALTER COLUMN source_key SET NOT NULL"
            ))
            connection.execute(text(
                "ALTER TABLE email_opportunities "
                "DROP CONSTRAINT IF EXISTS uq_email_opportunity_job_email"
            ))
            connection.execute(text(
                "DO $ BEGIN "
                "IF NOT EXISTS (SELECT 1 FROM pg_constraint "
                "WHERE conname = 'uq_email_opportunity_source_key') THEN "
                "ALTER TABLE email_opportunities ADD CONSTRAINT "
                "uq_email_opportunity_source_key UNIQUE (job_email_id, source_key); "
                "END IF; END $"
            ))
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="AI-powered job discovery and career workflow assistant.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
def root():
    return {"name": settings.app_name, "status": "running", "docs": "/docs"}


@app.get(f"{settings.api_v1_prefix}/health", tags=["System"])
def health():
    return {"status": "healthy", "service": "careerpilot-api"}


app.include_router(api_router, prefix=settings.api_v1_prefix)
