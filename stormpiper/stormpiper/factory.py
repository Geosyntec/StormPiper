import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import aiohttp
from brotli_asgi import BrotliMiddleware
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from nereid.factory import create_app as create_nereid_app
from redis.asyncio import StrictRedis

import stormpiper.bg_worker as bg
from stormpiper.api.router import api_router, rpc_router
from stormpiper.api.docs import get_better_swagger_ui_html
from stormpiper.apps import ratelimiter_ip
from stormpiper.apps import supersafe as ss
from stormpiper.apps.ratelimiter import RateLimitMiddleware, Rule
from stormpiper.apps.ratelimiter.backends import BaseBackend
from stormpiper.apps.ratelimiter.backends.redis import RedisBackend
from stormpiper.apps.supersafe.users import user_role_ge_admin, user_role_ge_reader
from stormpiper.core.config import settings
from stormpiper.core.context import get_context, context
from stormpiper.earth_engine import ee_continuous_login


ss_router = ss.create_router()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _settings = getattr(app, "_settings", settings)
    if _settings.EE_LOGIN_ON_STARTUP:
        asyncio.create_task(ee_continuous_login(_settings.EE_LOGIN_INTERVAL_SECONDS))

    state = {}
    ctx = get_context()
    ctx["_is_valid"] = context.validate_request_context(ctx)
    state["context"] = ctx
    async with (
        aiohttp.ClientSession() as tileserver_session,
        aiohttp.ClientSession() as user_email_session,
    ):
        # initialize a dedicated async session to facilitate fetching
        # tiles from external tileservers.
        state["sessions"] = {
            "tileserver_session": tileserver_session,
            "user_email_session": user_email_session,
        }

        yield state


def create_app(
    *,
    settings_override: dict[str, Any] | None = None,
    app_kwargs: dict[str, Any] | None = None,
    ratelimit_backend: BaseBackend | None = None,
) -> FastAPI:
    _settings = settings.model_copy(deep=True)
    if settings_override is not None:  # pragma: no branch
        _settings.update(settings_override)

    kwargs = {}
    if app_kwargs is not None:  # pragma: no cover
        kwargs = app_kwargs

    app = FastAPI(
        title="StormPiper",
        version=_settings.VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
        **kwargs,
    )
    setattr(app, "_settings", _settings)

    app.add_middleware(BrotliMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["127.0.0.1", "localhost"]
        + [str(o) for o in _settings.ALLOW_CORS_ORIGINS],
        allow_origin_regex=_settings.ALLOW_CORS_ORIGIN_REGEX,
        allow_credentials=False,
        allow_methods=["GET", "OPTIONS", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )
    if "deploy" in _settings.ENVIRONMENT.lower():
        # app.add_middleware(
        #     ProxyHeadersMiddleware, trusted_hosts=_settings.TRUSTED_HOSTS
        # )
        # app.add_middleware(HTTPSRedirectMiddleware)
        pass

    app.add_middleware(
        RateLimitMiddleware,
        authenticate=ratelimiter_ip.client_ip,
        backend=ratelimit_backend
        or RedisBackend(StrictRedis.from_url(_settings.REDIS_BROKER_URL)),
        config={
            r".+?/token/": [  # catch all malicious traffic, block malicious ips for 30 days
                Rule(second=1, block_time=3600 * 24 * 30, group="malicious"),
                Rule(minute=120, second=5, block_time=60),
            ],
            r"/auth/": [  # catch all malicious traffic, block malicious ips for 30 days
                Rule(second=1, block_time=3600 * 24 * 30, group="malicious"),
                Rule(minute=30, second=5, block_time=3600),
            ],
            r".+?/": [
                # catch all malicious traffic, block malicious ips for 30 days
                Rule(second=1, block_time=3600 * 24 * 30, group="malicious")
            ],
        },
    )

    app.include_router(api_router)
    app.include_router(rpc_router)
    app.include_router(ss_router)

    @app.get("/ping", name="ping")
    async def ping(
        request: Request,
        worker: bool = False,
    ) -> dict:
        # The probes call plain /ping, which checks this web process only.
        # The uptime check adds ?worker=true to reach the worker through Redis.
        if worker:
            replies = await run_in_threadpool(
                bg.celery_app.control.ping, timeout=5, limit=1
            )
            if not replies:
                raise HTTPException(
                    status_code=503, detail="background worker did not answer."
                )

        msg = {
            "message": "welcome home.",
            "version": _settings.VERSION,
            "environment": _settings.ENVIRONMENT,
        }

        return msg

    pkg_path = Path(__file__).parent

    app.mount(
        "/app/assets",
        StaticFiles(directory=pkg_path / "spa/build/assets"),
        name="app",
    )

    nereid_app = create_nereid_app(
        settings_override={
            "ASYNC_MODE": "add",
            "DATA_DIRECTORY": pkg_path / "data" / "project_data",
        },
        app_kwargs={"dependencies": [Depends(user_role_ge_admin)]},
    )

    app.mount("/api/nereid", nereid_app, name="nereid")

    templates = Jinja2Templates(directory=pkg_path / "spa/build")

    @app.get(
        "/api/docs", include_in_schema=False, dependencies=[Depends(user_role_ge_admin)]
    )
    async def custom_swagger_ui_html():
        resp = get_better_swagger_ui_html(
            openapi_url="/openapi.json",
            title=app.title + " - Swagger UI",
        )
        return resp

    @app.get("/app", name="home")
    @app.get("/app/{fullpath:path}")
    async def serve_spa(request: Request, fullpath: str | None = None) -> Response:
        return templates.TemplateResponse(request, "index.html")

    @app.get("/")
    async def home(request: Request) -> Response:
        return RedirectResponse("/app")

    @app.get("/openapi.json", dependencies=[Depends(user_role_ge_reader)])
    async def openapi_override():
        return app.openapi()

    return app
