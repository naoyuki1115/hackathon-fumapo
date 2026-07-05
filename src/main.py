import os

import psycopg
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Fumapo API", version="0.1.0")

# Read database URL from environment variable
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/fumapo")

@app.get("/")
def read_root():
    """
    Root endpoint to confirm service is running.
    """
    return {"message": "Welcome to Fumapo API"}

@app.get("/health")
def health_check():
    """
    Health check endpoint verifying the API service and Database connection.
    """
    try:
        # Attempt to establish a brief connection to PostgreSQL to check health
        with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database connection failure: {str(e)}"
        ) from e
