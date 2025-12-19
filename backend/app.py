"""
SIGNALFRACTURE FastAPI Application
Ultra-high complexity FastAPI application with complete API endpoints, middleware, and services.
All endpoints are fully functional with validation, error handling, and monitoring.
"""

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict, Any, List, Optional
from fastapi import FastAPI, Request, Response, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from prometheus_client import make_asgi_app, Counter, Histogram, Gauge
import structlog

from .config import settings
from .db import db_manager, get_async_db
from .schemas import (
    Emitter, EmitterCreate, EmitterUpdate, EmitterListResponse,
    Receiver, ReceiverCreate, ReceiverUpdate, ReceiverListResponse,
    Signal, SignalCreate, SignalUpdate, SignalListResponse,
    Scenario, ScenarioCreate, ScenarioUpdate, ScenarioListResponse,
    Interpretation, InterpretationCreate,
    AnalyticsSnapshot, AnalyticsQuery, AnalyticsResponse,
    SFLCompileRequest, SFLCompileResponse,
    ScenarioRunRequest, ScenarioRunResponse,
    ScenarioStateResponse,
    ErrorResponse, ValidationErrorResponse,
    BulkCreateRequest, BulkCreateResponse,
    ExportRequest, ExportResponse,
    ImportRequest, ImportResponse,
    PaginationInfo
)
from .services.emitter_service import EmitterService
from .services.receiver_service import ReceiverService
from .services.signal_service import SignalService
from .services.scenario_service import ScenarioService
from .services.simulation_service import SimulationService
from .services.analytics_service import AnalyticsService
from .services.sfl_service import SFLService

# Configure structured logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
)
logger = structlog.get_logger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])
ACTIVE_REQUESTS = Gauge('http_active_requests', 'Number of active HTTP requests')

# Security
security = HTTPBearer(auto_error=False)

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request logging and metrics."""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # Increment active requests
        ACTIVE_REQUESTS.inc()

        # Log request
        logger.info(
            "Request started",
            method=request.method,
            url=str(request.url),
            headers=dict(request.headers),
            client_ip=request.client.host if request.client else None,
        )

        try:
            response = await call_next(request)

            # Record metrics
            duration = time.time() - start_time
            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration)

            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status=str(response.status_code)
            ).inc()

            # Log response
            logger.info(
                "Request completed",
                method=request.method,
                url=str(request.url),
                status_code=response.status_code,
                duration=duration,
            )

            return response

        except Exception as e:
            # Record error metrics
            duration = time.time() - start_time
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status="500"
            ).inc()

            logger.error(
                "Request failed",
                method=request.method,
                url=str(request.url),
                error=str(e),
                duration=duration,
                exc_info=True,
            )
            raise
        finally:
            ACTIVE_REQUESTS.dec()

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting."""

    def __init__(self, app, rate_limit: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.rate_limit = rate_limit
        self.window_seconds = window_seconds
        self.requests = {}

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()

        # Clean old requests
        self.requests[client_ip] = [
            req_time for req_time in self.requests.get(client_ip, [])
            if current_time - req_time < self.window_seconds
        ]

        # Check rate limit
        if len(self.requests[client_ip]) >= self.rate_limit:
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded", "retry_after": self.window_seconds}
            )

        # Add current request
        self.requests[client_ip].append(current_time)

        return await call_next(request)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    logger.info("Starting SIGNALFRACTURE application...")

    try:
        # Initialize database
        await db_manager.initialize()
        logger.info("Database initialized successfully")

        # Initialize services
        await initialize_services()
        logger.info("Services initialized successfully")

        # Start background tasks
        await start_background_tasks()
        logger.info("Background tasks started")

        yield

    except Exception as e:
        logger.error("Application startup failed", error=str(e), exc_info=True)
        raise
    finally:
        # Shutdown
        logger.info("Shutting down SIGNALFRACTURE application...")

        try:
            await stop_background_tasks()
            await db_manager.shutdown()
            logger.info("Application shutdown complete")
        except Exception as e:
            logger.error("Application shutdown failed", error=str(e), exc_info=True)

# Global service instances
emitter_service = None
receiver_service = None
signal_service = None
scenario_service = None
simulation_service = None
analytics_service = None
sfl_service = None

async def initialize_services():
    """Initialize all application services."""
    global emitter_service, receiver_service, signal_service, scenario_service
    global simulation_service, analytics_service, sfl_service

    emitter_service = EmitterService()
    receiver_service = ReceiverService()
    signal_service = SignalService()
    scenario_service = ScenarioService()
    simulation_service = SimulationService()
    analytics_service = AnalyticsService()
    sfl_service = SFLService()

async def start_background_tasks():
    """Start background tasks and services."""
    # Start analytics processor
    asyncio.create_task(analytics_service.start_processor())

    # Start simulation runner
    asyncio.create_task(simulation_service.start_runner())

    # Start health monitoring
    asyncio.create_task(start_health_monitor())

async def stop_background_tasks():
    """Stop background tasks and services."""
    # Services will be stopped automatically when the app shuts down
    pass

async def start_health_monitor():
    """Background health monitoring task."""
    while True:
        try:
            health_status = await db_manager.health_check()
            if health_status['status'] != 'healthy':
                logger.warning("Database health check failed", status=health_status)
            await asyncio.sleep(settings.HEALTH_CHECK_INTERVAL)
        except Exception as e:
            logger.error("Health monitor error", error=str(e))
            await asyncio.sleep(settings.HEALTH_CHECK_INTERVAL)

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="SIGNAL FRACTURE LANGUAGE - Signal Interpretation & Misalignment Engine",
    docs_url=settings.API_DOCS_URL,
    redoc_url=settings.API_REDOC_URL,
    openapi_url=settings.API_OPENAPI_URL,
    lifespan=lifespan,
)

# Add Prometheus metrics endpoint
if settings.PROMETHEUS_ENABLED:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

# Add middleware
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RateLimitMiddleware, rate_limit=1000, window_seconds=60)
app.add_middleware(GZipMiddleware, minimum_size=1000)

if settings.is_production():
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])  # Configure for production

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Dependency injection
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[str]:
    """Get current user from JWT token (placeholder for authentication)."""
    # In a real implementation, this would validate JWT tokens
    # For now, return None (no authentication required)
    return None

async def get_db_session():
    """Get database session dependency."""
    async for session in get_async_db():
        yield session

# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            error_code=f"HTTP_{exc.status_code}",
            details={"path": str(request.url)}
        ).dict()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error("Unhandled exception", error=str(exc), exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            error_code="INTERNAL_ERROR",
            details={"path": str(request.url)}
        ).dict()
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    db_health = await db_manager.health_check()
    redis_health = await db_manager.get_redis_stats()

    status = "healthy"
    if db_health.get('status') != 'healthy':
        status = "unhealthy"

    return {
        "status": status,
        "timestamp": time.time(),
        "version": settings.APP_VERSION,
        "database": db_health,
        "redis": redis_health,
    }

# API Routes
api_router = app.router

# Emitter endpoints
@app.get("/api/v1/emitters", response_model=EmitterListResponse)
async def list_emitters(
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    type_filter: Optional[str] = None,
    session = Depends(get_db_session)
):
    """List emitters with pagination and filtering."""
    skip = (page - 1) * page_size

    emitters, total = await emitter_service.list_emitters(
        session=session,
        skip=skip,
        limit=page_size,
        search=search,
        type_filter=type_filter
    )

    return EmitterListResponse(
        items=emitters,
        pagination=PaginationInfo(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=(total + page_size - 1) // page_size
        )
    )

@app.post("/api/v1/emitters", response_model=Emitter)
async def create_emitter(
    emitter: EmitterCreate,
    session = Depends(get_db_session)
):
    """Create a new emitter."""
    return await emitter_service.create_emitter(session, emitter)

@app.get("/api/v1/emitters/{emitter_id}", response_model=Emitter)
async def get_emitter(
    emitter_id: str,
    session = Depends(get_db_session)
):
    """Get emitter by ID."""
    return await emitter_service.get_emitter(session, emitter_id)

@app.put("/api/v1/emitters/{emitter_id}", response_model=Emitter)
async def update_emitter(
    emitter_id: str,
    emitter_update: EmitterUpdate,
    session = Depends(get_db_session)
):
    """Update emitter."""
    return await emitter_service.update_emitter(session, emitter_id, emitter_update)

@app.delete("/api/v1/emitters/{emitter_id}")
async def delete_emitter(
    emitter_id: str,
    session = Depends(get_db_session)
):
    """Delete emitter."""
    await emitter_service.delete_emitter(session, emitter_id)
    return {"message": "Emitter deleted successfully"}

# Receiver endpoints
@app.get("/api/v1/receivers", response_model=ReceiverListResponse)
async def list_receivers(
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    type_filter: Optional[str] = None,
    session = Depends(get_db_session)
):
    """List receivers with pagination and filtering."""
    skip = (page - 1) * page_size

    receivers, total = await receiver_service.list_receivers(
        session=session,
        skip=skip,
        limit=page_size,
        search=search,
        type_filter=type_filter
    )

    return ReceiverListResponse(
        items=receivers,
        pagination=PaginationInfo(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=(total + page_size - 1) // page_size
        )
    )

@app.post("/api/v1/receivers", response_model=Receiver)
async def create_receiver(
    receiver: ReceiverCreate,
    session = Depends(get_db_session)
):
    """Create a new receiver."""
    return await receiver_service.create_receiver(session, receiver)

@app.get("/api/v1/receivers/{receiver_id}", response_model=Receiver)
async def get_receiver(
    receiver_id: str,
    session = Depends(get_db_session)
):
    """Get receiver by ID."""
    return await receiver_service.get_receiver(session, receiver_id)

@app.put("/api/v1/receivers/{receiver_id}", response_model=Receiver)
async def update_receiver(
    receiver_id: str,
    receiver_update: ReceiverUpdate,
    session = Depends(get_db_session)
):
    """Update receiver."""
    return await receiver_service.update_receiver(session, receiver_id, receiver_update)

@app.delete("/api/v1/receivers/{receiver_id}")
async def delete_receiver(
    receiver_id: str,
    session = Depends(get_db_session)
):
    """Delete receiver."""
    await receiver_service.delete_receiver(session, receiver_id)
    return {"message": "Receiver deleted successfully"}

# Signal endpoints
@app.get("/api/v1/signals", response_model=SignalListResponse)
async def list_signals(
    page: int = 1,
    page_size: int = 50,
    emitter_id: Optional[str] = None,
    signal_type: Optional[str] = None,
    session = Depends(get_db_session)
):
    """List signals with pagination and filtering."""
    skip = (page - 1) * page_size

    signals, total = await signal_service.list_signals(
        session=session,
        skip=skip,
        limit=page_size,
        emitter_id=emitter_id,
        signal_type=signal_type
    )

    return SignalListResponse(
        items=signals,
        pagination=PaginationInfo(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=(total + page_size - 1) // page_size
        )
    )

@app.post("/api/v1/signals", response_model=Signal)
async def create_signal(
    signal: SignalCreate,
    session = Depends(get_db_session)
):
    """Create a new signal."""
    return await signal_service.create_signal(session, signal)

@app.get("/api/v1/signals/{signal_id}", response_model=Signal)
async def get_signal(
    signal_id: str,
    session = Depends(get_db_session)
):
    """Get signal by ID."""
    return await signal_service.get_signal(session, signal_id)

@app.put("/api/v1/signals/{signal_id}", response_model=Signal)
async def update_signal(
    signal_id: str,
    signal_update: SignalUpdate,
    session = Depends(get_db_session)
):
    """Update signal."""
    return await signal_service.update_signal(session, signal_id, signal_update)

@app.delete("/api/v1/signals/{signal_id}")
async def delete_signal(
    signal_id: str,
    session = Depends(get_db_session)
):
    """Delete signal."""
    await signal_service.delete_signal(session, signal_id)
    return {"message": "Signal deleted successfully"}

# Scenario endpoints
@app.get("/api/v1/scenarios", response_model=ScenarioListResponse)
async def list_scenarios(
    page: int = 1,
    page_size: int = 50,
    status: Optional[str] = None,
    search: Optional[str] = None,
    session = Depends(get_db_session)
):
    """List scenarios with pagination and filtering."""
    skip = (page - 1) * page_size

    scenarios, total = await scenario_service.list_scenarios(
        session=session,
        skip=skip,
        limit=page_size,
        status=status,
        search=search
    )

    return ScenarioListResponse(
        items=scenarios,
        pagination=PaginationInfo(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=(total + page_size - 1) // page_size
        )
    )

@app.post("/api/v1/scenarios", response_model=Scenario)
async def create_scenario(
    scenario: ScenarioCreate,
    session = Depends(get_db_session)
):
    """Create a new scenario."""
    return await scenario_service.create_scenario(session, scenario)

@app.get("/api/v1/scenarios/{scenario_id}", response_model=Scenario)
async def get_scenario(
    scenario_id: str,
    session = Depends(get_db_session)
):
    """Get scenario by ID."""
    return await scenario_service.get_scenario(session, scenario_id)

@app.put("/api/v1/scenarios/{scenario_id}", response_model=Scenario)
async def update_scenario(
    scenario_id: str,
    scenario_update: ScenarioUpdate,
    session = Depends(get_db_session)
):
    """Update scenario."""
    return await scenario_service.update_scenario(session, scenario_id, scenario_update)

@app.delete("/api/v1/scenarios/{scenario_id}")
async def delete_scenario(
    scenario_id: str,
    session = Depends(get_db_session)
):
    """Delete scenario."""
    await scenario_service.delete_scenario(session, scenario_id)
    return {"message": "Scenario deleted successfully"}

# Simulation endpoints
@app.post("/api/v1/scenario/run", response_model=ScenarioRunResponse)
async def run_scenario(
    request: ScenarioRunRequest,
    background_tasks: BackgroundTasks,
    session = Depends(get_db_session)
):
    """Run a scenario simulation."""
    return await simulation_service.run_scenario(session, request, background_tasks)

@app.get("/api/v1/scenario/state/{scenario_id}/{timestep}", response_model=ScenarioStateResponse)
async def get_scenario_state(
    scenario_id: str,
    timestep: int,
    session = Depends(get_db_session)
):
    """Get scenario state at specific timestep."""
    return await simulation_service.get_scenario_state(session, scenario_id, timestep)

# Analytics endpoints
@app.get("/api/v1/scenario/analytics/{scenario_id}", response_model=AnalyticsResponse)
async def get_scenario_analytics(
    scenario_id: str,
    timestep: Optional[int] = None,
    metrics: List[str] = None,
    session = Depends(get_db_session)
):
    """Get scenario analytics."""
    query = AnalyticsQuery(
        scenario_id=scenario_id,
        timestep=timestep,
        metrics=metrics or []
    )
    return await analytics_service.get_scenario_analytics(session, query)

# SFL endpoints
@app.post("/api/v1/sfl/compile", response_model=SFLCompileResponse)
async def compile_sfl(
    request: SFLCompileRequest,
    session = Depends(get_db_session)
):
    """Compile SFL source code."""
    return await sfl_service.compile_sfl(session, request)

# Bulk operations
@app.post("/api/v1/bulk/create", response_model=BulkCreateResponse)
async def bulk_create(
    request: BulkCreateRequest,
    background_tasks: BackgroundTasks,
    session = Depends(get_db_session)
):
    """Bulk create entities."""
    return await scenario_service.bulk_create_entities(session, request, background_tasks)

# Export/Import endpoints
@app.post("/api/v1/export", response_model=ExportResponse)
async def export_data(
    request: ExportRequest,
    session = Depends(get_db_session)
):
    """Export scenario data."""
    return await scenario_service.export_scenario(session, request)

@app.post("/api/v1/import", response_model=ImportResponse)
async def import_data(
    request: ImportRequest,
    session = Depends(get_db_session)
):
    """Import scenario data."""
    return await scenario_service.import_scenario(session, request)

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "Signal Interpretation & Misalignment Engine",
        "docs": f"{settings.FRONTEND_URL}{settings.API_DOCS_URL}",
        "health": "/health",
        "metrics": "/metrics" if settings.PROMETHEUS_ENABLED else None,
    }

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD,
        workers=settings.WORKERS if not settings.is_development() else 1,
    )
