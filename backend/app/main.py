from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
