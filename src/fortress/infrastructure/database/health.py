import logging

import psycopg

from fortress.infrastructure.database.connection import get_connection

logger = logging.getLogger(__name__)


def check_database_connection() -> bool:
    """Check whether PostgreSQL accepts queries."""
    try:
        with get_connection() as connection:
            result = connection.execute("SELECT 1").fetchone()
            return result == (1,)
    except psycopg.Error:
        logger.exception("PostgreSQL health check failed.")
        return False
