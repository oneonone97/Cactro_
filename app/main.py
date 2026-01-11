"""
FastAPI application entry point for Event Booking System
Implements layered architecture with proper dependency injection
"""

from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import literal
from datetime import datetime
import uvicorn
import uuid
import logging

from app.config import settings
from app.database import create_tables, get_db
from app.api.routes import auth, events, bookings
from app.exceptions import EventBookingException
from app.utils.logger import setup_logging, get_logger
from app.utils.version import CURRENT_API_VERSION, API_VERSION_INFO

# Initialize logging
setup_logging()
logger = get_logger(__name__)

# Create FastAPI application instance
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Event Booking System API with role-based access control",
    debug=settings.debug,
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request ID middleware for structured logging
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """
    Middleware to add request ID to logging context
    """
    # Generate unique request ID
    request_id = str(uuid.uuid4())[:8]

    # Add request ID to request state for use in logging
    request.state.request_id = request_id

    # Add request ID to logger context
    logger_adapter = RequestLoggerAdapter(logger, {'request_id': request_id})

    # Store in request state for access by route handlers
    request.state.logger = logger_adapter

    response = await call_next(request)
    return response


class RequestLoggerAdapter(logging.LoggerAdapter):
    """
    Logger adapter that adds request ID to all log records
    """
    def process(self, msg, kwargs):
        # Add request_id to the logging record
        if 'extra' not in kwargs:
            kwargs['extra'] = {}
        kwargs['extra']['request_id'] = self.extra['request_id']
        return msg, kwargs


@app.on_event("startup")
async def startup_event():
    """
    Application startup event handler
    Creates database tables and performs initialization
    """
    create_tables()
    print("✅ Database tables created successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Application shutdown event handler
    Performs cleanup operations
    """
    print("🛑 Application shutting down")


@app.get("/")
async def root():
    """
    Root endpoint with API information
    """
    return {
        "message": f"Welcome to {settings.app_name} v{settings.app_version}",
        "status": "healthy",
        "api_versions": {
            "current": "v1",
            "supported": ["v1"],
            "documentation": "/docs"
        },
        "endpoints": {
            "auth": "/api/v1/auth",
            "events": "/api/v1/events",
            "bookings": "/api/v1/bookings",
            "health": "/health",
            "docs": "/docs"
        }
    }


@app.get("/health", response_model=None)
async def health_check(db = Depends(get_db)):
    """
    Health check endpoint with database connectivity verification
    """
    try:
        # Test database connectivity by executing a simple SQLAlchemy query
        result = db.execute(db.query(literal(1)).limit(1))
        result.fetchone()  # Execute the query
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        db_status = "unhealthy"

    # Determine overall health status
    overall_status = "healthy" if db_status == "healthy" else "unhealthy"

    return {
        "status": overall_status,
        "version": settings.app_version,
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/v1/")
async def api_v1_root():
    """
    API v1 root endpoint with version information
    """
    version_info = API_VERSION_INFO.get("v1", {})

    return {
        "api_version": "v1",
        "version_info": version_info,
        "endpoints": {
            "auth": {
                "register": "/api/v1/auth/register",
                "login": "/api/v1/auth/login",
                "me": "/api/v1/auth/me"
            },
            "events": {
                "list": "/api/v1/events",
                "upcoming": "/api/v1/events/upcoming",
                "create": "/api/v1/events",
                "detail": "/api/v1/events/{event_id}",
                "update": "/api/v1/events/{event_id}",
                "delete": "/api/v1/events/{event_id}"
            },
            "bookings": {
                "my_bookings": "/api/v1/bookings",
                "create": "/api/v1/bookings",
                "detail": "/api/v1/bookings/{booking_id}",
                "cancel": "/api/v1/bookings/{booking_id}"
            }
        },
        "documentation": "/docs"
    }


# Include API routers with versioning
app.include_router(
    auth.router,
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

app.include_router(
    events.router,
    prefix="/api/v1/events",
    tags=["Events"]
)

app.include_router(
    bookings.router,
    prefix="/api/v1/bookings",
    tags=["Bookings"]
)

# Backward compatibility - redirect v1 routes to maintain compatibility
# Note: In a real implementation, you might want to add version headers or deprecation notices
# For now, we'll maintain the same endpoints under v1


@app.exception_handler(EventBookingException)
async def event_booking_exception_handler(request: Request, exc: EventBookingException):
    """
    Handler for custom EventBookingException
    """
    logger.warning(f"EventBookingException: {exc.message} (status: {exc.status_code})")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            "type": exc.__class__.__name__.lower(),
            **exc.details
        }
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """
    Handler for ValueError exceptions
    """
    logger.warning(f"ValueError: {str(exc)}")
    return JSONResponse(
        status_code=400,
        content={
            "detail": str(exc),
            "type": "validation_error"
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled exceptions
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "type": "internal_error"
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info"
    )