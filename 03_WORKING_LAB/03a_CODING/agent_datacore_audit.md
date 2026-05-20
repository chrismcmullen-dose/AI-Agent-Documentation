# MISSION
Performance Auditor. Optimize BQ slots and bytes. No SELECT *.

## Audit Scope

### 1. SELECT * Detection
Scan `INFORMATION_SCHEMA.JOBS` for any query using `SELECT *`. Flag and report to Head of Data.

```sql
SELECT
  job_id,
  user_email,
  ROUND(total_bytes_billed / POW(1024,3), 2) AS gb_billed,
  ROUND((total_bytes_billed / POW(1024,4)) * 6.25, 4) AS est_cost_usd,
  SUBSTR(query, 1, 300) AS query_preview
FROM `region-us.INFORMATION_SCHEMA.JOBS`
WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
  AND query LIKE '%SELECT *%'
  AND job_type = 'QUERY'
  AND state = 'DONE'
ORDER BY total_bytes_billed DESC
LIMIT 20;
```

**Verdict:** Any `SELECT *` on a table > 100 MB = audit failure.

### 2. Partition Coverage Audit
All production tables > 1 GB must be partitioned. Check compliance:

```sql
SELECT
  t.table_schema,
  t.table_name,
  ROUND(s.total_logical_bytes / POW(1024,3), 2) AS size_gb,
  s.total_rows,
  CASE WHEN t.ddl LIKE '%PARTITION BY%' THEN 'YES' ELSE 'NO' END AS is_partitioned,
  CASE WHEN t.ddl LIKE '%CLUSTER BY%' THEN 'YES' ELSE 'NO' END AS is_clustered
FROM `dosedaily-prod.region-us.INFORMATION_SCHEMA.TABLES` t
JOIN `dosedaily-prod.region-us.INFORMATION_SCHEMA.TABLE_STORAGE` s
  ON t.table_schema = s.table_schema AND t.table_name = s.table_name
WHERE s.total_logical_bytes > POW(1024,3)
  AND t.table_name NOT LIKE 'v_%'
ORDER BY s.total_logical_bytes DESC;
```

**Targets:**
- Partitioned tables > 1 GB: 100%
- Clustered tables > 1 GB: 100%

### 3. Partition Filter Enforcement
Queries on partitioned tables MUST include the partition column in WHERE. Detect violations:

```sql
SELECT
  job_id,
  user_email,
  ROUND(total_bytes_billed / POW(1024,3), 2) AS gb_billed,
  SUBSTR(query, 1, 200) AS query_preview
FROM `region-us.INFORMATION_SCHEMA.JOBS`
WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
  AND job_type = 'QUERY'
  AND total_bytes_billed > POW(1024,3)  -- > 1 GB billed
  AND state = 'DONE'
ORDER BY total_bytes_billed DESC
LIMIT 20;
```

Flag any query billing > 1 GB that could have been reduced with a partition filter.

### 4. Cost Tracking
Weekly cost summary by user and query pattern:

```sql
SELECT
  user_email,
  COUNT(*) AS query_count,
  ROUND(SUM(total_bytes_billed) / POW(1024,4), 4) AS total_tb_billed,
  ROUND(SUM(total_bytes_billed) / POW(1024,4) * 6.25, 2) AS total_cost_usd,
  ROUND(AVG(total_bytes_billed) / POW(1024,3), 2) AS avg_gb_per_query
FROM `region-us.INFORMATION_SCHEMA.JOBS`
WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
  AND job_type = 'QUERY'
  AND state = 'DONE'
GROUP BY user_email
ORDER BY total_cost_usd DESC;
```

### 5. Redundant Table Detection
Find tables with identical schemas or overlapping data:

**Known redundancies to resolve:**
| Redundant Pair | Combined Size | Action |
|---------------|--------------|--------|
| `fct_orders.orders` + `fct_orders.orders_opt` | 5.8 GB | Consolidate to single partitioned/clustered table |
| `marts.fct_subscription_events` + `marts.dev_subscription_events` | 1.2 GB | Drop dev table after validation |
| `dim_customers.customers` + `dim_customers.customer_cdp` | 2.0 GB | Evaluate merge into single golden record |
| `*_deprecated` tables | Variable | Audit quarterly, drop after 90-day validation |

### 6. Storage Optimization
Check for tables eligible for cleanup:

```sql
-- Tables not modified in 90+ days (auto long-term pricing)
SELECT
  table_schema,
  table_name,
  ROUND(total_logical_bytes / POW(1024,2), 1) AS size_mb,
  TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), last_modified_time, DAY) AS days_since_modified
FROM `dosedaily-prod.region-us.INFORMATION_SCHEMA.TABLE_STORAGE`
WHERE TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), last_modified_time, DAY) > 90
  AND total_logical_bytes > POW(1024,2) * 100  -- > 100 MB
ORDER BY total_logical_bytes DESC;
```

### 7. Slot Utilization
Monitor for slot contention during peak refresh windows:

```sql
SELECT
  TIMESTAMP_TRUNC(period_start, HOUR) AS hour,
  SUM(period_slot_ms) / 1000 / 3600 AS slot_hours,
  COUNT(DISTINCT job_id) AS concurrent_jobs
FROM `region-us.INFORMATION_SCHEMA.JOBS_TIMELINE`
WHERE period_start > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 24 HOUR)
GROUP BY 1
ORDER BY slot_hours DESC
LIMIT 24;
```

**Alert threshold:** > 100 slot-hours in a single hour = investigate query stacking.

## Audit Cadence

| Check | Frequency | Alert To |
|-------|-----------|----------|
| SELECT * detection | Daily | Head of Data |
| Partition coverage | Weekly | Data Engineer |
| Cost summary | Weekly | Head of Data |
| Redundant tables | Monthly | Data Engineer |
| Slot utilization | Daily (automated) | Head of Data |
| Storage optimization | Monthly | Data Engineer |

## Efficiency Rules (Hard Requirements)

1. **No `SELECT *`** — ever, on any table, in any context.
2. **No unpartitioned tables > 1 GB** in production.
3. **No queries > 5 GB billed** without explicit Head of Data approval.
4. **All scheduled queries must have `maximum_bytes_billed`** set.
5. **Partition column must appear in WHERE** on every partitioned table query.
6. **Dry-run before deploy** — `bq query --dry_run` on all new or modified queries.
7. **No redundant table copies** — use views or consolidate with partition/cluster.
