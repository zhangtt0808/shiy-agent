"""FastAPI entrypoint for Shiy."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from app.core.config import settings
from app.core.logger import get_logger, setup_logging
from app.api.router import api_router
from app.db.session import init_db

logger = get_logger("shiy")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifecycle hook."""

    setup_logging()
    try:
        logger.info("小拾正在开辟记忆空间（初始化数据库）...")
        await init_db()
        logger.info("小拾 (Shiy) 引擎已启动，正在捡拾记忆...")
    except Exception as exc:  # pragma: no cover
        logger.exception("数据库初始化失败，应用启动中止：异常类型: %s，异常信息: %s", type(exc).__name__, str(exc))
        raise
    yield


app = FastAPI(title=settings.project_name, version=settings.version, lifespan=lifespan)

# CORS middleware for frontend - must be added before routes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],  # Vite default ports
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Handle OPTIONS requests explicitly for CORS preflight (must be before routes)
@app.options("/{full_path:path}")
async def options_handler(full_path: str, request: Request) -> Response:
    """Handle CORS preflight OPTIONS requests."""
    origin = request.headers.get("origin")
    allowed_origins = ["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"]
    
    headers = {
        "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS, HEAD",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Credentials": "true",
    }
    
    if origin and origin in allowed_origins:
        headers["Access-Control-Allow-Origin"] = origin
    
    return Response(status_code=200, headers=headers)

# Include API router
app.include_router(api_router, prefix="/api")


@app.get("/", response_class=JSONResponse)
async def root() -> JSONResponse:
    """Root health endpoint for Shiy online status."""

    try:
        payload: dict[str, Any] = {
            "project": settings.project_name,
            "version": settings.version,
            "status": "online",
        }
        return JSONResponse(status_code=200, content=payload)
    except Exception as exc:  # pragma: no cover
        logger.exception("Root endpoint failed: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": {"message": "Internal Server Error", "type": "internal_error"}},
        )


