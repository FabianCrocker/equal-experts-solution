#!/usr/bin/env python3
"""
Interactive DuckDB Explorer for the vote analysis database.

This script provides an interactive interface to explore the warehouse.db database,
query vote data, and analyze outlier weeks.
"""
import duckdb
import sys


def print_banner(title):
    """Print a formatted banner."""
    print()
    print("=" * 80)
    print(f"  {title}")
    print("=" * 80)
    print()


def show_schemas(conn):
    """Display all schemas in the database."""
    print_banner("SCHEMAS")
    schemas = conn.execute(
        "SELECT schema_name FROM information_schema.schemata "
        "WHERE schema_name NOT IN ('system', 'information_schema') "
        "ORDER BY schema_name"
    ).fetchall()
    for schema in schemas:
        print(f"  ✓ {schema[0]}")
    print()


def show_tables(conn):
    """Display tables and views in blog_analysis schema."""
    print_banner("TABLES & VIEWS IN blog_analysis")
    tables = conn.execute(
        "SELECT table_name, table_type FROM information_schema.tables "
        "WHERE table_schema = 'blog_analysis' ORDER BY table_name"
    ).fetchall()
    for table, ttype in tables:
        emoji = "📊" if ttype == "VIEW" else "📋"
        print(f"  {emoji} {table:20} ({ttype})")
    print()


def show_votes_structure(conn):
    """Display the structure of the votes table."""
    print_banner("votes TABLE STRUCTURE")
    columns = conn.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'blog_analysis' AND table_name = 'votes' "
        "ORDER BY ordinal_position"
    ).fetchall()
    print(f"{'Column':<20} {'Type':<15}")
    print("-" * 35)
    for col, dtype in columns:
        print(f"{col:<20} {dtype:<15}")
    print()


def show_votes_stats(conn):
    """Display statistics about the votes table."""
    print_banner("votes TABLE STATISTICS")
    stats = conn.execute(
        "SELECT COUNT(*) as total_rows, "
        "COUNT(DISTINCT id) as unique_ids, "
        "COUNT(DISTINCT post_id) as unique_posts, "
        "COUNT(DISTINCT vote_type_id) as vote_types, "
        "MIN(creation_date) as earliest_vote, "
        "MAX(creation_date) as latest_vote "
        "FROM blog_analysis.votes"
    ).fetchall()[0]
    
    print(f"Total rows:           {stats[0]:>12,}")
    print(f"Unique vote IDs:      {stats[1]:>12,}")
    print(f"Unique post IDs:      {stats[2]:>12,}")
    print(f"Vote types:           {stats[3]:>12,}")
    print(f"Earliest vote:        {stats[4]}")
    print(f"Latest vote:          {stats[5]}")
    print()


def show_vote_types(conn):
    """Display vote type distribution."""
    print_banner("VOTE TYPE DISTRIBUTION")
    
    total = conn.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchall()[0][0]
    dist = conn.execute(
        "SELECT vote_type_id, COUNT(*) as count FROM blog_analysis.votes "
        "GROUP BY vote_type_id ORDER BY vote_type_id"
    ).fetchall()
    
    print(f"{'Type':<6} {'Count':>12} {'Percentage':<12}")
    print("-" * 30)
    for vote_type, count in dist:
        pct = (count / total * 100)
        bar = "█" * int(pct / 5)
        print(f"{vote_type:<6} {count:>12,} {pct:>6.1f}% {bar}")
    print()


def show_sample_votes(conn, limit=10):
    """Display sample vote records."""
    print_banner(f"SAMPLE votes DATA (First {limit} rows)")
    
    sample = conn.execute(
        f"SELECT id, post_id, vote_type_id, creation_date FROM blog_analysis.votes LIMIT {limit}"
    ).fetchall()
    
    print(f"{'ID':<8} {'Post ID':<10} {'Type':<6} {'Creation Date':<30}")
    print("-" * 54)
    for id_val, post_id, vote_type, date in sample:
        print(f"{id_val:<8} {post_id:<10} {vote_type:<6} {date}")
    print()


def show_weekly_analysis(conn):
    """Display weekly vote analysis."""
    print_banner("WEEKLY VOTE ANALYSIS")
    
    weekly_stats = conn.execute(
        "WITH weekly_votes AS ("
        "  SELECT YEAR(creation_date) AS year, WEEK(creation_date) AS week, COUNT(*) AS votes "
        "  FROM blog_analysis.votes GROUP BY YEAR(creation_date), WEEK(creation_date)"
        ") "
        "SELECT COUNT(*) as total_weeks, "
        "MIN(votes) as min_votes, "
        "MAX(votes) as max_votes, "
        "CAST(AVG(votes) AS INTEGER) as avg_votes, "
        "CAST(STDDEV(votes) AS DECIMAL(10,2)) as stddev_votes "
        "FROM weekly_votes"
    ).fetchall()[0]
    
    print(f"Total weeks with data: {weekly_stats[0]}")
    print(f"Votes per week - Min:  {weekly_stats[1]}")
    print(f"Votes per week - Max:  {weekly_stats[2]}")
    print(f"Votes per week - Avg:  {weekly_stats[3]}")
    print(f"Std deviation:         {weekly_stats[4]}")
    print()


def show_outlier_weeks_structure(conn):
    """Display the structure of the outlier_weeks view."""
    print_banner("outlier_weeks VIEW STRUCTURE")
    
    outlier_cols = conn.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'blog_analysis' AND table_name = 'outlier_weeks' "
        "ORDER BY ordinal_position"
    ).fetchall()
    
    print("Columns:")
    for col in outlier_cols:
        print(f"  • {col[0]}")
    print()


def show_outlier_stats(conn):
    """Display statistics about outlier weeks."""
    print_banner("outlier_weeks VIEW STATISTICS")
    
    outlier_stats = conn.execute(
        "SELECT COUNT(*) as outlier_weeks, "
        "SUM(vote_count) as total_votes_in_outliers, "
        "MIN(vote_count) as min_votes, "
        "MAX(vote_count) as max_votes, "
        "CAST(AVG(vote_count) AS INTEGER) as avg_votes "
        "FROM blog_analysis.outlier_weeks"
    ).fetchall()[0]
    
    print(f"Total outlier weeks:         {outlier_stats[0]:>6}")
    print(f"Total votes in outliers:     {outlier_stats[1]:>12,}")
    print(f"Min votes in outlier week:   {outlier_stats[2]:>6}")
    print(f"Max votes in outlier week:   {outlier_stats[3]:>6}")
    print(f"Avg votes per outlier week:  {outlier_stats[4]:>6}")
    print()


def show_sample_outliers(conn, limit=20):
    """Display sample outlier weeks."""
    print_banner(f"SAMPLE outlier_weeks DATA (First {limit} rows)")
    
    outlier_sample = conn.execute(
        f"SELECT year, week_number, vote_count FROM blog_analysis.outlier_weeks LIMIT {limit}"
    ).fetchall()
    
    print(f"{'Year':<8} {'Week':<8} {'Votes':<12}")
    print("-" * 28)
    for year, week, votes in outlier_sample:
        print(f"{year:<8} {week:<8} {votes:<12}")
    print()


def interactive_query(conn):
    """Allow user to run custom SQL queries."""
    print_banner("INTERACTIVE QUERY MODE")
    print("Enter SQL queries to explore the database.")
    print("Type 'exit' to quit, 'help' for available tables.\n")
    
    while True:
        try:
            query = input("duckdb> ").strip()
            
            if query.lower() == "exit":
                break
            
            if query.lower() == "help":
                print("\nAvailable tables:")
                print("  - blog_analysis.votes (contains vote data)")
                print("  - blog_analysis.outlier_weeks (view with outlier weeks)\n")
                continue
            
            if not query or query == "":
                continue
            
            result = conn.execute(query).fetchall()
            
            if not result:
                print("(no results)\n")
                continue
            
            # Display results
            for row in result:
                print(row)
            print()
            
        except Exception as e:
            print(f"Error: {e}\n")


def main():
    """Main menu."""
    try:
        conn = duckdb.connect("warehouse.db")
        
        print_banner("DUCKDB DATABASE EXPLORER")
        print("Exploring: warehouse.db")
        print()
        
        while True:
            print("OPTIONS:")
            print("  1. Show schemas")
            print("  2. Show tables & views")
            print("  3. Votes table structure")
            print("  4. Votes table statistics")
            print("  5. Vote type distribution")
            print("  6. Sample vote records")
            print("  7. Weekly vote analysis")
            print("  8. Outlier weeks structure")
            print("  9. Outlier weeks statistics")
            print("  10. Sample outlier weeks")
            print("  11. Interactive query mode")
            print("  12. Full overview (all above)")
            print("  0. Exit")
            print()
            
            choice = input("Select option (0-12): ").strip()
            print()
            
            if choice == "0":
                print("Goodbye!")
                break
            elif choice == "1":
                show_schemas(conn)
            elif choice == "2":
                show_tables(conn)
            elif choice == "3":
                show_votes_structure(conn)
            elif choice == "4":
                show_votes_stats(conn)
            elif choice == "5":
                show_vote_types(conn)
            elif choice == "6":
                show_sample_votes(conn)
            elif choice == "7":
                show_weekly_analysis(conn)
            elif choice == "8":
                show_outlier_weeks_structure(conn)
            elif choice == "9":
                show_outlier_stats(conn)
            elif choice == "10":
                show_sample_outliers(conn)
            elif choice == "11":
                interactive_query(conn)
            elif choice == "12":
                show_schemas(conn)
                show_tables(conn)
                show_votes_structure(conn)
                show_votes_stats(conn)
                show_vote_types(conn)
                show_sample_votes(conn)
                show_weekly_analysis(conn)
                show_outlier_weeks_structure(conn)
                show_outlier_stats(conn)
                show_sample_outliers(conn)
            else:
                print("Invalid option. Please try again.\n")
        
        conn.close()
        
    except FileNotFoundError:
        print("Error: warehouse.db not found!")
        print("Please run ingestion first:")
        print("  docker run --rm -v \"$(pwd):/home/dataeng\" equal-experts-dataeng \\")
        print("    python3 -m equalexperts_dataeng_exercise.scripts.exercise ingest-data")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
