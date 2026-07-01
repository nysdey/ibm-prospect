from fastapi import APIRouter
from app.api.routes import agent, accounts

api_router = APIRouter(prefix="/api")
api_router.include_router(agent.router)
api_router.include_router(accounts.router)
