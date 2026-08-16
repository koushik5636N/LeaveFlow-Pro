"""
LeaveFlow Pro - Enterprise Leave Approval & Policy Enforcement Application
Main Application Entry Point (FastAPI)
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.backend.config import settings
from app.backend.database import init_db, seed_db
from app.backend.routes import audit_routes, auth_routes, leave_routes, policy_routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager: initializes database tables and seeds demo hierarchy."""
    init_db()
    seed_db()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI-Powered Enterprise Leave Approval, Policy Enforcement & Multi-Tier Workflow Engine",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# Include Routers
app.include_router(auth_routes.router, prefix=settings.API_PREFIX)
app.include_router(leave_routes.router, prefix=settings.API_PREFIX)
app.include_router(policy_routes.router, prefix=settings.API_PREFIX)
app.include_router(audit_routes.router, prefix=settings.API_PREFIX)


# Health Check
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "sandwich_rule_enabled": settings.SANDWICH_RULE_ENABLED
    }


# Frontend Static Files Serving
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    async def serve_index():
        index_file = os.path.join(frontend_dir, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "LeaveFlow Pro API is running. Frontend index.html not yet built."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.backend.main:app", host="127.0.0.1", port=8000, reload=True)
