import os

import psycopg
from dotenv import load_dotenv
from psycopg import Connection


def get_database_url() -> str:
    """Load and validate the database connection URL."""
    load_dotenv()

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured.")

    return database_url


def get_connection() -> Connection:
    """Create a PostgreSQL connection."""
    return psycopg.connect(
        get_database_url(),
        connect_timeout=5,
    )
