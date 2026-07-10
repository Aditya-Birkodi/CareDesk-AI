"""FastAPI backend — REST API + LiveKit token issuance."""

from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent import create_agent
from src.api.router import api_router
from src.config import settings

logger = logging.getLogger(__name__)

agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent
    logger.info("Loading agent...")
    loop = asyncio.get_event_loop()
    agent = await loop.run_in_executor(None, create_agent)
    from src.store.admin_users import bootstrap_default_admin

    await loop.run_in_executor(None, bootstrap_default_admin)
    from src.store.catalog import bootstrap_catalog

    bootstrap_result = await loop.run_in_executor(None, bootstrap_catalog)
    if bootstrap_result.get("skipped"):
        logger.info("Catalog DB already populated")
    else:
        logger.info(
            "Seeded catalog DB — %d doctors, %d departments",
            bootstrap_result.get("doctors", 0),
            bootstrap_result.get("departments", 0),
        )
    logger.info("Backend ready — http://%s:%s", settings.web_host, settings.web_port)
    yield


app = FastAPI(
    title="SDM Hospital Receptionist API",
    description="Voice and text receptionist backend for SDM Multispeciality Hospital",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


def run() -> None:
    import uvicorn

    from src.log import setup_logging

    setup_logging()
    uvicorn.run(
        "src.web.server:app",
        host=settings.web_host,
        port=settings.web_port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    run()
