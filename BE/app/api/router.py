#app/api/router.py
from app.domains.health.router import router as health_router
from app.domains.auth.router import router as auth_router
from app.domains.users.router import router as users_router

from fastapi import APIRouter

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
