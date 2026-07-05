import logging
import os
import psycopg
from src import config

logger = logging.getLogger("fumapo.database")

def get_db_connection():
    """
    Establish and return a new PostgreSQL database connection.
    """
    return psycopg.connect(config.DATABASE_URL)

def init_db():
    """
    Initialize the database by running schema.sql.
    """
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    if not os.path.exists(schema_path):
        logger.warning("schema.sql not found at %s. Skipping database initialization.", schema_path)
        return

    logger.info("Initializing database schema from %s", schema_path)
    try:
        with open(schema_path, encoding="utf-8") as f:
            schema_sql = f.read()

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Enable vector extension first (requires superuser or appropriate DB settings)
                # We wrap it in exception handling in case vector extension is missing or lacks privilege
                try:
                    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                    conn.commit()
                except Exception as e:
                    logger.warning("Could not create vector extension: %s. Proceeding without pgvector features.", e)
                    conn.rollback()

                cur.execute(schema_sql)
                conn.commit()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error("Failed to initialize database: %s", e)
        raise e
