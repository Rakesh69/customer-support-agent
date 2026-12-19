from fastapi import APIRouter

from app.api.routes import articles, auth, health, help, inbox, orders

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(help.router)
api_router.include_router(inbox.router)
api_router.include_router(articles.router)
api_router.include_router(orders.router)
