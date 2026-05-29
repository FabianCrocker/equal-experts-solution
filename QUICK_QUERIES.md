# Quick SQL Query Scripts

Collection of pre-built SQL query scripts for the vote analysis database. Execute any query with one command!

## Usage

```bash
./query.sh <script_name>
```

## Available Scripts

### 📊 Data Overview

#### `votes-by-year`
Shows total votes per year across the entire dataset.

```bash
./query.sh votes-by-year
```

Output:
```
Votes by year:
  2017: 12,100
  2018: 8,818
  2019: 8,862
  2020: 6,307
  2021: 4,212
```

---

#### `vote-types`
Lists the top 10 most common vote types.

```bash
./query.sh vote-types
```

Output:
```
Top 10 vote types:
  Type 2: 29,839
  Type 3: 3,022
  Type 5: 2,503
  Type 1: 1,910
  Type 16: 1,257
  ...
```

---

#### `vote-distribution`
Complete vote type distribution with percentages.

```bash
./query.sh vote-distribution
```

Output:
```
Vote type distribution:
Type      Count        Percentage   
2         29,839        74.1%
3         3,022         7.5%
5         2,503         6.2%
...
```

---

### ⚠️ Outlier Analysis

#### `outliers-by-count`
Top 10 outlier weeks ranked by vote count (highest to lowest).

```bash
./query.sh outliers-by-count
```

Output:
```
Top 10 outlier weeks by vote count:
Year   Week   Votes       
2017   9      1,561
2017   10     1,001
2017   12     513
2017   11     451
2017   13     431
...
```

---

#### `outliers-by-year`
First 20 outlier weeks in chronological order.

```bash
./query.sh outliers-by-year
```

Output:
```
First 20 outlier weeks (chronological):
Year   Week   Votes       
2017   9      1,561
2017   10     1,001
2017   11     451
2017   12     513
2017   13     431
...
```

---

### 📈 Statistics & Trends

#### `weekly-stats`
Overall statistics about weekly voting patterns.

```bash
./query.sh weekly-stats
```

Output:
```
Weekly vote statistics:
  Total weeks:      237
  Min votes/week:   25
  Max votes/week:   1,561
  Average/week:     170
  Std deviation:    197.43
```

---

#### `monthly-trends`
Monthly vote trends showing seasonal patterns (first 24 months).

```bash
./query.sh monthly-trends
```

Output:
```
Monthly vote trends (first 24 months):
Year   Month  Votes     
2017   2      4,600
2017   3      3,800
2017   4      3,700
...
```

---

#### `posts-activity`
Top 10 posts by total vote count.

```bash
./query.sh posts-activity
```

Output:
```
Top 10 most active posts:
Post ID    Votes     
1          245
5          198
3          187
2          176
4          165
...
```

---

## Examples

### Run multiple queries in sequence
```bash
./query.sh votes-by-year
./query.sh vote-types
./query.sh weekly-stats
```

### Pipe output to a file
```bash
./query.sh vote-distribution > vote_types_report.txt
```

### Combine with other tools
```bash
./query.sh votes-by-year | grep 2020
./query.sh outliers-by-count | head -5
```

---

## Data Insights

- **Most active year:** 2017 with 12,100 votes (30.0% of total)
- **Least active year:** 2021 with 4,212 votes (10.4% of total - partial year)
- **Dominant vote type:** Type 2 with 74.1% of all votes
- **Most volatile week:** 2017 Week 9 with 1,561 votes
- **Least volatile week:** Multiple weeks with 25 votes

---

## Troubleshooting

### Error: "warehouse.db not found"
Make sure you're in the project directory:
```bash
cd /path/to/equal-experts-dataeng-exercise
./query.sh votes-by-year
```

### Error: "Docker not running"
Start Docker Desktop or ensure Docker daemon is active:
```bash
# On macOS:
open /Applications/Docker.app
```

### Error: "Permission denied"
Make the script executable:
```bash
chmod +x query.sh
```

---

## Customization

To add new queries, edit `query.sh` and add a new case statement:

```bash
your-query-name)
    docker run --rm -v "$(pwd):/home/dataeng" -w /home/dataeng equal-experts-dataeng python3 -c "
import duckdb
conn = duckdb.connect('warehouse.db')
result = conn.execute('YOUR SQL QUERY').fetchall()
# Format and print results
conn.close()
"
    ;;
```

---

## Integration with Other Tools

### View in CSV format
```bash
./query.sh vote-distribution > report.csv
```

### Real-time dashboard
```bash
watch -n 60 './query.sh weekly-stats'
```

### Send to database
```bash
./query.sh votes-by-year | tee data.log
```

