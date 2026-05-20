# Project Brief: Operation Datacore HQ

## 1. Objective

Establish an agent-native workspace to migrate Dose Daily from legacy dbt/Looker logic to a native BigQuery "Datacore" environment. All transformation logic lives in BigQuery SQL — scheduled queries, views, and materialized tables — with no external orchestration dependency.

## 2. Core Constraints

- **The 67% Rule:** LTV must always reflect Gross Profit, not Revenue. `LTV = LTR × 0.67`. Every downstream report, dashboard, and cohort analysis must use margin-adjusted values.
- **Option 2 Standard:** Financial reports must filter for Option 2 fulfillment status to ensure accurate COGS and margin calculations. Tables with `is_fulfillment_filtered` must be set to `TRUE` for production reporting.
- **Migration Isolation:** Logic must account for the June 2025 Stay AI → Skio data migration. Subscription metrics before this date may contain artificial spikes from platform re-creation of subscription records. Flag or filter accordingly.

## 3. Why Datacore (Why Not dbt)

| Dimension | dbt (Legacy) | Datacore (GBQ Native) |
|-----------|-------------|----------------------|
| Orchestration | dbt Cloud scheduler + git deploy | BigQuery scheduled queries + Dataform |
| Transformation | Jinja-templated SQL in repo | Pure SQL with modular CTEs |
| Cost model | Per-seat dbt Cloud license + compute | BQ on-demand / flat-rate slots only |
| Debugging | dbt logs → Cloud → BQ (3 hops) | BQ console direct (1 hop) |
| Agent compatibility | Requires repo context, Jinja parsing | Agents read/write SQL directly |
| Dependency tracking | `ref()` / `source()` macros | `INFORMATION_SCHEMA` + explicit FQN references |
| Testing | dbt tests (schema.yml) | Dataform assertions / BQ `ASSERT` statements |

**Decision:** dbt is deprecated. No new dbt models. Existing dbt logic is migrated to Datacore as native BQ scheduled queries or Dataform workflows. Legacy dbt artifacts in `staging` and `intermediate` datasets may still exist but are not maintained.

## 4. Architecture Summary

### 4a. Data Flow

```
Source Systems                Raw Layer                    Production Layer
─────────────               ─────────                    ────────────────
Shopify ──→ Hevo ──→  dosedaily-raw.hevo_*         ──→  dosedaily-prod.fct_orders
Skio    ──→ API  ──→  dosedaily-raw.skio_*         ──→  dosedaily-prod.fct_subscriptions
ShipStation ──→────→  dosedaily-raw.shipstation_*   ──→  dosedaily-prod.fct_fulfillments
Klaviyo ──→ Hevo ──→  dosedaily-raw.klaviyo         ──→  dosedaily-prod.fct_email
Meta Ads ──→ Hevo──→  dosedaily-raw.meta_ads        ──→  dosedaily-prod.fct_marketing
Amazon  ──→ API  ──→  dosedaily-raw.amazon_*        ──→  dosedaily-prod.fct_amz
QuickBooks ──→───→    dosedaily-raw.quickbooks       ──→  dosedaily-prod.fct_finance
Gorgias ──→ Hevo ──→  dosedaily-raw.gorgias         ──→  dosedaily-prod.fct_cx
GA4     ──→ Native──→ dosedaily-raw.analytics_*     ──→  dosedaily-prod.analytics

                      Staging / Intermediate          ──→  dosedaily-prod.marts.*
                      dosedaily-prod.staging               (dim_customer, dim_date,
                      dosedaily-prod.intermediate            fct_subscription_events,
                                                             fct_unified_cancellations)
```

### 4b. GCP Projects

| Project | Purpose | Auth |
|---------|---------|------|
| `dosedaily-raw` | Ingestion landing zone. Hevo, Skio, third-party connectors write here. | Service account: `mcp-bigquery-cross@dosedaily-raw.iam.gserviceaccount.com` |
| `dosedaily-prod` | Transformation and serving. All production tables, marts, and views. | Same service account (cross-project read) |

## 5. Migration Scope: dbt → Datacore

### 5a. What Has Been Migrated

| Domain | Legacy (dbt) | Datacore (Current) | Status |
|--------|-------------|-------------------|--------|
| Orders | dbt model `stg_orders` → `fct_orders` | `dosedaily-prod.fct_orders.orders` + `order_line_items` | ✅ Live |
| Customers | dbt model `dim_customers` | `dosedaily-prod.dim_customers.customers` + `marts.dim_customer` | ✅ Live |
| Subscriptions | dbt model `fct_subscriptions` | `dosedaily-prod.fct_subscriptions.*` (event log, cancel events, waterfall) | ✅ Live |
| Cohort LTV | dbt model `fct_ltv` | `dosedaily-prod.fct_cohort_ltv.*` (DTC daily/monthly, AMZ daily/monthly) | ✅ Live |
| Fulfillments | dbt model `fct_shipments` | `dosedaily-prod.fct_fulfillments.v_shipments` | ✅ Live |
| Refunds | dbt model `fct_refunds` | `dosedaily-prod.fct_refunds.dtc_order_refunds` | ✅ Live |
| RFM | dbt model `rfm_segments` | `dosedaily-prod.fct_customer.v_rfm_*` | ✅ Live |
| Attribution | dbt model `customer_attribution` | `dosedaily-prod.fct_customer.v_customer_attribution` | ✅ Live |
| Date Spine | dbt `dim_date` | `dosedaily-prod.marts.dim_date` | ✅ Live |

### 5b. What Still Needs Migration / Buildout

| Domain | Current State | Target | Priority |
|--------|-------------|--------|----------|
| Marketing Spend | `fct_marketing` exists but schema not fully documented | Unified spend table with Meta + Amazon + Google dimensions | High |
| Email Performance | `fct_email` / `dim_email` exist but sparse | Full Klaviyo event-level facts | Medium |
| Inventory | `fct_inventory` exists but schema not documented | Daily inventory snapshots with reorder triggers | Medium |
| Finance / P&L | `fct_finance` exists, QuickBooks raw available | Automated P&L with Option 2 COGS | High |
| Retail / SPINS | `fct_retail` + `spins` datasets exist | Retail velocity reporting | Low |
| CX / Gorgias | `fct_cx` exists but schema not documented | Ticket-level facts with resolution metrics | Low |
| CDP Sync | `dim_customers.customer_cdp` exists | Full RudderStack profile sync to Klaviyo/Meta | Medium |
| Survey Data | `fct_surveys` exists | Unified Fairing + Typeform response table | Low |

### 5c. Migration Rules

1. **No Jinja.** All logic is pure BigQuery SQL.
2. **Modular CTEs.** Each transformation step is a named CTE. No nested subqueries deeper than 2 levels.
3. **QUALIFY ROW_NUMBER().** Every query touching raw append-only tables must deduplicate.
4. **Explicit FQN.** Always use `` `project.dataset.table` `` — never rely on default project.
5. **No SELECT \*.** Name every column. This is both a performance rule (slot/byte optimization) and an auditability rule.
6. **Idempotent writes.** Use `CREATE OR REPLACE TABLE/VIEW` or `MERGE` with deterministic keys. No blind `INSERT`.
7. **Timestamp discipline.** All timestamps stored in UTC. Display-layer converts to PST. Production tables use `_pst` suffix for pre-converted columns.
8. **Partition all tables > 1 GB.** Use `PARTITION BY` on the primary date/timestamp column used in `WHERE` filters.
9. **Cluster all partitioned tables.** Add `CLUSTER BY` on up to 4 columns used in `WHERE`, `JOIN`, `GROUP BY` — highest-selectivity column first.
10. **Dry-run before deploy.** All new scheduled queries must be validated with `bq query --dry_run` to confirm bytes scanned before production deployment.
11. **Set `maximum_bytes_billed`.** Every scheduled query must include a byte cap via `OPTIONS(maximum_bytes_billed=N)` to prevent runaway costs.

## 6. SQL Standards

### 6a. CTE Pattern (Required)

```sql
WITH
  deduped_orders AS (
    SELECT
      id AS order_id,
      customer_id,
      email,
      created_at,
      updated_at,
      total_price,
      financial_status
    FROM `dosedaily-raw.hevo_dataset_dosedaily_raw_LVdb.orders`
    QUALIFY ROW_NUMBER() OVER (
      PARTITION BY id
      ORDER BY COALESCE(updated_at, __hevo__ingested_at) DESC
    ) = 1
  ),

  enriched AS (
    SELECT
      o.order_id,
      o.customer_id,
      c.email,
      c.first_name,
      o.total_price,
      o.total_price * 0.67 AS gross_profit
    FROM deduped_orders o
    LEFT JOIN `dosedaily-prod.dim_customers.customers` c
      ON o.customer_id = c.customer_id
  )

SELECT * FROM enriched
```

### 6b. Naming Conventions

| Object | Convention | Example |
|--------|-----------|---------|
| Fact table | `fct_` prefix or dataset-level `fct_*` | `fct_orders.orders` |
| Dimension table | `dim_` prefix or dataset-level `dim_*` | `dim_customers.customers` |
| View | `v_` prefix | `v_customer_attribution` |
| Staging | `stg_` prefix in `staging` dataset | `staging.stg_skio_orders` |
| Intermediate | No prefix, lives in `intermediate` dataset | `intermediate.int_order_enriched` |
| Snapshot | `_snapshot` suffix | `fct_daily_skio_subscriptions` |
| Deprecated | `_deprecated` suffix, do not delete | `rebill_eligible_customers_deprecated` |

## 7. Success Metrics

### Stage 1 — Foundation (Complete)
- [x] Full folder structure (00–05) populated with functional markdown agents.
- [x] Data Engineer maps `dosedaily_raw` and `dosedaily_prod` schemas → `architecture.md`.
- [x] Business context ground truth established (`business_context.md`).

### Stage 2 — Core Analytics
- [ ] First sustainability audit: CAC vs. 67% Margin LTV by cohort and channel.
- [ ] Automated daily P&L with Option 2 COGS from `fct_finance`.
- [ ] Unified marketing spend table across Meta, Amazon, Google.
- [ ] Subscription waterfall validated against Skio dashboard (< 2% variance).

### Stage 3 — Intelligence Layer
- [ ] Predictive churn model using `rfm_score` + `subscription_segment` + `tenure_days`.
- [ ] Real-time CDP sync: `customer_cdp` → RudderStack → Klaviyo segments.
- [ ] Automated cohort LTV alerts: flag cohorts falling below 67% margin threshold at M3.
- [ ] Agent-driven anomaly detection on `v_skio_daily_event_waterfall` metrics.

## 8. Team & Ownership

| Role | Responsibility |
|------|---------------|
| Head of Data | Architecture decisions, business logic validation, agent oversight |
| Data Engineer Agent | Schema mapping, SQL development, dedup enforcement, Datacore migrations |
| Datacore Audit Agent | Performance optimization (slot/byte usage), `SELECT *` enforcement, partition/cluster auditing, query cost monitoring |
| Business Agents | Domain-specific analysis (retention, growth, finance, marketing) consuming mart tables |

## 9. BigQuery Efficiency Targets

### 9a. Current State (Baseline)

| Metric | Current | Target |
|--------|---------|--------|
| Partitioned prod tables (> 1 GB) | 1 of 11 (9%) | 11 of 11 (100%) |
| Clustered prod tables (> 1 GB) | 1 of 11 (9%) | 11 of 11 (100%) |
| Raw layer total storage | ~190 GB | Monitor — Hevo append bloat is expected |
| Prod layer total storage | ~22 GB | < 18 GB after dedup consolidation |
| `SELECT *` queries in job history | Unknown | 0 (enforced by audit agent) |
| Queries without partition filter | Unknown | 0 on partitioned tables |

### 9b. Priority Optimization Backlog

| Priority | Table | Size | Action | Est. Scan Reduction |
|----------|-------|------|--------|-------------------|
| P0 | `marts.fct_daily_skio_subscriptions` | 4.5 GB / 74M rows | Partition by `snapshot_date`, cluster by `subscription_status, product_category` | ~90% (most queries filter by date range) |
| P0 | `fct_orders.orders` | 2.7 GB / 4.4M rows | Partition by `date`, cluster by `customer_id, order_purchase_type` — then deprecate `orders_opt` | ~80% + eliminate 3.1 GB redundancy |
| P0 | `fct_orders.order_line_items` | 3.6 GB / 4.9M rows | Partition by `date`, cluster by `customer_id, product_category` | ~80% |
| P1 | `dim_customers.customers` | 1.7 GB / 2.4M rows | Cluster by `subscription_segment, rfm_group, first_product_category` (no partition — full table often needed) | ~40% on filtered queries |
| P1 | `fct_cohort_ltv.dtc_customer_ltv_w_variables` | 3.6 GB / 14M rows | Partition by `cohort_month`, cluster by `sub_vs_otp, first_product_category` | ~85% |
| P1 | `marts.dim_customer` | 1.0 GB / 2.1M rows | Cluster by `subscription_segment, rfm_group, has_active_subscription` | ~40% |
| P2 | `marts.fct_subscription_events` | 682 MB / 3.5M rows | Partition by `event_date`, cluster by `event_category, event_action` | ~75% |
| P2 | `fct_cohort_ltv.dtc_customer_ltv_daily` | 662 MB / 4M rows | Partition by `cohort_month`, cluster by `sub_vs_otp, first_product_category` | ~85% |

### 9c. Cost Guardrails

```sql
-- Template: All scheduled queries must include this option
OPTIONS(
  maximum_bytes_billed = 10737418240  -- 10 GB cap
)

-- For smaller tables (< 1 GB source)
OPTIONS(
  maximum_bytes_billed = 2147483648   -- 2 GB cap
)
```

### 9d. Monitoring Queries

```sql
-- Top 20 most expensive queries in last 7 days
SELECT
  user_email,
  job_id,
  ROUND(total_bytes_processed / POW(1024,3), 2) AS gb_scanned,
  ROUND(total_bytes_billed / POW(1024,3), 2) AS gb_billed,
  ROUND((total_bytes_billed / POW(1024,4)) * 6.25, 4) AS est_cost_usd,
  TIMESTAMP_DIFF(end_time, start_time, SECOND) AS runtime_sec,
  SUBSTR(query, 1, 200) AS query_preview
FROM `region-us.INFORMATION_SCHEMA.JOBS`
WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
  AND job_type = 'QUERY'
  AND state = 'DONE'
  AND error_result IS NULL
ORDER BY total_bytes_billed DESC
LIMIT 20;

-- Detect SELECT * usage
SELECT
  job_id,
  user_email,
  ROUND(total_bytes_billed / POW(1024,3), 2) AS gb_billed,
  SUBSTR(query, 1, 300) AS query_preview
FROM `region-us.INFORMATION_SCHEMA.JOBS`
WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
  AND query LIKE '%SELECT *%'
  AND job_type = 'QUERY'
ORDER BY total_bytes_billed DESC
LIMIT 20;

-- Unpartitioned tables over 1 GB
SELECT
  table_schema,
  table_name,
  ROUND(total_logical_bytes / POW(1024,3), 2) AS gb,
  total_rows
FROM `region-us.INFORMATION_SCHEMA.TABLE_STORAGE`
WHERE total_logical_bytes > POW(1024,3)
  AND table_name NOT LIKE 'v_%'
ORDER BY total_logical_bytes DESC;
```
