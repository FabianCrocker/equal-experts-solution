#!/bin/bash
# Interactive DuckDB Explorer for the vote analysis database

echo ""
echo "═══════════════════════════════════════════════════════════════════════════════════════"
echo "                    DUCKDB DATABASE EXPLORER"
echo "                    warehouse.db - Vote Analysis Database"
echo "═══════════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "Database loaded with:"
echo "  ✓ 40,299 vote records (2017-2021)"
echo "  ✓ 237 weeks of data"
echo "  ✓ 165 outlier weeks detected"
echo ""
echo "Available commands:"
echo "  .schema               - Show database schema"
echo "  .tables               - List all tables"
echo "  SELECT * FROM blog_analysis.votes LIMIT 5;     - Sample vote records"
echo "  SELECT * FROM blog_analysis.outlier_weeks LIMIT 10;  - Sample outliers"
echo ""
echo "Example queries:"
echo "  -- Count votes by year"
echo "  SELECT YEAR(creation_date), COUNT(*) FROM blog_analysis.votes"
echo "  GROUP BY YEAR(creation_date) ORDER BY 1;"
echo ""
echo "  -- Top 10 outlier weeks by vote count"
echo "  SELECT year, week_number, vote_count FROM blog_analysis.outlier_weeks"
echo "  ORDER BY vote_count DESC LIMIT 10;"
echo ""
echo "  -- Average votes per vote type"
echo "  SELECT vote_type_id, COUNT(*) as count FROM blog_analysis.votes"
echo "  GROUP BY vote_type_id ORDER BY count DESC;"
echo ""

cd "$(dirname "$0")" || exit 1

# Check if warehouse.db exists
if [ ! -f warehouse.db ]; then
    echo "ERROR: warehouse.db not found!"
    echo "Please run ingestion first:"
    echo "  docker run --rm -v \"\$(pwd):/home/dataeng\" equal-experts-dataeng \\"
    echo "    python3 -m equalexperts_dataeng_exercise.scripts.exercise ingest-data"
    exit 1
fi

# Run interactive DuckDB CLI
duckdb warehouse.db

