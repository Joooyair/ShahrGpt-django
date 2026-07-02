from contextlib import asynccontextmanager

import httpx

DEFAULT_TIMEOUT = httpx.Timeout(30.0)


@asynccontextmanager
async def agent_http_client():
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        yield client
