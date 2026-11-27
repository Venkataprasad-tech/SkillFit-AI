from fastapi import APIRouter

from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.interviews import router as interviews_router
from app.api.v1.routes.candidates import router as candidates_router
from app.api.v1.routes.resumes import router as resumes_router
from app.api.v1.routes.admin import router as admin_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(interviews_router)
api_router.include_router(candidates_router)
api_router.include_router(resumes_router)
api_router.include_router(admin_router)