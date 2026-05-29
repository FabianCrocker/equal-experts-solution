# Database Explorer Guide

## Quick Connection

### Local Connection (macOS/Linux with DuckDB installed)
```bash
./connect_db.sh
```

### Docker Connection
```bash
docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng duckdb warehouse.db
```

### Python Connection
```python
import duckdb
conn = duckdb.connect("warehouse.db")
result = conn.execute("SELECT * FROM blog_analysis.votes LIMIT 5").fetchall()
conn.close()
```

---

## Database Overview

### Current Data
- **Total Votes**: 40,299 records
- **Date Range**: 2017-02-28 to 2021-09-04
- **Weeks Analyzed**: 237 weeks
- **Outlier Weeks**: 165 weeks detected (69.6%)

### Vote Type Distribution
| Type | Count | % | Type | Count | % |
|------|-------|---|------|-------|---|
| 2 | 29,839 | 74.0% | 1 | 1,910 | 4.7% |
| 16 | 1,257 | 3.1% | 5 | 2,503 | 6.2% |
| 3 | 3,022 | 7.5% | 10 | 1,087 | 2.7% |

---

## Schema

### blog_analysis.votes (BASE TABLE)
Stores all vote records with incremental upsert logic.

```
Column          | Type      | Constraints
----------------|-----------|-------------------
id              | INTEGER   | PRIMARY KEY
post_id         | INTEGER   | NOT NULL
vote_type_id    | INTEGER   | NOT NULL
creation_date   | TIMESTAMP | NOT NULL
```

### blog_analysis.outlier_weeks (VIEW)
Computed view showing weeks that deviate >20% from mean votes.

```
Column       | Type    | Source
-------------|---------|-----------------------------------
year         | INTEGER | YEAR(creation_date)
week_number  | INTEGER | WEEK(creation_date)
vote_count   | BIGINT  | COUNT(*) grouped by year, week
```

---

## Useful Queries

### 1. Weekly Vote Statistics
```sql
WITH weekly_votes AS (
  SELECT 
    YEAR(creation_date) AS year,
    WEEK(creation_date) AS week,
    COUNT(*) AS votes
  FROM blog_analysis.votes
  GROUP BY YEAR(creation_date), WEEK(creation_date)
)
SELECT 
  COUNT(*) as total_weeks,
  MIN(votes) as min_votes,
  MAX(votes) as max_votes,
  CAST(AVG(votes) AS INTEGER) as avg_votes,
  CAST(STDDEV(votes) AS DECIMAL(10,2)) as stdev
FROM weekly_votes;
```

**Output**: Shows that weeks vary from 25 to 1,561 votes, with average of 170.

---

### 2. Votes by Year
```sql
SELECT 
  YEAR(creation_date) AS year,
  COUNT(*) AS total_votes,
  COUNT(DISTINCT post_id) AS unique_posts,
  COUNT(DISTINCT vote_type_id) AS vote_types
FROM blog_analysis.votes
GROUP BY YEAR(creation_date)
ORDER BY year;
```

**Output**: Breakdown of voting activity by year.

---

### 3. Top 10 Most Active Posts
```sql
SELECT 
  post_id,
  COUNT(*) as vote_count,
  COUNT(DISTINCT vote_type_id) as vote_types,
  MIN(creation_date) as first_vote,
  MAX(creation_date) as last_vote
FROM blog_analysis.votes
GROUP BY post_id
ORDER BY vote_count DESC
LIMIT 10;
```

**Output**: Posts with the most votes.

---

### 4. Vote Type Breakdown
```sql
SELECT 
  vote_type_id,
  COUNT(*) as count,
  CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS DECIMAL(5,2)) as percentage
FROM blog_analysis.votes
GROUP BY vote_type_id
ORDER BY count DESC;
```

**Output**: Percentage of votes by type (Type 2 dominates at 74%).

---

### 5. Outlier Weeks Summary
```sql
SELECT 
  year,
  COUNT(*) as outlier_count,
  SUM(vote_count) as total_votes,
  MIN(vote_count) as min_votes,
  MAX(vote_count) as max_votes
FROM blog_analysis.outlier_weeks
GROUP BY year
ORDER BY year;
```

**Output**: Outlier weeks by year.

---

### 6. Extreme Outliers (>50% deviation)
```sql
WITH weekly_votes AS (
  SELECT 
    YEAR(creation_date) AS year,
    WEEK(creation_date) AS week,
    COUNT(*) AS votes
  FROM blog_analysis.votes
  GROUP BY YEAR(creation_date), WEEK(creation_date)
),
stats AS (
  SELECT AVG(votes) AS mean_votes FROM weekly_votes
)
SELECT 
  year, week, votes,
  CAST(100 * ABS(1 - (votes::DOUBLE / mean_votes)) AS DECIMAL(5,2)) as deviation_pct
FROM weekly_votes
CROSS JOIN stats
WHERE ABS(1 - (votes::DOUBLE / mean_votes)) > 0.5
ORDER BY deviation_pct DESC
LIMIT 20;
```

**Output**: Weeks with >50% deviation from mean.

---

### 7. Voting Trends by Quarter
```sql
SELECT 
  YEAR(creation_date) as year,
  CAST((MONTH(creation_date) - 1) / 3 + 1 AS INTEGER) as quarter,
  COUNT(*) as votes,
  COUNT(DISTINCT post_id) as posts,
  CAST(AVG(COUNT(*)) OVER (PARTITION BY YEAR(creation_date)) AS INTEGER) as yearly_avg
FROM blog_analysis.votes
GROUP BY YEAR(creation_date), quarter
ORDER BY year, quarter;
```

**Output**: Quarterly trends.

---

### 8. Posts with Vote Type Diversity
```sql
SELECT 
  post_id,
  COUNT(DISTINCT vote_type_id) as vote_type_diversity,
  COUNT(*) as total_votes,
  STRING_AGG(DISTINCT CAST(vote_type_id AS VARCHAR), ', ' ORDER BY CAST(vote_type_id AS VARCHAR)) as vote_types
FROM blog_analysis.votes
GROUP BY post_id
HAVING COUNT(DISTINCT vote_type_id) >= 5
ORDER BY vote_type_diversity DESC
LIMIT 10;
```

**Output**: Posts that received different types of votes.

---

### 9. Compare Outlier vs Non-Outlier Weeks
```sql
WITH weekly_votes AS (
  SELECT 
    YEAR(creation_date) AS year,
    WEEK(creation_date) AS week,
    COUNT(*) AS votes
  FROM blog_analysis.votes
  GROUP BY YEAR(creation_date), WEEK(creation_date)
),
classified AS (
  SELECT 
    votes,
    CASE WHEN (year, week) IN (SELECT year, week_number FROM blog_analysis.outlier_weeks) 
      THEN 'Outlier' ELSE 'Normal' END as classification
  FROM weekly_votes
)
SELECT 
  classification,
  COUNT(*) as week_count,
  CAST(AVG(votes) AS INTEGER) as avg_votes,
  MIN(votes) as min_votes,
  MAX(votes) as max_votes
FROM classified
GROUP BY classification;
```

**Output**: Statistics comparison.

---

### 10. Time Series of Weekly Votes
```sql
SELECT 
  YEAR(creation_date) AS year,
  WEEK(creation_date) AS week,
  COUNT(*) as votes,
  LAG(COUNT(*)) OVER (ORDER BY YEAR(creation_date), WEEK(creation_date)) as prev_week_votes,
  CAST(100.0 * (COUNT(*) - LAG(COUNT(*)) OVER (ORDER BY YEAR(creation_date), WEEK(creation_date))) 
    / NULLIF(LAG(COUNT(*)) OVER (ORDER BY YEAR(creation_date), WEEK(creation_date)), 0) AS DECIMAL(6,2)) as week_over_week_pct
FROM blog_analysis.votes
GROUP BY YEAR(creation_date), WEEK(creation_date)
ORDER BY year, week
LIMIT 20;
```

**Output**: Week-over-week change rate.

---

## Interactive Commands

### Connect and Explore
```bash
# Start interactive session
duckdb warehouse.db

# In DuckDB CLI:
.schema                     # Show all tables and views
.mode list                  # Change output format
SELECT COUNT(*) FROM blog_analysis.votes;  # Run queries
.quit                       # Exit
```

### Common DuckDB CLI Commands
```
.schema              - Show database schema
.tables              - List all tables
.mode csv            - Switch to CSV output
.mode json           - Switch to JSON output
.output filename     - Save output to file
.read filename       - Execute SQL from file
.timer               - Show query execution time
.quit                - Exit DuckDB
```

---

## Performance Tips

### 1. Use LIMIT for Large Result Sets
```sql
SELECT * FROM blog_analysis.votes LIMIT 1000;  -- Fast
SELECT * FROM blog_analysis.votes;              -- Slower, 40K rows
```

### 2. Filter Early
```sql
-- Good: Filter before aggregation
SELECT vote_type_id, COUNT(*) FROM blog_analysis.votes 
WHERE YEAR(creation_date) = 2020 
GROUP BY vote_type_id;

-- Bad: Get all then filter
SELECT * FROM blog_analysis.votes 
WHERE YEAR(creation_date) = 2020;
```

### 3. Use Aggregation Functions
```sql
-- Efficient
SELECT COUNT(DISTINCT post_id) FROM blog_analysis.votes;

-- Less efficient
SELECT COUNT(*) FROM (SELECT DISTINCT post_id FROM blog_analysis.votes);
```

---

## Troubleshooting

### Error: "Table with name votes does not exist"
**Solution**: Run ingestion first
```bash
docker run --rm -v "$(pwd):/home/dataeng" equal-experts-dataeng \
  python3 -m equalexperts_dataeng_exercise.scripts.exercise ingest-data
```

### Error: "division by zero in outlier calculation"
**Solution**: Data may be empty. Re-ingest and run outlier detection:
```bash
docker run --rm -v "$(pwd):/home/dataeng" equal-experts-dataeng \
  python3 -m equalexperts_dataeng_exercise.scripts.exercise detect-outliers
```

### Slow Query Performance
**Solution**: DuckDB loads entire database into memory. For this dataset:
- File size: ~1.0 MB
- Queries typically execute in <100ms
- First query may be slower (file load)

---

## Data Quality Notes

- All 40,299 vote IDs are unique (no duplicates)
- Dates range across 4 years (good for trend analysis)
- Vote types 1, 2, 3, 5, 8, 9, 10, 11, 12, 15, 16 all present
- 11,613 unique posts (high content diversity)
- 165 outlier weeks (69.6% of weeks) - significant variation

---

## Next Steps

1. **Explore the data** using queries above
2. **Create custom views** for your analysis
3. **Export results** to CSV/JSON using `.mode` and `.output`
4. **Integrate with Python** for advanced analysis
5. **Check TESTING_STRATEGY.md** for data quality considerations

