"""FastAPI application main entry point."""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.session import init_db
from app.api.routes import leads, responses, feedback, webhooks

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Lead Detection API",
    description="Email-based lead detection and response system with SMS support",
    version="2.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(leads.router, prefix="/api/leads", tags=["leads"])
app.include_router(responses.router, prefix="/api/leads", tags=["responses"])
app.include_router(feedback.router, prefix="/api/leads", tags=["feedback"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")


@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "lead-detection-api",
        "multi_tenant": True,
        "sms_enabled": bool(settings.telnyx_api_key),
    }


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "message": "Lead Detection API",
        "version": "2.0.0",
        "docs": "/docs",
        "features": ["multi-tenancy", "sms-responses", "email-responses"],
    }
