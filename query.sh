#!/bin/bash
# Quick SQL query scripts for warehouse.db

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

show_usage() {
    echo "Usage: ./query.sh <script_name>"
    echo ""
    echo "Available query scripts:"
    echo "  votes-by-year          - Show vote count by year"
    echo "  vote-types             - Show top 10 vote types"
    echo "  outliers-by-count      - Top 10 outlier weeks by vote count"
    echo "  outliers-by-year       - Outlier weeks chronologically"
    echo "  weekly-stats           - Overall weekly statistics"
    echo "  posts-activity         - Top 10 most active posts"
    echo "  vote-distribution      - Full vote type distribution"
    echo "  monthly-trends         - Votes by month"
    echo ""
    exit 1
}

run_query() {
    local script_name=$1
    
    case $script_name in
        votes-by-year)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('SELECT YEAR(creation_date), COUNT(*) FROM blog_analysis.votes GROUP BY YEAR(creation_date) ORDER BY 1').fetchall()
print('Votes by year:')
for year, count in result:
    print(f'  {year}: {count:,}')
conn.close()
"
            ;;
        vote-types)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('SELECT vote_type_id, COUNT(*) FROM blog_analysis.votes GROUP BY vote_type_id ORDER BY 2 DESC LIMIT 10').fetchall()
print('Top 10 vote types:')
for vtype, count in result:
    print(f'  Type {vtype}: {count:,}')
conn.close()
"
            ;;
        outliers-by-count)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('SELECT year, week_number, vote_count FROM blog_analysis.outlier_weeks ORDER BY vote_count DESC LIMIT 10').fetchall()
print('Top 10 outlier weeks by vote count:')
print(f'{\"Year\":<6} {\"Week\":<6} {\"Votes\":<12}')
print('-' * 24)
for year, week, votes in result:
    print(f'{year:<6} {week:<6} {votes:<12,}')
conn.close()
"
            ;;
        outliers-by-year)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('SELECT year, week_number, vote_count FROM blog_analysis.outlier_weeks ORDER BY year, week_number LIMIT 20').fetchall()
print('First 20 outlier weeks (chronological):')
print(f'{\"Year\":<6} {\"Week\":<6} {\"Votes\":<12}')
print('-' * 24)
for year, week, votes in result:
    print(f'{year:<6} {week:<6} {votes:<12,}')
conn.close()
"
            ;;
        weekly-stats)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('''
WITH weekly_votes AS (
    SELECT YEAR(creation_date) AS year, WEEK(creation_date) AS week, COUNT(*) AS votes
    FROM blog_analysis.votes
    GROUP BY YEAR(creation_date), WEEK(creation_date)
)
SELECT 
    COUNT(*) as total_weeks,
    MIN(votes) as min_votes,
    MAX(votes) as max_votes,
    CAST(AVG(votes) AS INTEGER) as avg_votes,
    CAST(STDDEV(votes) AS DECIMAL(10,2)) as stddev
FROM weekly_votes
''').fetchall()[0]
print('Weekly vote statistics:')
print(f'  Total weeks:      {result[0]}')
print(f'  Min votes/week:   {result[1]}')
print(f'  Max votes/week:   {result[2]}')
print(f'  Average/week:     {result[3]}')
print(f'  Std deviation:    {result[4]}')
conn.close()
"
            ;;
        posts-activity)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('SELECT post_id, COUNT(*) as votes FROM blog_analysis.votes GROUP BY post_id ORDER BY votes DESC LIMIT 10').fetchall()
print('Top 10 most active posts:')
print(f'{\"Post ID\":<10} {\"Votes\":<10}')
print('-' * 20)
for post_id, votes in result:
    print(f'{post_id:<10} {votes:<10,}')
conn.close()
"
            ;;
        vote-distribution)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
total = conn.execute('SELECT COUNT(*) FROM blog_analysis.votes').fetchall()[0][0]
result = conn.execute('SELECT vote_type_id, COUNT(*) FROM blog_analysis.votes GROUP BY vote_type_id ORDER BY 2 DESC').fetchall()
print('Vote type distribution:')
print(f'{\"Type\":<6} {\"Count\":<12} {\"Percentage\":<12}')
print('-' * 30)
for vtype, count in result:
    pct = count / total * 100
    print(f'{vtype:<6} {count:<12,} {pct:>6.1f}%')
conn.close()
"
            ;;
        monthly-trends)
            docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('''
SELECT 
    YEAR(creation_date) as year,
    MONTH(creation_date) as month,
    COUNT(*) as votes
FROM blog_analysis.votes
GROUP BY YEAR(creation_date), MONTH(creation_date)
ORDER BY year, month
LIMIT 24
''').fetchall()
print('Monthly vote trends (first 24 months):')
print(f'{\"Year\":<6} {\"Month\":<6} {\"Votes\":<10}')
print('-' * 22)
for year, month, votes in result:
    print(f'{year:<6} {month:<6} {votes:<10,}')
conn.close()
"
            ;;
        *)
            echo "Unknown query: $script_name"
            show_usage
            ;;
    esac
}

if [ $# -eq 0 ]; then
    show_usage
fi

run_query "$1"
