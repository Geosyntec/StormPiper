import json
import secrets
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from stormpiper import __version__  # type: ignore

stormpiper_path = Path(__file__).parent.parent.resolve()


class Settings(BaseSettings):
    VERSION: str = __version__  # type: ignore
    ENVIRONMENT: str = "development"

    SECRET_KEY: str = secrets.token_urlsafe(32)
    # 60 minutes * 24 hours * 8 days = 8 days
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8

    # ALLOW_CORS_ORIGINS is a JSON-formatted list of origins
    # e.g: '["http://localhost", "http://localhost:4200", "http://localhost:3000", \
    # "http://localhost:8080", "http://local.dockertoolbox.tiangolo.com"]'
    ALLOW_CORS_ORIGINS: list[AnyHttpUrl | Literal["*"]] = []
    ALLOW_CORS_ORIGIN_REGEX: str | None = None
    TRUSTED_HOSTS: list[str] | str = "127.0.0.1"

    @field_validator("ALLOW_CORS_ORIGINS", mode="before")  # pragma: no cover
    def assemble_cors_origins(cls, v: str | list[str]) -> str | list[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # EE
    EE_LOGIN_ON_STARTUP: bool = True
    EE_SERVICE_ACCOUNT: str = ""
    EE_PROJECT_DIRECTORY: str = ""
    EE_JSON_BASE64: str = ""
    EE_LOGIN_INTERVAL_SECONDS: int = 3600 * 4  # every four hours
    EE_RUNOFF_PATH: str = (
        "projects/ee-stormwaterheatmap/assets/production/Mean_Annual_Q_4_epochs"
    )

    EE_COC_PATH: str = (
        "projects/ee-tacoma-watershed/assets/production/coc_concentrations"
    )

    # Database
    ADMIN_ACCOUNT_PASSWORD: str = "change me with an env variable"
    SECRET: str = "change me with an env variable"
    DATABASE_URL_ASYNC: str = ""
    DATABASE_URL_SYNC: str = ""
    DATABASE_USERS_TABLE_NAME: str = "user"
    DATABASE_POOL_RECYCLE: int = 1800

    # DataStudio
    DATASTUDIO_ACCOUNT_PASSWORD: str = "change me with an env variable"

    # Users Auth
    COOKIE_SECURE: bool = True
    COOKIE_HTTPONLY: bool = True
    COOKIE_SAMESITE: str = "strict"
    BEARER_TOKEN_URL: str = "/auth/jwt-bearer/login"
    JWT_LIFETIME_SECONDS: int = 24 * 3600

    # Worker
    REDIS_BROKER_URL: str = "redis://redis:6379/0"
    REDIS_RESULT_BACKEND: str = "redis://redis:6379/0"
    ENABLE_BEAT_SCHEDULE: bool = False

    # Email via https://dev.mailjet.com/email/guides/send-api-v31/

    EMAIL_SEND_URL: str = "http://example.com"
    EMAIL_API_KEY: str = ""
    EMAIL_API_SECRET: str = ""
    MAINTAINER_EMAIL_LIST: str | list[str] = ""

    @field_validator("MAINTAINER_EMAIL_LIST", mode="before")  # pragma: no cover
    def assemble_maintainer_emails(cls, v: str | list[str]) -> str | list[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    @field_validator("EMAIL_SEND_URL", mode="before")  # pragma: no cover
    def assure_valid_url(cls, v: str) -> str:
        if not v or v.strip() == "":
            return "http://example.com"
        return v

    # logger
    LOGLEVEL: str = "INFO"

    # AGOL
    TACOMA_EPSG: int = 2927

    def update(self, other: dict) -> None:  # pragma: no cover
        for key, value in other.items():
            setattr(self, key, value)

    model_config = SettingsConfigDict(
        extra="allow",
        env_prefix="STP_",
        # try:
        env_file=".env",
        # except FileNotFoundError:  # pragma: no cover
        # pass
    )


settings = Settings()

external_resources: dict[str, dict] = json.loads(
    (Path(__file__).parent / "external_resources.json").read_text()
)


default_global_cost_settings = [
    {"variable": "discount_rate", "value": "0.042"},
    {"variable": "inflation_rate", "value": "0.022"},
    {"variable": "planning_horizon_yrs", "value": "50"},
    {"variable": "cost_basis_year", "value": "2023"},
]


VIRTUAL_POLLUTANT_MAPPER = {
    "PHE": lambda tss: tss * 1e-6 * 1 * 1,
    "PYR": lambda tss: tss * 1e-6 * 1.9 * 1,
    "DEHP": lambda tss: tss * 1e-6 * 19.3 * 2.3,
}

VIRTUAL_POCS = list(VIRTUAL_POLLUTANT_MAPPER.keys())
STANDARD_POCS = ["TSS", "TN", "TP", "TCu", "TZn"]

POCS = STANDARD_POCS + VIRTUAL_POCS
