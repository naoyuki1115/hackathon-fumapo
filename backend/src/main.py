import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg

from src import config
from src.database import init_db, get_db_connection
from src.routers import fuman, locations

# Configure application-wide logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("fumapo.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan events to manage startup and shutdown processes.
    Initializes the database schema.
    """
    logger.info("Starting Fumapo API service...")
    try:
        init_db()
    except Exception as e:
        logger.critical("Critical error during database schema initialization: %s", e)
    
    yield
    
    logger.info("Stopping Fumapo API service...")

app = FastAPI(
    title="Fumapo API",
    version="0.2.0",
    description="Backend API for Fumapo - Complaint Andon Platform (Submission & Clarification)",
    lifespan=lifespan
)

# Enable CORS for smooth front-end developer local integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Open to all origins for hackathon development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register endpoints routers
app.include_router(locations.router)
app.include_router(fuman.router)

@app.get("/")
def read_root():
    """
    Welcome endpoint confirming service health and mock status.
    """
    return {
        "message": "Welcome to Fumapo API",
        "mock_mode": config.MOCK_AI
    }

@app.get("/health")
def health_check():
    """
    Perform a quick service check verifying database availability.
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        return {
            "status": "healthy",
            "database": "connected",
            "mock_mode": config.MOCK_AI
        }
    except Exception as e:
        logger.error("Health check failure: %s", e)
        raise HTTPException(
            status_code=500,
            detail=f"Database connection failure: {e}"
        ) from e
