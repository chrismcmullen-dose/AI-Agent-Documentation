# Dose Daily — Global Business & Data Context
**Version:** 1.1 (Datacore GBQ Standard)

## 1. Core Data Philosophy
* **Datacore (GBQ):** All transformation logic, metric calculations, and filtering belong in the `datacore` dataset within Google BigQuery using Standard SQL.
* **No dbt:** dbt is deprecated. Use modular CTEs to maintain readability.

## 2. Financial Alignment (The "Option 2" Standard)
* **LTV vs. LTR:** Lifetime Value (LTV) is *always* gross profit. It is calculated as LTR × 0.67 (67% Gross Margin).
* **Gatekeeping:** Unfulfilled orders and partially fulfilled items are strictly filtered out (peek at `orders_v2.display_fulfillment_status`).
* **Cash-Flow Basis Refunds:** Net revenue is based on the *actual date the refund was processed*, not the original order date.

## 3. Product Hierarchy & Cohorts
* **Hierarchy:** Priority for primary category: `Bundle > Liver > Cholesterol > Skin > Immunity > Variety > Soreness > Other`.
* **First-Order Lock:** A customer’s type (Sub vs OTP) and category are locked based on their very first order.

## 4. Benchmarks
* **Month 1 Cliff:** ~49% retention target.
* **Month 6 Floor:** ~18% retention target.