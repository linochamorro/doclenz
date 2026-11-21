from typing import Literal, TypedDict

from fastapi import FastAPI

from app.core.config import settings


class HealthPayload(TypedDict):
    status: Literal["ok"]
    db_backend: Literal["sqlite", "postgres"]
    llm_enabled: bool


app = FastAPI(title="DocLenz API")


@app.get("/api/v1/health", response_model=HealthPayload)
def health() -> HealthPayload:
    return {
        "status": "ok",
        "db_backend": settings.db_backend,
        "llm_enabled": settings.llm_enabled,
    }
