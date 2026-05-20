#!/usr/bin/env python3
"""Create the dose_hq_access table in BigQuery and seed initial admin users."""

from google.cloud import bigquery

PROJECT = "dosedaily-prod"
DATASET = "dim_reference"
TABLE = "dose_hq_access"
FULL_TABLE = f"{PROJECT}.{DATASET}.{TABLE}"

client = bigquery.Client(project=PROJECT)

schema = [
    bigquery.SchemaField("email", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("role", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("added_by", "STRING"),
    bigquery.SchemaField("added_at", "TIMESTAMP"),
    bigquery.SchemaField("last_login", "TIMESTAMP"),
]

table = bigquery.Table(FULL_TABLE, schema=schema)

try:
    table = client.create_table(table)
    print(f"Created table {FULL_TABLE}")
except Exception as e:
    if "Already Exists" in str(e):
        print(f"Table {FULL_TABLE} already exists")
    else:
        raise

admin_users = [
    "chris.mcmullen@dosedaily.co",
    "david.hamilton@dosedaily.co",
    "salma.elmasry@dosedaily.co",
]

for email in admin_users:
    query = f"""
        MERGE `{FULL_TABLE}` AS t
        USING (SELECT @email AS email) AS s
        ON LOWER(t.email) = LOWER(s.email)
        WHEN NOT MATCHED THEN
            INSERT (email, role, added_by, added_at)
            VALUES (@email, 'admin', 'setup_script', CURRENT_TIMESTAMP())
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("email", "STRING", email),
        ]
    )
    client.query(query, job_config=job_config).result()
    print(f"  Admin: {email}")

print("\nDone. Verify with:")
print(f"  SELECT * FROM `{FULL_TABLE}`")
