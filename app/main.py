from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import analytics, auth, menu, orders, staff, tables, ui


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Создаёт таблицы при старте (удобно для SQLite; в Docker перед этим выполняется Alembic)."""
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_title, lifespan=lifespan, debug=settings.debug)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(ui.router)
    app.include_router(auth.router)
    app.include_router(staff.router)
    app.include_router(tables.router)
    app.include_router(menu.router)
    app.include_router(orders.router)
    app.include_router(analytics.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
