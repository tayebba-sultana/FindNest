
import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_db_connection():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured.")

    conn = psycopg2.connect(
        database_url,
        sslmode="require",
        cursor_factory=RealDictCursor
    )

    return conn


def create_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lost_items (
            id BIGSERIAL PRIMARY KEY,
            item_name TEXT NOT NULL,
            category TEXT,
            location TEXT,
            description TEXT,
            date_reported TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL DEFAULT 'Active'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS found_items (
            id BIGSERIAL PRIMARY KEY,
            item_name TEXT NOT NULL,
            category TEXT,
            location TEXT,
            description TEXT,
            email TEXT,
            image_path TEXT,
            date_reported TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL DEFAULT 'Active'
        )
    """)

    # Safely add status to existing databases.
    # Existing listings will automatically become Active.

    cursor.execute("""
        ALTER TABLE lost_items
        ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'Active'
    """)

    cursor.execute("""
        ALTER TABLE found_items
        ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'Active'
    """)

    conn.commit()
    cursor.close()
    conn.close()

    print("FindNest database and status tracking initialized successfully!")


if __name__ == "__main__":
    create_database()
