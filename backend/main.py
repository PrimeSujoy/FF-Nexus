"""FF Nexus FastAPI Application Entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.accounts.router import router as accounts_router
from backend.api.auth_router import router as auth_router
from backend.api.overview_router import router as overview_router
from backend.api.ws_router import router as ws_router
from backend.api.ws_router import ws_manager
from backend.core.cache import cache_store
from backend.core.config import get_settings
from backend.core.logging import logger
from backend.database.base import close_db, get_session_factory, init_db
from backend.database.seed import seed_database
from backend.guilds.router import router as guilds_router
from backend.likes.router import router as likes_router
from backend.players.router import router as players_router
from backend.regions.router import router as regions_router
from backend.security.rate_limit import RateLimiterMiddleware
from backend.simulator.router import router as simulator_router
from backend.squads.router import router as squads_router
from backend.workers.manager import worker_manager
from backend.workers.router import router as workers_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
    await cache_store.init()
    worker_manager.set_broadcaster(ws_manager.broadcast_json)
    logger.info("FF Nexus backend initialized")
    try:
        yield
    finally:
        await worker_manager.shutdown()
        await cache_store.close()
        await close_db()
        logger.info("FF Nexus backend shut down gracefully")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="FF Nexus API",
        version="1.0.0",
        description="Free Fire Multi-Region Analytics & Isolated Simulation Platform",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimiterMiddleware)

    @app.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok", "service": settings.app_name, "env": settings.app_env}

    api_prefix = "/api/v1"
    for r in (
        auth_router,
        overview_router,
        regions_router,
        players_router,
        likes_router,
        accounts_router,
        guilds_router,
        squads_router,
        simulator_router,
        workers_router,
    ):
        app.include_router(r, prefix=api_prefix)

    app.include_router(ws_router)
    return app


app = create_app()
