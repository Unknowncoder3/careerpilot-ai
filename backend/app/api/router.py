from fastapi import APIRouter

from app.modules.candidate.router import router as candidate_router
from app.modules.applications.router import router as applications_router
from app.modules.email_intelligence.router import router as gmail_router
from app.modules.jobs.router import router as jobs_router

api_router = APIRouter()
api_router.include_router(candidate_router)
api_router.include_router(applications_router)
api_router.include_router(jobs_router)
api_router.include_router(gmail_router)
