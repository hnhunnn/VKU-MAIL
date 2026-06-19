import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config.settings import settings
from src.db.base import init_db
from src.services.classification_service import warmup_model
from src.routes.auth import router as auth_router
from src.routes.calendar import router as calendar_router
from src.routes.chat import router as chat_router
from src.routes.compose import router as compose_router
from src.routes.emails import router as emails_router
from src.routes.health import router as health_router
from src.routes.model import router as model_router
from src.routes.profile import router as profile_router
from src.routes.templates import router as templates_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    # Load PhoBERT in the background so /health and /auth/login respond immediately.
    asyncio.get_running_loop().run_in_executor(None, warmup_model)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router, prefix=settings.api_prefix)
    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(emails_router, prefix=settings.api_prefix)
    app.include_router(compose_router, prefix=settings.api_prefix)
    app.include_router(templates_router, prefix=settings.api_prefix)
    app.include_router(calendar_router, prefix=settings.api_prefix)
    app.include_router(chat_router, prefix=settings.api_prefix)
    app.include_router(profile_router, prefix=settings.api_prefix)
    app.include_router(model_router, prefix=settings.api_prefix)
    return app


app = create_app()
