import asyncio

import httpx
import redis.asyncio as aioredis
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config.settings import settings

router = APIRouter(tags=["health"])

_TIMEOUT_SECONDS = 2.0


async def _check_http(url: str) -> str:
    async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
        response = await client.get(url)
        response.raise_for_status()
    return "ok"


async def _check_redis() -> str:
    client = aioredis.from_url(settings.REDIS_URL)
    try:
        await asyncio.wait_for(client.ping(), timeout=_TIMEOUT_SECONDS)
    finally:
        await client.aclose()
    return "ok"


async def _safe(check) -> str:
    try:
        return await check
    except Exception as e:  # noqa: BLE001 - any failure means "down", whatever its type
        return f"down: {type(e).__name__}"


@router.get("/health")
async def health():
    """Readiness check: the API is only 'ok' if its dependencies are reachable."""
    names = ["ollama", "qdrant", "redis"]
    results = await asyncio.gather(
        _safe(_check_http(f"{settings.OLLAMA_BASE_URL}/api/tags")),
        _safe(_check_http(f"{settings.QDRANT_URL}/readyz")),
        _safe(_check_redis()),
    )
    checks = dict(zip(names, results))
    healthy = all(v == "ok" for v in checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ok" if healthy else "degraded", "checks": checks},
    )
