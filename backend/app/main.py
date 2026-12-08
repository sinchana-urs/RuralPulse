from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db_migrations import run_migrations
from app.routers import (
    alerts,
    audit,
    auth,
    data_sources,
    facilities,
    geography,
    integrations,
    mmus,
    nutrition,
    recommendations,
    reports,
    vulnerability,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_migrations()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-assisted healthcare spatial intelligence & decision-support platform for Karnataka health administrators.",
    version="2.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# Restrictive CORS policy (no wildcard origins combined with credentials)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


# Register Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(geography.router, prefix=settings.API_V1_STR)
app.include_router(facilities.router, prefix=settings.API_V1_STR)
app.include_router(vulnerability.router, prefix=settings.API_V1_STR)
app.include_router(recommendations.router, prefix=settings.API_V1_STR)
app.include_router(mmus.router, prefix=settings.API_V1_STR)
app.include_router(alerts.router, prefix=settings.API_V1_STR)
app.include_router(nutrition.router, prefix=settings.API_V1_STR)
app.include_router(data_sources.router, prefix=settings.API_V1_STR)
app.include_router(integrations.router, prefix=settings.API_V1_STR)
app.include_router(audit.router, prefix=settings.API_V1_STR)
app.include_router(reports.router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["System Health"])
def health_check():
    return {
        "status": "HEALTHY",
        "service": settings.PROJECT_NAME,
        "version": "2.0.0",
        "demo_mode": settings.DEMO_MODE,
        "database": "CONNECTED",
    }


@app.get("/ready", tags=["System Health"])
def readiness_check():
    return {"status": "READY"}


@app.get("/", tags=["System Root"])
def root():
    return {
        "message": "RuralPulse — Healthcare Intelligence & Decision Support Platform API",
        "version": "2.0.0",
        "docs": "/api/v1/docs",
        "health": "/health",
    }
