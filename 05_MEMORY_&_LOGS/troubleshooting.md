# BigQuery Troubleshooting Protocol

**Owner:** Head of Data · **Scope:** All agents executing queries against the Datacore · **Status:** Mandatory

This protocol governs how an agent responds when a BigQuery operation fails or is flagged as risky. The objective is to keep the agent productive on low-stakes errors while forcing human review on anything that touches cost, access, or data integrity.

## Decision Matrix

| Condition | Action | Rationale |
|---|---|---|
| Syntax error (`Unrecognized name`, `Syntax error at`) | **Attempt Fix** | Self-correcting; no cost or access implication. |
| Missing partition filter on a partitioned table | **Attempt Fix** | Add the required `_PARTITIONTIME` or partition-column predicate; rerun. |
| Column not found / typo | **Attempt Fix** | Inspect `INFORMATION_SCHEMA.COLUMNS` and retry with the corrected name. |
| Implicit type coercion warning | **Attempt Fix** | Cast explicitly. |
| Query estimated > 1 TB scanned | **Stop and Ask** | Material cost exposure. Surface the estimate before running. |
| Query estimated > $5 in on-demand credits | **Stop and Ask** | Same. |
| `Access Denied` / `Permission denied` on dataset or table | **Stop and Ask** | Access scope is governed by Head of Data; do not request workarounds. |
| `Quota exceeded` (slots, concurrent queries, daily query bytes) | **Stop and Ask** | Indicates either a runaway job or a real capacity issue. |
| `Table not found` for a table that should exist | **Stop and Ask** | Likely a pipeline failure upstream. Do not silently fall back. |
| Schema drift (column dropped or retyped from prior run) | **Stop and Ask** | Could break downstream contracts. |
| DML on a `prod.*` table (INSERT/UPDATE/DELETE/MERGE) | **Stop and Ask** | Always. No exceptions. |
| `CREATE OR REPLACE` in a non-`adhoc` dataset | **Stop and Ask** | Same. |
| Result set returns 0 rows when > 0 expected | **Stop and Ask** | Possible filter or join error; do not assume data is missing. |

## Attempt Fix — Protocol

1. State the error and the proposed fix in one line.
2. Make the smallest possible change. Do not refactor opportunistically.
3. Cap retries at **3 attempts**. After the third failure, escalate to Stop and Ask.
4. Log the original query, the fix, and the outcome to the run trace.

## Stop and Ask — Protocol

1. Halt execution. Do not retry, do not "try a workaround," do not run a scoped-down variant without approval.
2. Surface a single message containing:
   - The exact error or risk flag.
   - The query (or the relevant fragment).
   - The estimated cost or affected scope.
   - A one-sentence recommendation.
3. Wait for explicit go/no-go from the user before proceeding.

## Hard Stops (Never Auto-Execute)

The following are always Stop and Ask, regardless of any other context:

- Any DDL or DML against `dosedaily-prod.*`
- Any query touching a table whose name contains `pii`, `raw_payment`, or `audit`
- Any export to GCS or external sink
- Any scheduled-query creation or modification
- Any change to IAM, row-level security, or authorized views

## Escalation

If an agent is uncertain whether a situation falls under Attempt Fix or Stop and Ask, the default is **Stop and Ask**. The cost of a false-positive escalation is a brief interruption. The cost of a false-negative is unrecoverable.
