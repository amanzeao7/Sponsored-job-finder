"""Database module for PostgreSQL operations."""

import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values
from typing import List, Dict, Any, Optional


def get_connection(
    host: str,
    port: int,
    database: str,
    user: str,
    password: str
) -> psycopg2.extensions.connection:
    """Create a PostgreSQL database connection."""
    return psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password
    )


def init_database(conn: psycopg2.extensions.connection) -> None:
    """Initialize the database schema."""
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sponsors (
                id SERIAL PRIMARY KEY,
                organisation_name VARCHAR(500) NOT NULL,
                town_city VARCHAR(255),
                county VARCHAR(255),
                type_rating VARCHAR(100),
                route VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(organisation_name, town_city, route)
            );

            CREATE INDEX IF NOT EXISTS idx_sponsors_organisation
            ON sponsors(organisation_name);

            CREATE INDEX IF NOT EXISTS idx_sponsors_route
            ON sponsors(route);

            CREATE INDEX IF NOT EXISTS idx_sponsors_town
            ON sponsors(town_city);
        """)
        conn.commit()


def upsert_sponsors(
    conn: psycopg2.extensions.connection,
    sponsors: List[Dict[str, Any]]
) -> Dict[str, int]:
    """
    Insert or update sponsors with deduplication.
    Returns count of inserted and updated records.
    """
    if not sponsors:
        return {"inserted": 0, "updated": 0}

    inserted = 0
    updated = 0

    with conn.cursor() as cur:
        for sponsor in sponsors:
            cur.execute("""
                INSERT INTO sponsors (
                    organisation_name,
                    town_city,
                    county,
                    type_rating,
                    route,
                    updated_at
                )
                VALUES (%(organisation_name)s, %(town_city)s, %(county)s,
                        %(type_rating)s, %(route)s, CURRENT_TIMESTAMP)
                ON CONFLICT (organisation_name, town_city, route)
                DO UPDATE SET
                    county = EXCLUDED.county,
                    type_rating = EXCLUDED.type_rating,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING (xmax = 0) AS inserted
            """, sponsor)

            result = cur.fetchone()
            if result and result[0]:
                inserted += 1
            else:
                updated += 1

        conn.commit()

    return {"inserted": inserted, "updated": updated}


def get_sponsor_count(conn: psycopg2.extensions.connection) -> int:
    """Get total number of sponsors in database."""
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM sponsors")
        result = cur.fetchone()
        return result[0] if result else 0


def search_sponsors(
    conn: psycopg2.extensions.connection,
    query: Optional[str] = None,
    town: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Search sponsors by name or town."""
    with conn.cursor() as cur:
        conditions = []
        params = []

        if query:
            conditions.append("organisation_name ILIKE %s")
            params.append(f"%{query}%")

        if town:
            conditions.append("town_city ILIKE %s")
            params.append(f"%{town}%")

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        cur.execute(f"""
            SELECT organisation_name, town_city, county, type_rating, route
            FROM sponsors
            WHERE {where_clause}
            ORDER BY organisation_name
            LIMIT %s
        """, params + [limit])

        columns = ['organisation_name', 'town_city', 'county', 'type_rating', 'route']
        return [dict(zip(columns, row)) for row in cur.fetchall()]
