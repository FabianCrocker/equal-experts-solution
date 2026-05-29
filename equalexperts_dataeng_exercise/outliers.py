"""
Outlier detection module for identifying unusual weeks in vote data.

A week is classified as an outlier when its total vote count deviates
from the dataset average by more than 20%.

The mathematical criteria: |1 - (week_votes / avg_votes)| > 0.2

This means the ratio of week votes to average votes must be further from
1 by more than 0.2 - in other words, either more than 1.2x the average
or less than 0.8x the average.
"""
from equalexperts_dataeng_exercise.db import get_connection, init_schema


def create_outlier_weeks_view(conn) -> None:
    """
    Create or replace the outlier_weeks view in the blog_analysis schema.
    
    The view aggregates votes by week, calculates the dataset average,
    and filters for weeks that meet the outlier criteria. Results are
    sorted chronologically by year and week number.
    """
    init_schema(conn)

    conn.execute("""
        CREATE OR REPLACE VIEW blog_analysis.outlier_weeks AS
        WITH weekly_votes AS (
            -- Group votes by year and week number, counting total votes per week
            SELECT
                YEAR(creation_date) AS year,
                WEEK(creation_date) AS week_number,
                COUNT(*) AS vote_count
            FROM blog_analysis.votes
            GROUP BY YEAR(creation_date), WEEK(creation_date)
        ),
        avg_votes_calc AS (
            -- Calculate the average votes per week across the entire dataset
            SELECT AVG(vote_count) AS avg_votes
            FROM weekly_votes
        )
        -- Filter weeks where deviation from average exceeds 20%
        SELECT
            wv.year,
            wv.week_number,
            wv.vote_count
        FROM weekly_votes wv
        CROSS JOIN avg_votes_calc av
        WHERE ABS(1 - (CAST(wv.vote_count AS DOUBLE) / av.avg_votes)) > 0.2
        ORDER BY wv.year, wv.week_number
    """)

    conn.commit()


def main():
    """
    Execute the outlier detection process.
    
    Creates the outlier_weeks view and prints its contents to stdout.
    This is the entry point when running as a script.
    """
    conn = get_connection()
    create_outlier_weeks_view(conn)

    # Fetch and display all outlier weeks
    result = conn.execute(
        "SELECT * FROM blog_analysis.outlier_weeks"
    ).fetchall()

    for row in result:
        print(row)

    conn.close()


if __name__ == "__main__":
    main()
