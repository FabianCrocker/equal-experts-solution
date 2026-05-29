"""
Testing Strategy and Future Failure Modes

This document outlines the comprehensive testing approach and identifies
potential failure points that could cause issues in production.
"""

# TESTING APPROACH

## Test Structure

The test suite is organized into three tiers:

### 1. Unit Tests (tests/unit_tests/)
- test_db.py: Database connectivity, schema initialization, table creation
- test_ingest.py: Data loading, upsert logic, error handling, edge cases
- test_outliers.py: Outlier calculation, view creation, statistical validation

### 2. Integration Tests (tests/exercise_tests/)
- test_ingestion.py: End-to-end ingestion with real dataset
- test_outliers.py: End-to-end outlier detection with real dataset

### 3. Edge Cases Covered

**Database Layer (test_db.py):**
- Connection establishment and file creation
- Schema idempotency (multiple init calls)
- Table idempotency (multiple creates)
- Primary key constraint enforcement
- Column type validation

**Ingestion Layer (test_ingest.py):**
- Single record loading
- Multiple record loading
- Upsert behavior (replacement of duplicate IDs)
- Partial updates (only specified IDs deleted)
- Empty file handling
- Missing file detection
- Malformed JSON parsing errors
- Missing required fields
- Invalid data type conversions
- Invalid timestamp formats

**Outliers Layer (test_outliers.py):**
- View creation and structure
- Uniform data (no outliers)
- Above-threshold weeks (>120% of mean)
- Below-threshold weeks (<80% of mean)
- Example dataset from README validation
- Chronological sorting
- Empty table handling

## Running Tests

```bash
# Unit tests only
poetry run pytest tests/unit_tests/ -v

# Integration tests only
poetry run pytest tests/exercise_tests/ -v

# All tests
poetry run pytest tests/ -v

# With coverage
poetry run pytest tests/ --cov=equalexperts_dataeng_exercise --cov-report=html
```

---

# FUTURE FAILURE MODES AND MITIGATION STRATEGIES

## 1. Data Quality Issues

### Problem: NULL or Missing Values
**Symptoms:** Ingestion succeeds but queries fail; unclear vote counts
**Prevention:**
- Add NOT NULL constraints to all vote columns
- Add pre-validation step that counts/logs NULL values
- Reject batches with NULL in key fields (id, creation_date)

**Detection Code:**
```python
def validate_nulls(conn):
    result = conn.execute(
        "SELECT COUNT(*) FROM blog_analysis.votes WHERE id IS NULL "
        "OR creation_date IS NULL"
    ).fetchall()
    if result[0][0] > 0:
        raise ValueError("Found NULL values in critical columns")
```

### Problem: Duplicate IDs Within Same Batch
**Symptoms:** Unpredictable data loss during upsert
**Prevention:**
- Add duplicate detection before delete step
- Log warning but allow (last one wins)
- Alternative: reject batch entirely

**Detection Code:**
```python
def detect_batch_duplicates(conn, temp_table):
    duplicates = conn.execute(
        f"SELECT Id, COUNT(*) FROM {temp_table} GROUP BY Id HAVING COUNT(*) > 1"
    ).fetchall()
    if duplicates:
        logging.warning(f"Found duplicate IDs in batch: {duplicates}")
```

### Problem: Future-Dated Records
**Symptoms:** Outlier calculations skewed by unexpected future votes
**Prevention:**
- Add validation that creation_date <= today
- Add 24-hour grace period for timezone issues
- Log and quarantine future records

**Detection Code:**
```python
def validate_dates(conn, temp_table):
    future = conn.execute(
        f"SELECT COUNT(*) FROM {temp_table} "
        f"WHERE CreationDate > CURRENT_TIMESTAMP + INTERVAL 1 DAY"
    ).fetchall()
    if future[0][0] > 0:
        raise ValueError(f"Found {future[0][0]} future-dated records")
```

---

## 2. File and Format Issues

### Problem: Encoding Issues (UTF-8 vs Latin-1)
**Symptoms:** JSON parsing fails on non-ASCII characters
**Prevention:**
- Explicitly specify UTF-8 encoding
- Add encoding validation at start of ingest
- Handle common encoding errors gracefully

**Code:**
```python
with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
    for line in f:
        # ... parse
```

### Problem: Line Endings (CRLF vs LF)
**Symptoms:** Last field of line is corrupted on Windows
**Prevention:**
- DuckDB handles this automatically
- Validate first few lines match schema
- Test with both Unix and Windows line endings

### Problem: Incomplete File Upload
**Symptoms:** File exists but is being written to; partial data ingested
**Prevention:**
- Use temporary file + atomic rename
- Add file size consistency check (run twice, verify same size)
- Implement file lock detection

**Code:**
```python
import os
def check_file_consistency(file_path):
    size1 = os.path.getsize(file_path)
    time.sleep(0.1)
    size2 = os.path.getsize(file_path)
    if size1 != size2:
        raise ValueError("File is still being written to")
```

### Problem: Extremely Large Files (Memory Exhaustion)
**Symptoms:** OOM error during JSON parsing
**Prevention:**
- DuckDB's streaming JSON reader prevents this
- Add file size validation
- Implement chunked ingestion for >10GB files
- Monitor memory usage

**Code:**
```python
def validate_file_size(file_path, max_size_mb=5000):
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > max_size_mb:
        raise ValueError(f"File too large: {size_mb}MB")
```

---

## 3. Database Issues

### Problem: Schema Mismatch After Updates
**Symptoms:** Ingestion fails with "column not found" error
**Prevention:**
- Version schema migrations explicitly
- Add schema validation step before loading
- Maintain backward compatibility or document breaking changes

**Code:**
```python
def validate_schema(conn):
    result = conn.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema='blog_analysis' AND table_name='votes'"
    ).fetchall()
    expected = {'id', 'post_id', 'vote_type_id', 'creation_date'}
    actual = {row[0] for row in result}
    if actual != expected:
        raise ValueError(f"Schema mismatch. Expected {expected}, got {actual}")
```

### Problem: Concurrent Access (Race Conditions)
**Symptoms:** Ingestion fails with "locked database" or duplicate/missing records
**Prevention:**
- Use DuckDB's built-in locking (implicit)
- Add explicit transaction management
- For concurrent access, use WAL (Write-Ahead Logging) mode
- Implement retry logic with exponential backoff

**Code:**
```python
import time
def ingest_with_retry(file_path, max_retries=3):
    for attempt in range(max_retries):
        try:
            ingest(file_path)
            return
        except Exception as e:
            if "locked" in str(e) and attempt < max_retries - 1:
                wait = 2 ** attempt
                logging.warning(f"Database locked. Retry in {wait}s")
                time.sleep(wait)
            else:
                raise
```

### Problem: Disk Space Exhaustion
**Symptoms:** Ingestion fails with "no space left on device"
**Prevention:**
- Check available disk before loading
- Set up alerts for >90% disk usage
- Implement archival strategy for old data

**Code:**
```python
import shutil
def check_disk_space(path, min_mb=1000):
    stat = shutil.disk_usage(path)
    available_mb = stat.free / (1024 * 1024)
    if available_mb < min_mb:
        raise ValueError(f"Insufficient disk space: {available_mb}MB available")
```

### Problem: Database File Corruption
**Symptoms:** Random failures, data inconsistency, or complete inaccessibility
**Prevention:**
- Implement automated backups before each load
- Use integrity checks: `PRAGMA integrity_check`
- Maintain replica for recovery
- Use checksums for data validation

**Code:**
```python
def verify_database_integrity(conn):
    result = conn.execute("PRAGMA integrity_check").fetchall()
    if result[0][0] != "ok":
        raise ValueError(f"Database integrity check failed: {result}")
```

---

## 4. Data Type and Conversion Issues

### Problem: Integer Overflow
**Symptoms:** Vote IDs > 2^31 fail to convert; silent truncation
**Prevention:**
- Use BIGINT for IDs if they exceed 2.1 billion
- Add validation for ID ranges
- Log maximum ID seen for trend monitoring

**Code:**
```python
def validate_id_range(conn):
    result = conn.execute(
        "SELECT MAX(CAST(Id AS BIGINT)) FROM temp_votes"
    ).fetchall()
    max_id = result[0][0]
    if max_id > 2**31:
        logging.info(f"IDs exceed 32-bit range: {max_id}")
```

### Problem: Timestamp Parsing Ambiguity
**Symptoms:** Times are off by hours/days; 2022-01-13 could be Jan 1 or Jan 13
**Prevention:**
- Enforce ISO 8601 format strictly: YYYY-MM-DDTHH:MM:SS.sss
- Test with edge cases (leap years, DST transitions, year boundaries)
- Reject non-standard formats

**Test Cases:**
```python
timestamps_to_test = [
    "2022-02-28T23:59:59.999",  # Day before leap day
    "2020-02-29T00:00:00.000",  # Leap day
    "2022-01-01T00:00:00.000",  # Year start
    "2021-12-31T23:59:59.999",  # Year end
]
```

### Problem: Vote Type ID Out of Range
**Symptoms:** Invalid vote type persists; analysis includes garbage data
**Prevention:**
- Maintain whitelist of valid vote types
- Add CHECK constraint: vote_type_id IN (1, 2, 3, ...)
- Log and count rejected records

**Code:**
```python
def validate_vote_types(conn, temp_table):
    invalid = conn.execute(
        f"SELECT DISTINCT VoteTypeId FROM {temp_table} "
        f"WHERE CAST(VoteTypeId AS INTEGER) NOT IN (1, 2, 3, 4)"
    ).fetchall()
    if invalid:
        logging.warning(f"Invalid vote types: {invalid}")
```

---

## 5. Statistical and Logic Issues

### Problem: Empty Dataset (No Votes)
**Symptoms:** Outlier calculation fails with "division by zero"
**Prevention:**
- Check row count before outlier calculation
- Return empty result set gracefully
- Add special handling for single-week datasets

**Code:**
```python
def check_minimum_data(conn):
    count = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()[0][0]
    if count == 0:
        logging.warning("No votes in database. Skipping outlier calculation.")
        return False
    return True
```

### Problem: All Weeks Have Identical Vote Counts
**Symptoms:** Standard deviation is zero; comparison is meaningless
**Prevention:**
- Detect low variance datasets
- Return all or no weeks as outliers (configuration-dependent)
- Log warning: "No variance in data. Consider reviewing outlier threshold."

**Code:**
```python
def check_data_variance(conn):
    result = conn.execute(
        "SELECT STDDEV(vote_count) FROM "
        "(SELECT COUNT(*) AS vote_count FROM blog_analysis.votes "
        "GROUP BY YEAR(creation_date), WEEK(creation_date))"
    ).fetchall()
    if result[0][0] == 0 or result[0][0] is None:
        logging.warning("No variance in weekly vote counts")
```

### Problem: Week Number Boundary Ambiguity (ISO vs US)
**Symptoms:** Week numbers differ between systems; incorrect grouping
**Prevention:**
- Document that ISO 8601 week numbering is used
- Be aware of boundary issues on Jan 1 and Dec 31
- Test with specific dates known to be on week boundaries

**Test Cases:**
```python
dates = {
    "2022-01-01": 52,  # Actually week 52 of 2021 in ISO
    "2022-01-03": 1,   # First Monday of 2022
    "2022-12-31": 52,  # Last day of 2022
}
```

### Problem: Outlier Threshold Too Sensitive/Insensitive
**Symptoms:** Too many false positives or misses actual anomalies
**Prevention:**
- Make threshold configurable
- Log all week statistics (mean, stdev, outlier count)
- Review threshold quarterly based on trends

**Monitoring Code:**
```python
def log_statistical_summary(conn):
    summary = conn.execute("""
        WITH weekly_votes AS (
            SELECT COUNT(*) as vote_count 
            FROM blog_analysis.votes 
            GROUP BY YEAR(creation_date), WEEK(creation_date)
        )
        SELECT 
            AVG(vote_count) as mean,
            STDDEV(vote_count) as stdev,
            MIN(vote_count) as min,
            MAX(vote_count) as max,
            COUNT(*) as num_weeks
        FROM weekly_votes
    """).fetchall()
    logging.info(f"Vote statistics: {summary}")
```

---

## 6. Operational Issues

### Problem: Long-Running Ingestion (Timeout)
**Symptoms:** Process kills after N seconds; partial data persists
**Prevention:**
- Monitor ingestion time; alert if >10x baseline
- Implement checkpoint/resume for large files
- Add timeout parameters

**Code:**
```python
import signal
def timeout_handler(signum, frame):
    raise TimeoutError("Ingestion took too long")

signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm(300)  # 5 minute timeout
try:
    ingest(file_path)
finally:
    signal.alarm(0)
```

### Problem: Log Files Growing Unbounded
**Symptoms:** Disk fills with logs; monitoring becomes impossible
**Prevention:**
- Implement log rotation
- Use structured logging (JSON)
- Archive logs to cloud storage

**Code:**
```python
from logging.handlers import RotatingFileHandler
handler = RotatingFileHandler(
    'ingest.log',
    maxBytes=100_000_000,  # 100 MB
    backupCount=10
)
```

### Problem: Missing Observability/Metrics
**Symptoms:** Errors go unnoticed; SLA breaches surprise team
**Prevention:**
- Log key metrics: row counts, load times, error counts
- Export metrics to monitoring system
- Set up alerts for anomalies

**Metrics to Track:**
```python
metrics = {
    'records_ingested': 40299,
    'ingestion_time_seconds': 0.45,
    'outlier_weeks_found': 165,
    'database_size_mb': 42.3,
    'ingestion_success_rate': 99.8,
}
```

---

## Summary: Testing Checklist

- [ ] Unit tests pass (db, ingest, outliers)
- [ ] Integration tests pass with real dataset
- [ ] Test with empty file
- [ ] Test with missing required fields
- [ ] Test with malformed JSON
- [ ] Test with duplicate IDs in same batch
- [ ] Test idempotency (run ingestion twice)
- [ ] Test error recovery (partial failure + retry)
- [ ] Test with large file (>1GB)
- [ ] Test with timezone edge cases (DST, year boundaries)
- [ ] Monitor disk space during test
- [ ] Verify database integrity after load
- [ ] Check for race conditions (concurrent access)
- [ ] Validate outlier calculation matches expected output
- [ ] Verify schema matches documentation

