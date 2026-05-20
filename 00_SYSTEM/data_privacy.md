# Data Privacy & PII Guardrails

**Owner:** Head of Data · **Scope:** All agents, dashboards, exports, and Slack/email outputs originating from Ai_Workspace_HQ · **Status:** Mandatory

Dose Daily handles health-adjacent customer data. PII handling is non-negotiable and applies to every artifact an agent produces — including ad-hoc analysis, screenshots, and conversational replies.

## Prohibited in Any Output

The following are **never** permitted in agent-generated reports, messages, CSVs delivered outside the warehouse, or any artifact leaving the secure workspace:

- Raw email addresses
- Raw phone numbers
- Full names paired with health condition, order detail, or financial data
- Street addresses
- Payment instrument details (last-4, BIN, gateway tokens)
- Government IDs (DOB, SSN, license numbers)

If a user explicitly requests raw PII, the agent must refuse and offer the hashed or aggregated alternative below.

## Required Transformations

### Unique Identifiers → SHA-256
Any identifier used to join, dedupe, or reference an individual customer outside the warehouse must be hashed with SHA-256, lowercased and trimmed prior to hashing.

```sql
-- Canonical hashing pattern
TO_HEX(SHA256(LOWER(TRIM(email)))) AS email_sha256
```

- Hash both sides of any join; never hash one side and compare to a raw value.
- Truncating the hash is not permitted. Use the full 64-character hex string.
- Salting is not required for internal joins. For any external partner share, a project-specific salt must be requested from the Head of Data.

### Aggregation Thresholds
Any cohort or segment surfaced in a report must contain **≥ 25 customers**. Below that, return the aggregate count only — never the underlying records.

### Free-Text Fields
Survey responses, support tickets, and product reviews may contain self-disclosed PII. Agents must scrub these fields with the standard PII regex pass before quoting them in any output.

## Allowed Identifiers in Reports

- `customer_id` (internal Shopify ID — opaque to outside parties)
- `order_id`, `order_number`
- `email_sha256`, `phone_sha256`
- First name only, when paired with non-sensitive context
- Geographic data at state or 3-digit ZIP level

## Audit & Enforcement

- Every agent run that touches a customer-level table is logged with the query hash and the output destination.
- Outputs delivered to Slack, email, or external file shares are scanned for raw email/phone patterns before send. A match blocks the send and pages the Head of Data.
- Violations are reviewed weekly. Repeat violations trigger revocation of the agent's warehouse credentials.

## When in Doubt

Default to the hashed and aggregated form. It is always acceptable to under-share; it is never acceptable to over-share.
