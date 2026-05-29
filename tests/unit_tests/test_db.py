"""
Unit tests for database operations module.

Tests connection management, schema initialization, and table creation.
"""
import os
import tempfile
import duckdb
import pytest

from equalexperts_dataeng_exercise.db import (
    get_connection,
    init_schema,
    create_votes_table,
)


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        yield db_path


def test_get_connection_creates_database(temp_db):
    """Test that get_connection creates a new database file."""
    conn = get_connection(temp_db)
    assert os.path.exists(temp_db)
    conn.close()


def test_get_connection_returns_valid_connection(temp_db):
    """Test that get_connection returns a working DuckDB connection."""
    conn = get_connection(temp_db)
    result = conn.execute("SELECT 1").fetchall()
    assert result == [(1,)]
    conn.close()


def test_init_schema_creates_schema(temp_db):
    """Test that init_schema creates the blog_analysis schema."""
    conn = get_connection(temp_db)
    init_schema(conn)
    result = conn.execute(
        "SELECT schema_name FROM information_schema.schemata "
        "WHERE schema_name = 'blog_analysis'"
    ).fetchall()
    assert len(result) == 1
    conn.close()


def test_init_schema_idempotent(temp_db):
    """Test that init_schema can be called multiple times safely."""
    conn = get_connection(temp_db)
    init_schema(conn)
    init_schema(conn)
    result = conn.execute(
        "SELECT COUNT(*) FROM information_schema.schemata "
        "WHERE schema_name = 'blog_analysis'"
    ).fetchall()
    assert result[0][0] == 1
    conn.close()


def test_create_votes_table_creates_table(temp_db):
    """Test that create_votes_table creates the votes table."""
    conn = get_connection(temp_db)
    init_schema(conn)
    create_votes_table(conn)
    result = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_name = 'votes' AND table_schema = 'blog_analysis'"
    ).fetchall()
    assert len(result) == 1
    conn.close()


def test_create_votes_table_has_correct_columns(temp_db):
    """Test that votes table has expected columns with correct types."""
    conn = get_connection(temp_db)
    init_schema(conn)
    create_votes_table(conn)
    
    result = conn.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = 'votes' AND table_schema = 'blog_analysis' "
        "ORDER BY ordinal_position"
    ).fetchall()
    
    expected = [
        ("id", "INTEGER"),
        ("post_id", "INTEGER"),
        ("vote_type_id", "INTEGER"),
        ("creation_date", "TIMESTAMP"),
    ]
    assert result == expected
    conn.close()


def test_create_votes_table_idempotent(temp_db):
    """Test that create_votes_table can be called multiple times."""
    conn = get_connection(temp_db)
    init_schema(conn)
    create_votes_table(conn)
    create_votes_table(conn)
    
    result = conn.execute(
        "SELECT COUNT(*) FROM information_schema.tables "
        "WHERE table_name = 'votes' AND table_schema = 'blog_analysis'"
    ).fetchall()
    assert result[0][0] == 1
    conn.close()


def test_create_votes_table_has_primary_key(temp_db):
    """Test that id column is a primary key."""
    conn = get_connection(temp_db)
    init_schema(conn)
    create_votes_table(conn)
    
    # DuckDB doesn't have a direct way to query PRIMARY KEY constraints,
    # but we can test by attempting to insert duplicate IDs
    conn.execute(
        "INSERT INTO blog_analysis.votes VALUES (1, 100, 2, '2022-01-01T00:00:00')"
    )
    
    with pytest.raises(Exception):  # Should raise constraint violation
        conn.execute(
            "INSERT INTO blog_analysis.votes VALUES (1, 200, 2, '2022-01-02T00:00:00')"
        )
    
    conn.close()
