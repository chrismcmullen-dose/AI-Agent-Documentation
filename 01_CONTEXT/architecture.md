# Dose Daily — Data Architecture Technical Map

> Generated: 2026-05-13 | Source: BigQuery INFORMATION_SCHEMA live scan
> Standard: Datacore (GBQ) Native | dbt deprecated — do not extend

---

## 1. Environment Overview

| Layer | GCP Project | Purpose |
|-------|------------|---------|
| Raw | `dosedaily-raw` | Hevo ingestion, Skio sync, third-party connectors |
| Production | `dosedaily-prod` | Fact tables, dimension tables, marts, analytics |

Service account: `mcp-bigquery-cross@dosedaily-raw.iam.gserviceaccount.com`
All datasets: US region.

---

## 2. Raw Layer — `dosedaily-raw`

### 2a. Hevo / Shopify (`hevo_dataset_dosedaily_raw_LVdb`)

Core Shopify tables ingested via Hevo. All tables include `__hevo__ingested_at`, `__hevo__loaded_at`, `__hevo__marked_deleted` system columns.

| Table | PK | updated_at / Dedup Timestamp | Row Count Grain |
|-------|----|-----------------------------|-----------------|
| `customers` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per Shopify customer |
| `orders` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per Shopify order |
| `order_line_items` | `id` (INT64) | — (use `__hevo__ingested_at`) | One row per line item |
| `products` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per product |
| `product_variants` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per variant |
| `fulfillments` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per fulfillment |
| `fulfillment_orders` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per fulfillment order |
| `fulfillment_lines` | `id` (INT64) | — (use `__hevo__ingested_at`) | One row per fulfilled line |
| `draft_orders` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per draft |
| `abandoned_checkouts` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per checkout |
| `discount_codes` | `id` (INT64) | `updated_at` (TIMESTAMP) | One row per code |
| `customer_addresses` | `id` (INT64) | — (use `__hevo__ingested_at`) | One row per address |
| `customer_journey_summary` | `order_id` (INT64) | — (use `__hevo__ingested_at`) | One row per order journey |
| `customer_visit` | `id` (INT64) | — (use `__hevo__ingested_at`) | One row per visit touchpoint |
| `balance_transactions` | `id` (INT64) | — (use `__hevo__ingested_at`) | One row per balance txn |
| `disputes` | `id` (INT64) | — (use `__hevo__ingested_at`) | One row per dispute |

**Deduplication Rule (Hevo tables):**
```sql
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY COALESCE(updated_at, __hevo__ingested_at) DESC
) = 1
```

### 2b. Skio Subscriptions (`skio_subscriptions`)

Subscription management platform data. Uses camelCase column naming. No `__hevo__` system columns.

| Table | PK | updated_at / Dedup Timestamp | Row Count Grain |
|-------|----|-----------------------------|-----------------|
| `AnalyticsSubscriptionForCohort` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per subscription for cohort analysis |
| `Order` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per Skio order |
| `OrderLineItem` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per Skio order line |
| `BillingAttempt` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per billing attempt |
| `Product` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per product |
| `ProductVariant` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per variant |
| `PaymentMethod` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per payment method |
| `Address` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per address |
| `CancelFlowV2Session` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per cancel flow session |
| `CancelFlowV3Session` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per cancel flow v3 session |
| `AuditLog` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per audit event |
| `NotificationLog` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per notification |
| `AnalyticsDunningWindow` | `id` (STRING) | — (use `enteredAt`) | One row per dunning window |
| `AnalyticsStateChangeTable` | `id` (STRING) | — (use `startedAt`) | One row per state change |
| `DailyAggregateTable_staging` | composite: `siteId` + `date` | — (use `date`) | One row per site per day |
| `Policy` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per billing/delivery policy |
| `Site` | `id` (STRING) | `updatedAt` (TIMESTAMP) | One row per Skio site config |

**Deduplication Rule (Skio tables):**
```sql
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY updatedAt DESC
) = 1
```

### 2c. Other Raw Datasets

| Dataset | Source | Key Tables / Purpose |
|---------|--------|---------------------|
| `klaviyo` | Hevo | Email/SMS engagement events |
| `meta_ads` | Hevo | Meta advertising spend & performance |
| `amazon_ads` | Hevo | Amazon advertising data |
| `amazon_sp` | Dataplex | Amazon Seller/Vendor reporting |
| `google_analytics` / `analytics_304039106` | GA4 | Web analytics events |
| `shipstation` / `shipstation_raw` | Hevo | Fulfillment & shipping data |
| `gorgias` | Hevo | Customer support tickets |
| `quickbooks` | Hevo | Accounting / P&L data |
| `triple_whale` | Dataplex | Attribution & blended ROAS |
| `prescient` | Dataplex | MMM / media mix modeling |
| `fairing_survey` | Hevo | Post-purchase survey responses |
| `typeform_survey` | Hevo | Typeform survey data |
| `stay_ai` | Hevo | Legacy subscription platform (deprecated) |
| `rudderstack` / `rs_profiles` / `rs_profiles_core` | RudderStack | CDP identity resolution |
| `modus` | Hevo | Telehealth / practitioner data |
| `prosperstack_data` | Hevo | Cancellation flow analytics |
| `telehealth` / `telehealth_zoom_webhook` | Custom | Telehealth session data |
| `spins` | Custom | Retail/SPINS scanner data |
| `billing_export` | GCP | GCP billing data |

---

## 3. Production Layer — `dosedaily-prod`

### 3a. Fact Datasets

| Dataset | Key Tables | Grain | PK | Dedup Column |
|---------|-----------|-------|-----|-------------|
| `fct_orders` | `orders` | One row per order | `order_id` (INT64) | `updated_at` (TIMESTAMP) |
| `fct_orders` | `order_line_items` | One row per line item | `line_item_id` (INT64) | `updated_at` (TIMESTAMP) |
| `fct_fulfillments` | `v_shipments` | One row per shipment | `shipmentid` (INT64) | `ship_datetime` (TIMESTAMP) |
| `fct_refunds` | `dtc_order_refunds` | One row per day | `date` (DATE) | — (daily aggregate) |
| `fct_subscriptions` | `v_skio_subscription_event_log` | One row per event | `event_id` (STRING) | `event_datetime` (DATETIME) |
| `fct_subscriptions` | `v_skio_subscription_cancel_events` | One row per cancellation | `cancellation_event_id` (STRING) | `cancelled_timestamp` (TIMESTAMP) |
| `fct_subscriptions` | `v_skio_daily_event_waterfall` | One row per day | `event_date_pst` (DATE) | — (daily aggregate) |
| `fct_subscriptions` | `v_daily_cohort_churn` | One row per cohort × day | `cohort_date` + `churn_day` | — (computed) |
| `fct_subscriptions` | `v_cancellation_tenure` | One row per cancellation | `email` (STRING) | `first_cancel_date` (DATE) |
| `fct_cohort_ltv` | `dtc_customer_ltv_daily` | Cohort × day | `cohort_month` + `cohort_age_days` | — (computed) |
| `fct_cohort_ltv` | `dtc_customer_ltv_w_variables` | Cohort × month | `cohort_month` + `cohort_age_months` | — (computed) |
| `fct_cohort_ltv` | `amz_customer_ltv_daily` | Cohort × day | `cohort_month` + `cohort_age_days` | — (computed) |
| `fct_cohort_ltv` | `amz_customer_ltv_monthly` | Cohort × month | `cohort_month` + `cohort_age_months` | — (computed) |
| `fct_customer` | `v_customer_attribution` | One row per order | `order_id` (STRING) | — (view) |
| `fct_customer` | `v_rfm_historical_snapshot` | Customer × snapshot | `customer_id` + `snapshot_date` | — (computed) |
| `fct_marketing` | — | Marketing spend / performance | — | — |
| `fct_email` | — | Email campaign performance | — | — |
| `fct_cx` | — | CX / support metrics | — | — |
| `fct_finance` | — | Financial reporting | — | — |
| `fct_inventory` | — | Inventory levels | — | — |
| `fct_retail` | — | Retail/SPINS reporting | — | — |
| `fct_surveys` | — | Survey response data | — | — |
| `fct_amz` | — | Amazon channel facts | — | — |

### 3b. Dimension Datasets

| Dataset | Key Tables | Grain | PK |
|---------|-----------|-------|-----|
| `dim_customers` | `customers` | One row per customer | `customer_id` (INT64) |
| `dim_customers` | `customer_cdp` | One row per customer (CDP) | `id` (INT64) |
| `dim_product` | — | Product reference | — |
| `dim_discounts` | — | Discount code reference | — |
| `dim_email` | — | Email campaign reference | — |
| `dim_logistics` | — | Logistics / carrier reference | — |
| `dim_reference` | — | General reference data | — |
| `dim_amz` | — | Amazon product/ASIN reference | — |

### 3c. Marts

| Table | Purpose | PK |
|-------|---------|-----|
| `marts.dim_customer` | Golden customer record — enriched with attribution, RFM, intake, subscription, product flags | `customer_id` (INT64) |
| `marts.dim_date` | Date spine (2020–future) | `date_day` (DATE) |
| `marts.fct_subscription_events` | Subscription lifecycle events | `event_id` (STRING) |
| `marts.fct_unified_cancellations` | Cross-platform cancellation facts | `cancellation_event_id` (STRING) |
| `marts.fct_daily_skio_subscriptions` | Daily subscription snapshots | `snapshot_date` + `subscription_id` |
| `marts.fct_monthly_subscription_waterfall` | Monthly subscription movement | `cohort_month` + `subscription_id` |
| `marts.fct_skio_subscription_snapshots` | Point-in-time subscription state | `snapshot_date` + `subscription_id` |

### 3d. Supporting Datasets

| Dataset | Purpose |
|---------|---------|
| `staging` | Intermediate staging tables |
| `intermediate` | CTE-materialized intermediate tables |
| `analytics` | Ad-hoc analysis outputs |
| `cohort_retention_dev` | Retention model development |
| `stay_ai` | Legacy Stay AI data (deprecated) |
| `triple_whale` | Triple Whale attribution (prod copy) |
| `spins` | SPINS retail data (prod copy) |
| `juice_mmm` | Media mix model outputs |
| `rudderstack_` | RudderStack synced profiles |
| `archive_202604` | Archived tables (April 2026) |

---

## 4. Join Relationships

### 4a. Raw Orders → Production Customers

```
dosedaily-raw.hevo_dataset_dosedaily_raw_LVdb.orders
  ├── orders.id = order_line_items.order_id          (Hevo raw line items)
  ├── orders.id = customer_journey_summary.order_id  (attribution touchpoints)
  └── orders.customer_id ──→ customers.id            (Hevo raw customer)

dosedaily-raw.hevo_dataset_dosedaily_raw_LVdb.customers
  └── customers.id ──→ dosedaily-prod.dim_customers.customers.customer_id
                   ──→ dosedaily-prod.marts.dim_customer.customer_id
```

### 4b. Raw to Prod Order Flow

```
RAW                                          PROD
hevo...orders.id                    →   fct_orders.orders.order_id
hevo...order_line_items.id          →   fct_orders.order_line_items.line_item_id
hevo...customers.id                 →   dim_customers.customers.customer_id
hevo...customers.id                 →   marts.dim_customer.customer_id
hevo...fulfillments.id              →   (via shipstation) fct_fulfillments.v_shipments.shipmentid
```

### 4c. Skio Subscription Join Path

```
skio_subscriptions.Order
  ├── Order.subscriptionId    →  AnalyticsSubscriptionForCohort.id
  ├── Order.storefrontUserId  →  (links to Shopify customer via external ID)
  └── Order.platformId        →  hevo...orders.id  (Shopify order ID)

skio_subscriptions.BillingAttempt
  ├── BillingAttempt.subscriptionId  →  AnalyticsSubscriptionForCohort.id
  └── BillingAttempt.orderId         →  Order.id

skio_subscriptions.OrderLineItem
  └── OrderLineItem.orderId  →  Order.id
```

### 4d. Production Cross-Dataset Joins

```
fct_orders.orders.customer_id
  = dim_customers.customers.customer_id
  = marts.dim_customer.customer_id
  = fct_customer.v_rfm_historical_snapshot.customer_id

fct_orders.orders.order_id
  = fct_customer.v_customer_attribution.order_id (cast to INT64)

fct_orders.orders.email
  = dim_customers.customers.email
  = fct_subscriptions.v_skio_subscription_event_log.email_address

fct_cohort_ltv.dtc_customer_ltv_*.first_product_category
  = dim_customers.customers.first_product_category  (segment filter, not join)

marts.fct_subscription_events.subscription_id
  = marts.fct_unified_cancellations.subscription_id
  = marts.fct_daily_skio_subscriptions.subscription_id
```

---

## 5. Deduplication Rules Summary

All Datacore queries on raw append-only tables MUST apply deduplication:

```sql
-- Hevo tables (Shopify source)
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY COALESCE(updated_at, __hevo__ingested_at) DESC
) = 1

-- Skio tables
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY updatedAt DESC
) = 1

-- Tables without updated_at (e.g., order_line_items, discount_allocations)
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY id
  ORDER BY __hevo__ingested_at DESC
) = 1
```

Production fact/mart tables are already deduplicated. No QUALIFY needed on prod reads unless rebuilding from raw.

---

## 6. Key Column Reference

### Customer ID Mapping

| System | Column | Type | Notes |
|--------|--------|------|-------|
| Shopify (raw) | `customers.id` | INT64 | Canonical Shopify customer ID |
| Shopify (raw) | `orders.customer_id` | INT64 | FK to customers |
| Skio | `Order.storefrontUserId` | STRING | Skio's reference to Shopify customer |
| Skio | `AnalyticsSubscriptionForCohort.storefrontUserId` | STRING | Same mapping |
| Prod dim | `dim_customers.customers.customer_id` | INT64 | = Shopify `customers.id` |
| Prod mart | `marts.dim_customer.customer_id` | INT64 | = Shopify `customers.id` |
| Prod CDP | `dim_customers.customer_cdp.id` | INT64 | = Shopify `customers.id` |
| Prod orders | `fct_orders.orders.customer_id` | INT64 | = Shopify `customers.id` |

### Order ID Mapping

| System | Column | Type | Notes |
|--------|--------|------|-------|
| Shopify (raw) | `orders.id` | INT64 | Canonical Shopify order ID |
| Skio | `Order.platformId` | STRING | Shopify order ID (cast to INT64 for join) |
| Prod | `fct_orders.orders.order_id` | INT64 | = Shopify `orders.id` |
| ShipStation | `v_shipments.orderid` | INT64 | = Shopify `orders.id` |

---

## 7. Business Rules Encoded in Schema

- **LTV = LTR × 0.67** — The 67% gross margin rule. Applied in `fct_cohort_ltv` tables where `cumulative_net_ltv` = net revenue per customer.
- **Option 2 Fulfillment** — `fct_cohort_ltv.dtc_customer_ltv_daily.is_fulfillment_filtered` (BOOL) flags rows using Option 2 fulfillment economics.
- **Core vs Non-Core Products** — `fct_orders` distinguishes `line_item_is_core_product`, `line_item_is_ebook`, `line_item_is_non_revenue_product` to separate supplement revenue from ancillary items.
- **Subscription vs OTP** — `sub_vs_otp` field in cohort LTV tables. `is_subscription` in orders. `order_purchase_type` for granular classification.
- **Customer Segmentation** — `subscription_segment` in dim_customers and `rfm_group` / `rfm_score` for RFM behavioral segmentation.
- **Attribution** — Multi-touch: `first_click_channel`, `last_click_channel`, `linear_channel` available on both customer dim and cohort LTV tables.

---

## 8. BigQuery Efficiency Standards

### 8a. Table Size Inventory (Top Tables by Storage)

#### Raw Layer (`dosedaily-raw`)

| Table | Size (MB) | Rows | Bloat Risk |
|-------|----------|------|------------|
| `hevo...balance_transactions` | 67,655 | 629M | 🔴 CRITICAL — extreme Hevo append bloat |
| `hevo...order_transactions` | 48,032 | 16.8M | 🔴 CRITICAL — ~286x row duplication |
| `hevo...orders_v2` | 14,890 | 8.4M | 🟡 HIGH |
| `skio...AuditLog` | 12,086 | 7.4M | 🟡 HIGH — event log, append expected |
| `hevo...fulfillment_event_v2` | 10,885 | 73.9M | 🟡 HIGH |
| `hevo...order_metafields` | 9,745 | 31.1M | 🟡 HIGH |
| `hevo...product_metafields` | 7,719 | 1.0M | 🔴 CRITICAL — 7.7GB for 1M rows = wide/nested JSON |
| `hevo...order_lines_v2` | 4,901 | 10.0M | 🟡 MODERATE |
| `skio...AnalyticsDunningWindow` | 4,453 | 13.4M | 🟡 MODERATE |

**Total raw Hevo+Skio storage scanned: ~190 GB**. Without dedup and column pruning, a single `SELECT *` on `balance_transactions` costs ~$3.30 at on-demand pricing.

#### Production Layer (`dosedaily-prod`)

| Table | Size (MB) | Rows | Partitioned | Clustered |
|-------|----------|------|-------------|-----------|
| `marts.fct_daily_skio_subscriptions` | 4,465 | 74.0M | NO | NO |
| `fct_cohort_ltv.dtc_customer_ltv_w_variables` | 3,582 | 14.0M | NO | NO |
| `fct_orders.order_line_items` | 3,555 | 4.9M | NO | NO |
| `fct_orders.orders_opt` | 3,119 | 4.7M | YES (`ordered_at`) | YES (`order_id`) |
| `fct_orders.orders` | 2,712 | 4.4M | NO | NO |
| `dim_customers.customers` | 1,666 | 2.4M | NO | NO |
| `marts.dim_customer` | 1,043 | 2.1M | NO | NO |
| `marts.fct_subscription_events` | 682 | 3.5M | NO | NO |
| `fct_cohort_ltv.dtc_customer_ltv_daily` | 662 | 4.0M | NO | NO |
| `dim_customers.customer_cdp` | 300 | 1.0M | NO | NO |
| `marts.fct_unified_cancellations` | 193 | 647K | NO | NO |

**Key finding:** Only `orders_opt` and `prosperstack_cancellation_flow` have partitioning/clustering. All other tables are unoptimized full-scan targets.

### 8b. Partitioning Strategy

Partition on the column most frequently used in `WHERE` clauses. BigQuery prunes entire partitions from scans, reducing bytes processed and cost.

**Rules:**
- Partition tables > 1 GB. Below that, partitioning overhead exceeds benefit.
- Use `DATE` or `DATE_TRUNC` partitioning (not `RANGE` for our use case).
- Partition expiration: set on snapshot/event tables to auto-drop old partitions (e.g., 400 days for daily snapshots).

| Table | Recommended Partition | Rationale |
|-------|----------------------|-----------|
| `fct_orders.orders` | `PARTITION BY date` | 99% of queries filter by date range |
| `fct_orders.order_line_items` | `PARTITION BY date` | Same access pattern as orders |
| `dim_customers.customers` | `PARTITION BY first_order_date_pst` | Cohort queries filter by acquisition date |
| `marts.dim_customer` | `PARTITION BY first_order_date_pst` | Same cohort access pattern |
| `marts.fct_daily_skio_subscriptions` | `PARTITION BY snapshot_date` | 74M rows, always queried by date — highest impact |
| `marts.fct_subscription_events` | `PARTITION BY event_date` | Event tables always filtered by date |
| `marts.fct_unified_cancellations` | `PARTITION BY cancelled_date` | Date-range analysis |
| `fct_cohort_ltv.dtc_customer_ltv_daily` | `PARTITION BY cohort_month` | Cohort queries always specify cohort_month |
| `fct_cohort_ltv.dtc_customer_ltv_w_variables` | `PARTITION BY cohort_month` | Same pattern |
| `fct_subscriptions.rebill_eligible_customers` | `PARTITION BY snapshot_date` | Point-in-time snapshots |

**Implementation pattern:**
```sql
CREATE OR REPLACE TABLE `dosedaily-prod.fct_orders.orders`
PARTITION BY date
CLUSTER BY customer_id, order_purchase_type
AS (
  -- existing query here
);
```

### 8c. Clustering Strategy

Clustering sorts data within partitions for sub-partition pruning. Free to apply — no storage cost, only benefits.

**Rules:**
- Cluster on columns used in `WHERE`, `JOIN`, and `GROUP BY` — in that priority order.
- Max 4 cluster columns per table. Order matters: highest-cardinality filter first.
- Re-cluster on `CREATE OR REPLACE` — BigQuery auto-reclusters within 24h but forced is immediate.

| Table | Recommended Cluster Columns | Rationale |
|-------|---------------------------|-----------|
| `fct_orders.orders` | `customer_id, order_purchase_type, financial_status` | Customer lookups, sub vs OTP filters |
| `fct_orders.order_line_items` | `customer_id, product_category, is_subscription_line_item` | Product mix analysis, sub filtering |
| `dim_customers.customers` | `subscription_segment, rfm_group, first_product_category` | Segment-based queries dominate |
| `marts.dim_customer` | `subscription_segment, rfm_group, first_product_category, has_active_subscription` | Same as dim_customers |
| `marts.fct_daily_skio_subscriptions` | `subscription_status, product_category` | Status filtering on daily snapshots |
| `marts.fct_subscription_events` | `subscription_id, event_category, event_action` | Event type filtering, subscription lookups |
| `marts.fct_unified_cancellations` | `subscription_platform, clean_cancellation_reason, due_to_dunning` | Churn analysis dimensions |
| `fct_cohort_ltv.dtc_customer_ltv_daily` | `sub_vs_otp, first_product_category, first_click_channel` | Cohort segmentation dimensions |
| `fct_cohort_ltv.dtc_customer_ltv_w_variables` | `sub_vs_otp, first_product_category, acquisition_channel` | Same pattern |

### 8d. Query Cost Controls

**On-Demand Pricing Reference:** $6.25 per TB scanned (US region).

| Control | Implementation |
|---------|---------------|
| **Column pruning** | Name every column. Never `SELECT *`. A full scan of `orders` = $0.017; scanning only 5 columns = ~$0.003. |
| **Partition filtering** | Always include the partition column in `WHERE`. Without it, BQ scans all partitions. |
| **LIMIT does not reduce scan** | `LIMIT 10` on an unpartitioned table still scans the entire table. Use `WHERE` first. |
| **Materialized views** | For frequently-run dashboard queries, create materialized views — BQ auto-refreshes and caches results. |
| **Query dry-run** | Before running expensive queries: `bq query --dry_run --use_legacy_sql=false "SELECT ..."` to check bytes scanned. |
| **Bytes billed cap** | Set `maximum_bytes_billed` on scheduled queries to prevent runaway costs: `OPTIONS(maximum_bytes_billed=5368709120)` (5 GB). |
| **Slot reservation** | If monthly on-demand exceeds ~$800, evaluate flat-rate slot reservations (100 slots = $2,920/mo). |
| **BI Engine** | For Looker Studio / dashboard acceleration, allocate BI Engine reservation (1 GB = $43.80/mo). |

### 8e. View vs. Table Decision Matrix

| Signal | Use VIEW (`v_*`) | Use TABLE |
|--------|------------------|-----------|
| Query frequency | < 5x/day | > 5x/day or dashboard-backing |
| Source data freshness | Must be real-time | Acceptable staleness (1h–24h) |
| Bytes scanned | < 500 MB per execution | > 500 MB per execution |
| Downstream consumers | Ad-hoc analysts | Scheduled reports, dashboards, agents |
| Cost implication | Each execution re-scans source | One scan at refresh time, reads are free |

**Current state:** Most `v_*` views in `fct_subscriptions` and `fct_orders` are complex multi-CTE views scanning raw tables on every execution. High-frequency views should be converted to scheduled materialized tables.

### 8f. Scheduled Query Refresh Cadence

| Table Category | Refresh Cadence | Window (PST) |
|---------------|----------------|--------------|
| `fct_orders.*` | Every 6 hours | 00:00, 06:00, 12:00, 18:00 |
| `dim_customers.*` | Daily | 02:00 |
| `marts.dim_customer` | Daily | 03:00 (after dim_customers) |
| `marts.fct_subscription_events` | Every 6 hours | 00:30, 06:30, 12:30, 18:30 |
| `marts.fct_daily_skio_subscriptions` | Daily | 01:00 |
| `fct_cohort_ltv.*` | Daily | 04:00 (after orders + customers) |
| `fct_fulfillments.*` | Daily | 05:00 |
| `fct_refunds.*` | Daily | 05:30 |
| Snapshots (`rfm_*`, `subscription_status_*`) | Daily | 06:00 |

### 8g. Storage Optimization

| Technique | When to Apply | Estimated Savings |
|-----------|--------------|-------------------|
| **Table expiration** | Snapshot tables, dev tables | Set `expiration_timestamp` — auto-delete after N days |
| **Partition expiration** | Daily snapshot tables (e.g., `fct_daily_skio_subscriptions`) | `partition_expiration_days = 400` drops partitions > 13 months |
| **Long-term storage** | Tables not modified in 90+ days auto-price at $0.01/GB (50% off) | Automatic — no action needed |
| **Archive dataset** | `archive_202604` pattern — move deprecated tables here | Rename + set expiration |
| **Drop `_deprecated` tables** | After 90-day validation period | Audit `*_deprecated*` tables quarterly |
| **Nested/repeated vs. flat** | Raw JSON columns (e.g., `customer`, `billing_address`) | Flatten during staging — reduces scan cost by 40–60% on those columns |

### 8h. Anti-Patterns to Audit

| Anti-Pattern | Cost Impact | Detection Query |
|-------------|-------------|----------------|
| `SELECT *` on raw tables | Scans 67 GB on `balance_transactions` alone | Audit `INFORMATION_SCHEMA.JOBS` for `SELECT *` |
| Unfiltered view execution | Each dashboard refresh re-scans source | Check `total_bytes_processed` in job history |
| Cross-join without QUALIFY | Cartesian explosion on duplicated raw data | Look for queries without `QUALIFY` touching `hevo_*` |
| No partition filter | Full table scan even when date filter is available | `INFORMATION_SCHEMA.JOBS` → `total_bytes_billed` spikes |
| Redundant table copies | `orders` + `orders_opt` = 5.8 GB for same data | Consolidate to partitioned/clustered single table |
