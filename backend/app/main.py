from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.api.v1.api import api_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)


# ==========================================================
# SESSION MIDDLEWARE
# Required for Authlib Google OAuth
# ==========================================================

app.add_middleware(
    SessionMiddleware,
    secret_key=(
        settings.session_secret_key
        or settings.jwt_secret_key
    ),
    same_site="lax",
)


# ==========================================================
# API ROUTES
# ==========================================================

app.include_router(
    api_router,
    prefix="/api/v1",
)


# Keep CORS outside FastAPI's exception middleware. This guarantees browser
# clients receive CORS headers even when an unexpected server error occurs.
app = CORSMiddleware(
    app=app,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
