from shared.db import get_connection


SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    email           VARCHAR(255) UNIQUE NOT NULL,
    stripe_customer_id VARCHAR(255),
    plan            VARCHAR(50) DEFAULT 'free',
    created_at      TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS payments (
    id              SERIAL PRIMARY KEY,
    client_id       INTEGER REFERENCES clients(id),
    stripe_payment_id VARCHAR(255) UNIQUE,
    amount          NUMERIC(10, 2) NOT NULL,
    currency        VARCHAR(10) DEFAULT 'usd',
    status          VARCHAR(50) NOT NULL,
    description     TEXT,
    created_at      TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS support_tickets (
    id              SERIAL PRIMARY KEY,
    client_id       INTEGER REFERENCES clients(id),
    subject         VARCHAR(500) NOT NULL,
    category        VARCHAR(100),
    priority        VARCHAR(50) DEFAULT 'medium',
    status          VARCHAR(50) DEFAULT 'open',
    sentiment       VARCHAR(50),
    created_at      TIMESTAMP DEFAULT NOW()
);
"""


def run_migrations():
    """Create all tables if they don't exist."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(SCHEMA)
        conn.commit()
        print("✓ Tables created successfully")
        
        # Show what was created
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        print("  Tables in database:")
        for table in tables:
            print(f"    - {table['table_name']}")
    finally:
        conn.close()


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    run_migrations()