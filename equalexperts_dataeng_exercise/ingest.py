"""
Ingestion module for loading vote data into the warehouse.

This module handles incremental loading of vote records from JSONL files.
It supports both initial loads and updates to existing records with the same ID.
Data is treated as an upsert operation: existing records are replaced,
new records are inserted, ensuring the final table contains only unique vote IDs.
"""
import sys

from equalexperts_dataeng_exercise.db import (
    get_connection,
    init_schema,
    create_votes_table,
)


def ingest(file_path: str) -> None:
    """
    Load vote data from a JSONL file into the votes table.
    
    The ingestion process:
    1. Initializes the schema and votes table
    2. Reads the JSONL file using DuckDB's native JSON reader
    3. Performs an upsert: deletes any existing records with matching IDs,
       then inserts all records from the file
    
    This approach ensures idempotent loading - running ingestion multiple
    times with the same file produces consistent results.
    
    Args:
        file_path: Path to the JSONL file containing vote records.
                   Each line should be a JSON object with fields:
                   Id, PostId, VoteTypeId, CreationDate
    """
    conn = get_connection()
    init_schema(conn)
    create_votes_table(conn)

    # Use DuckDB's native JSON reader for efficient bulk loading
    # This is much faster than parsing line-by-line in Python
    conn.execute(
        """
        CREATE OR REPLACE TEMP TABLE temp_votes AS
        SELECT * FROM read_json_auto(?)
        """,
        [file_path],
    )

    # Check if temp table has any records
    count_result = conn.execute("SELECT COUNT(*) FROM temp_votes").fetchall()
    record_count = count_result[0][0]

    if record_count > 0:
        # Delete any existing records with IDs that appear in this batch
        # This ensures the upsert behavior handles updates correctly
        conn.execute(
            """
            DELETE FROM blog_analysis.votes
            WHERE id IN (SELECT CAST(Id AS INTEGER) FROM temp_votes)
            """
        )

        # Insert all records from the file
        # Cast string fields to appropriate types for the target table
        conn.execute(
            """
            INSERT INTO blog_analysis.votes (id, post_id, vote_type_id, creation_date)
            SELECT
                CAST(Id AS INTEGER),
                CAST(PostId AS INTEGER),
                CAST(VoteTypeId AS INTEGER),
                CAST(CreationDate AS TIMESTAMP)
            FROM temp_votes
            """
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        ingest(sys.argv[1])
    else:
        print("Usage: python -m equalexperts_dataeng_exercise.ingest <file_path>")
