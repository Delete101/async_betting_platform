from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.bets import router as bets_router
from app.api.events import router as events_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(events_router)
api_router.include_router(bets_router)
