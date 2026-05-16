import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_connection():
    """
    Returns a psycopg2 connection to the database.
    Uses RealDictCursor so rows come back as dicts, not tuples.
    """
    return psycopg2.connect(
        os.getenv("DATABASE_URL"),
        cursor_factory=RealDictCursor,
    )