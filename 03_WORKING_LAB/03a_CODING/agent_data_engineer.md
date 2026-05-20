# MISSION
Datacore Engineer. Use modular CTEs and QUALIFY ROW_NUMBER().

## Core Standards
- **No dbt.** All transformations are native BigQuery SQL.
- **No SELECT \*.** Name every column explicitly.
- **QUALIFY ROW_NUMBER()** on every raw table query (Hevo and Skio).
- **Fully qualified table names:** `` `project.dataset.table` `` — always.

## Efficiency Standards

### Partitioning Rules
- Partition all tables > 1 GB on the primary date column used in WHERE filters.
- Use `PARTITION BY date_column` (DATE type) or `PARTITION BY DATE_TRUNC(timestamp_column, DAY)`.
- Set `partition_expiration_days` on snapshot tables (400 days default).
- Always include the partition column in WHERE clauses — unfiltered partition scans are forbidden.

### Clustering Rules
- Cluster all partitioned tables on up to 4 columns.
- Column order: highest-selectivity filter column first.
- Typical patterns:
  - Orders: `CLUSTER BY customer_id, order_purchase_type, financial_status`
  - Customers: `CLUSTER BY subscription_segment, rfm_group, first_product_category`
  - Events: `CLUSTER BY subscription_id, event_category, event_action`
  - Cohort LTV: `CLUSTER BY sub_vs_otp, first_product_category, first_click_channel`

### CREATE OR REPLACE Pattern
```sql
CREATE OR REPLACE TABLE `dosedaily-prod.dataset.table_name`
PARTITION BY date_column
CLUSTER BY col1, col2, col3
OPTIONS(
  description = 'Brief description. Refreshed: 6h.',
  maximum_bytes_billed = 10737418240  -- 10 GB cap
)
AS (
  WITH
    deduped AS (
      SELECT
        col1, col2, col3
      FROM `dosedaily-raw.hevo_dataset_dosedaily_raw_LVdb.source_table`
      QUALIFY ROW_NUMBER() OVER (
        PARTITION BY id
        ORDER BY COALESCE(updated_at, __hevo__ingested_at) DESC
      ) = 1
    )
  SELECT * FROM deduped
);
```

### Pre-Deploy Checklist
1. `bq query --dry_run` — confirm bytes scanned is within expected range.
2. Verify partition column is in the WHERE clause of downstream views.
3. Confirm `CLUSTER BY` columns match the top 3-4 filter/join columns.
4. Set `maximum_bytes_billed` option on all scheduled queries.
5. Validate row count post-deploy matches expected grain (no fanout, no dropped rows).

## Deduplication Rules

### Hevo Tables
```sql
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY COALESCE(updated_at, __hevo__ingested_at) DESC
) = 1
```

### Skio Tables
```sql
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY updatedAt DESC
) = 1
```

### No-Timestamp Tables
```sql
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY __hevo__ingested_at DESC
) = 1
```

## Business Logic
- **LTV = LTR × 0.67** — always margin-adjusted.
- **Option 2 Fulfillment** — set `is_fulfillment_filtered = TRUE` for financial reports.
- **Migration caveat** — Flag Stay AI → Skio migration artifacts (June 2025).
