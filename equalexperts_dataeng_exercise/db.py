"""Database connection and schema initialization for blog analysis."""
import duckdb


def get_connection(db_path: str = "warehouse.db") -> duckdb.DuckDBPyConnection:
    """Establish a connection to the DuckDB warehouse."""
    return duckdb.connect(db_path)


def init_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Initialize the blog_analysis schema if it doesn't already exist."""
    conn.execute("CREATE SCHEMA IF NOT EXISTS blog_analysis")


def create_votes_table(conn: duckdb.DuckDBPyConnection) -> None:
    """
    Create the votes table in the blog_analysis schema.
    
    The table stores vote records with their associated metadata.
    Using INTEGER for IDs and TIMESTAMP for dates provides efficient
    storage and query performance for analytics workloads.
    """
    conn.execute("""
        CREATE TABLE IF NOT EXISTS blog_analysis.votes (
            id INTEGER PRIMARY KEY,
            post_id INTEGER NOT NULL,
            vote_type_id INTEGER NOT NULL,
            creation_date TIMESTAMP NOT NULL
        )
    """)
