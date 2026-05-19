"""Run database migrations. Called by the K8s Job: python -m app.migrate"""
import os
import sys
import logging
import psycopg2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "store_db")
DB_USER = os.getenv("DB_USER", "klight")
DB_PASSWORD = os.getenv("DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "klight"))
MIGRATION_VERSION = os.getenv("MIGRATION_VERSION", "v1")


def get_conn(dbname=None):
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT,
        dbname=dbname or DB_NAME,
        user=DB_USER, password=DB_PASSWORD,
    )


def ensure_db():
    conn = get_conn(dbname="postgres")
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(f"SELECT 1 FROM pg_database WHERE datname=%s", (DB_NAME,))
        if not cur.fetchone():
            cur.execute(f"CREATE DATABASE {DB_NAME}")
            logger.info("Created database %s", DB_NAME)
    conn.close()


V1_SQL = """
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price NUMERIC(10,2) NOT NULL,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS sales (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO products (name, price) VALUES
    ('Widget A', 10.00),
    ('Widget B', 25.00),
    ('Widget C', 5.00)
ON CONFLICT DO NOTHING;
"""

V2_SQL = """
ALTER TABLE products ADD COLUMN IF NOT EXISTS description TEXT DEFAULT '';
UPDATE products SET description = 'Producto de alta calidad' WHERE id = 1 AND description = '';
UPDATE products SET description = 'El más vendido'           WHERE id = 2 AND description = '';
UPDATE products SET description = 'Económico y confiable'    WHERE id = 3 AND description = '';
"""


def run():
    ensure_db()
    conn = get_conn()
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            if MIGRATION_VERSION == "v1":
                logger.info("Running migration v1 (create tables + seed)")
                cur.execute(V1_SQL)
            elif MIGRATION_VERSION == "v2":
                logger.info("Running migration v2 (add description column)")
                cur.execute(V2_SQL)
            else:
                logger.error("Unknown MIGRATION_VERSION: %s", MIGRATION_VERSION)
                sys.exit(1)
        logger.info("Migration %s complete", MIGRATION_VERSION)
    finally:
        conn.close()


if __name__ == "__main__":
    run()
