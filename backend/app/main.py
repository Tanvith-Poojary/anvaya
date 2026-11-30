from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import APP_NAME, APP_TAGLINE, APP_VERSION, CORS_ORIGINS
from .database import init_db
from .routers import beneficiaries, dashboard, followups, health, reports, visits, voice
from .seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_database()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=APP_NAME,
        description=APP_TAGLINE,
        version=APP_VERSION,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(dashboard.router)
    app.include_router(beneficiaries.router)
    app.include_router(visits.router)
    app.include_router(followups.router)
    app.include_router(reports.router)
    app.include_router(voice.router)
    return app


app = create_app()
