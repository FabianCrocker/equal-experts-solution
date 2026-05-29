"""
Unit tests for data ingestion module.

Tests loading, upsert logic, error handling, and edge cases.
"""
import os
import json
import tempfile
import duckdb
import pytest

from equalexperts_dataeng_exercise.ingest import ingest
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


@pytest.fixture
def temp_jsonl_file():
    """Create a temporary JSONL file for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = os.path.join(tmpdir, "test.jsonl")
        yield file_path


def write_jsonl(file_path, records):
    """Helper to write records to JSONL file."""
    with open(file_path, "w") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")


def test_ingest_loads_single_record(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest loads a single vote record."""
    monkeypatch.setenv("DUCKDB_DATABASE", temp_db)
    
    records = [
        {"Id": "1", "PostId": "100", "VoteTypeId": "2", 
         "CreationDate": "2022-01-01T12:00:00.000"}
    ]
    write_jsonl(temp_jsonl_file, records)
    
    # Temporarily patch get_connection to use temp_db
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        ingest(temp_jsonl_file)
        
        conn = get_connection(temp_db)
        result = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()
        assert result[0][0] == 1
        
        vote = conn.execute(
            "SELECT id, post_id, vote_type_id FROM blog_analysis.votes WHERE id = 1"
        ).fetchall()[0]
        assert vote == (1, 100, 2)
        conn.close()
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_loads_multiple_records(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest loads multiple vote records."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        records = [
            {"Id": "1", "PostId": "100", "VoteTypeId": "2", 
             "CreationDate": "2022-01-01T12:00:00.000"},
            {"Id": "2", "PostId": "101", "VoteTypeId": "3", 
             "CreationDate": "2022-01-02T12:00:00.000"},
            {"Id": "3", "PostId": "102", "VoteTypeId": "2", 
             "CreationDate": "2022-01-03T12:00:00.000"},
        ]
        write_jsonl(temp_jsonl_file, records)
        ingest(temp_jsonl_file)
        
        conn = get_connection(temp_db)
        result = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()
        assert result[0][0] == 3
        conn.close()
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_upsert_replaces_existing_records(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingesting with duplicate IDs replaces old records."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        # First ingest
        records1 = [
            {"Id": "1", "PostId": "100", "VoteTypeId": "2", 
             "CreationDate": "2022-01-01T12:00:00.000"}
        ]
        write_jsonl(temp_jsonl_file, records1)
        ingest(temp_jsonl_file)
        
        # Second ingest with updated record
        records2 = [
            {"Id": "1", "PostId": "200", "VoteTypeId": "3", 
             "CreationDate": "2022-01-02T12:00:00.000"}
        ]
        write_jsonl(temp_jsonl_file, records2)
        ingest(temp_jsonl_file)
        
        conn = get_connection(temp_db)
        result = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()
        assert result[0][0] == 1  # Still just 1 record
        
        vote = conn.execute(
            "SELECT post_id, vote_type_id FROM blog_analysis.votes WHERE id = 1"
        ).fetchall()[0]
        assert vote == (200, 3)  # Updated values
        conn.close()
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_handles_partial_updates(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest replaces only IDs that appear in batch."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        # First ingest with 3 records
        records1 = [
            {"Id": "1", "PostId": "100", "VoteTypeId": "2", 
             "CreationDate": "2022-01-01T12:00:00.000"},
            {"Id": "2", "PostId": "101", "VoteTypeId": "2", 
             "CreationDate": "2022-01-02T12:00:00.000"},
            {"Id": "3", "PostId": "102", "VoteTypeId": "2", 
             "CreationDate": "2022-01-03T12:00:00.000"},
        ]
        write_jsonl(temp_jsonl_file, records1)
        ingest(temp_jsonl_file)
        
        # Second ingest with only record 1 updated
        records2 = [
            {"Id": "1", "PostId": "999", "VoteTypeId": "3", 
             "CreationDate": "2022-01-10T12:00:00.000"}
        ]
        write_jsonl(temp_jsonl_file, records2)
        ingest(temp_jsonl_file)
        
        conn = get_connection(temp_db)
        result = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()
        # Current upsert: deletes ID 1, inserts updated ID 1. IDs 2,3 remain.
        assert result[0][0] == 3
        
        # Verify ID 1 was updated
        vote1 = conn.execute(
            "SELECT post_id, vote_type_id FROM blog_analysis.votes WHERE id = 1"
        ).fetchall()[0]
        assert vote1 == (999, 3)  # Updated values
        conn.close()
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_empty_file_does_nothing(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest with empty file doesn't error."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        # First populate table
        records1 = [
            {"Id": "1", "PostId": "100", "VoteTypeId": "2", 
             "CreationDate": "2022-01-01T12:00:00.000"}
        ]
        write_jsonl(temp_jsonl_file, records1)
        ingest(temp_jsonl_file)
        
        # Ingest empty file should not change existing data
        write_jsonl(temp_jsonl_file, [])
        ingest(temp_jsonl_file)
        
        conn = get_connection(temp_db)
        result = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()
        assert result[0][0] == 1  # Original record still there
        conn.close()
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_missing_file_raises_error(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest raises error for missing file."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        with pytest.raises(Exception):
            ingest("/nonexistent/path/file.jsonl")
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_malformed_json_raises_error(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest raises error for malformed JSON."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        # Write malformed JSON
        with open(temp_jsonl_file, "w") as f:
            f.write("{ invalid json \n")
        
        with pytest.raises(Exception):
            ingest(temp_jsonl_file)
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_missing_required_field(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest raises error when required fields are missing."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        # Missing VoteTypeId field
        records = [
            {"Id": "1", "PostId": "100", "CreationDate": "2022-01-01T12:00:00.000"}
        ]
        write_jsonl(temp_jsonl_file, records)
        
        with pytest.raises(Exception):
            ingest(temp_jsonl_file)
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_invalid_data_types(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest raises error for invalid data types."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        # Non-numeric ID
        records = [
            {"Id": "not_a_number", "PostId": "100", "VoteTypeId": "2", 
             "CreationDate": "2022-01-01T12:00:00.000"}
        ]
        write_jsonl(temp_jsonl_file, records)
        
        with pytest.raises(Exception):
            ingest(temp_jsonl_file)
    finally:
        ingest_module.get_connection = original_get_connection


def test_ingest_invalid_timestamp(temp_db, temp_jsonl_file, monkeypatch):
    """Test that ingest raises error for invalid timestamp."""
    import equalexperts_dataeng_exercise.ingest as ingest_module
    original_get_connection = ingest_module.get_connection
    ingest_module.get_connection = lambda: get_connection(temp_db)
    
    try:
        records = [
            {"Id": "1", "PostId": "100", "VoteTypeId": "2", 
             "CreationDate": "not_a_timestamp"}
        ]
        write_jsonl(temp_jsonl_file, records)
        
        with pytest.raises(Exception):
            ingest(temp_jsonl_file)
    finally:
        ingest_module.get_connection = original_get_connection
