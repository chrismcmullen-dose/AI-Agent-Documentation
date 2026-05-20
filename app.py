"""Dose HQ — Cloud Run app with BQ-based access control.

Auth flow (mirrors WBR pattern):
1. Cloud Run requires authentication (--no-allow-unauthenticated)
2. IAP handles Google SSO for @dosedaily.co users
3. IAP passes verified email in X-Goog-Authenticated-User-Email header
4. This app checks email against dim_reference.dose_hq_access in BQ
5. If authorised → serve homepage; if admin → also show user management
"""

import os
import logging
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, request, abort, jsonify, send_from_directory, redirect, url_for
from google.cloud import bigquery

app = Flask(__name__, static_folder="static")
app.secret_key = os.environ.get("FLASK_SECRET", "dose-hq-secret")

PROJECT = os.environ.get("GCP_PROJECT", "dosedaily-prod")
ACCESS_TABLE = f"{PROJECT}.dim_reference.dose_hq_access"
bq_client = bigquery.Client(project=PROJECT)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("dose-hq")


def get_user_email():
    iap_email = request.headers.get("X-Goog-Authenticated-User-Email", "")
    if iap_email:
        return iap_email.split(":")[-1].strip().lower()
    if os.environ.get("ENV") == "dev":
        return request.headers.get("X-User-Email", "").lower()
    return ""


def check_access(email):
    query = f"""
        SELECT role FROM `{ACCESS_TABLE}`
        WHERE LOWER(email) = @email
        LIMIT 1
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("email", "STRING", email)
        ]
    )
    rows = list(bq_client.query(query, job_config=job_config).result())
    if rows:
        return rows[0].role
    return None


def update_last_login(email):
    query = f"""
        UPDATE `{ACCESS_TABLE}`
        SET last_login = CURRENT_TIMESTAMP()
        WHERE LOWER(email) = @email
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("email", "STRING", email)
        ]
    )
    try:
        bq_client.query(query, job_config=job_config).result()
    except Exception as e:
        log.warning(f"Failed to update last_login for {email}: {e}")


def require_access(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        email = get_user_email()
        if not email:
            abort(401, description="No authenticated user found. Please sign in.")
        role = check_access(email)
        if role is None:
            abort(403, description=f"Access denied for {email}. Contact an admin to request access.")
        update_last_login(email)
        request.user_email = email
        request.user_role = role
        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        email = get_user_email()
        if not email:
            abort(401)
        role = check_access(email)
        if role != "admin":
            abort(403, description="Admin access required.")
        request.user_email = email
        request.user_role = role
        return f(*args, **kwargs)
    return decorated


# ── Routes ────────────────────────────────────────────────────

@app.route("/")
@require_access
def homepage():
    return send_from_directory("static", "index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "dose-hq", "ts": datetime.now(timezone.utc).isoformat()})


# ── Agent endpoint stub (§2c) ─────────────────────────────────

@app.route("/api/agent/ask", methods=["POST"])
@require_access
def agent_ask():
    data = request.get_json(force=True)
    query_text = data.get("query", "")
    return jsonify({
        "answer": "This feature is coming soon. In the meantime, try the dashboards on the homepage.",
        "query": query_text,
        "status": "stub",
    })


# ── User management API (admin only) ─────────────────────────

@app.route("/api/users", methods=["GET"])
@require_admin
def list_users():
    query = f"""
        SELECT email, role, added_by,
               FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', added_at) as added_at,
               FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', last_login) as last_login
        FROM `{ACCESS_TABLE}`
        ORDER BY added_at
    """
    rows = [dict(r) for r in bq_client.query(query).result()]
    return jsonify({"users": rows, "caller": request.user_email})


@app.route("/api/users", methods=["POST"])
@require_admin
def add_user():
    data = request.get_json(force=True)
    email = data.get("email", "").strip().lower()
    role = data.get("role", "viewer").strip().lower()

    if not email or "@" not in email:
        return jsonify({"error": "Valid email required"}), 400
    if role not in ("viewer", "admin"):
        return jsonify({"error": "Role must be 'viewer' or 'admin'"}), 400

    existing = check_access(email)
    if existing:
        return jsonify({"error": f"{email} already has access (role: {existing})"}), 409

    query = f"""
        INSERT INTO `{ACCESS_TABLE}` (email, role, added_by, added_at)
        VALUES (@email, @role, @added_by, CURRENT_TIMESTAMP())
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("email", "STRING", email),
            bigquery.ScalarQueryParameter("role", "STRING", role),
            bigquery.ScalarQueryParameter("added_by", "STRING", request.user_email),
        ]
    )
    bq_client.query(query, job_config=job_config).result()
    log.info(f"User {email} added with role={role} by {request.user_email}")
    return jsonify({"ok": True, "email": email, "role": role}), 201


@app.route("/api/users/<email>", methods=["DELETE"])
@require_admin
def remove_user(email):
    email = email.strip().lower()
    if email == request.user_email:
        return jsonify({"error": "Cannot remove yourself"}), 400

    query = f"""
        DELETE FROM `{ACCESS_TABLE}`
        WHERE LOWER(email) = @email
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("email", "STRING", email),
        ]
    )
    bq_client.query(query, job_config=job_config).result()
    log.info(f"User {email} removed by {request.user_email}")
    return jsonify({"ok": True, "removed": email})


@app.route("/api/users/<email>/role", methods=["PUT"])
@require_admin
def update_role(email):
    email = email.strip().lower()
    data = request.get_json(force=True)
    new_role = data.get("role", "").strip().lower()

    if new_role not in ("viewer", "admin"):
        return jsonify({"error": "Role must be 'viewer' or 'admin'"}), 400
    if email == request.user_email and new_role != "admin":
        return jsonify({"error": "Cannot demote yourself"}), 400

    query = f"""
        UPDATE `{ACCESS_TABLE}`
        SET role = @role
        WHERE LOWER(email) = @email
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("role", "STRING", new_role),
            bigquery.ScalarQueryParameter("email", "STRING", email),
        ]
    )
    bq_client.query(query, job_config=job_config).result()
    log.info(f"User {email} role changed to {new_role} by {request.user_email}")
    return jsonify({"ok": True, "email": email, "role": new_role})


# ── Error handlers ────────────────────────────────────────────

@app.errorhandler(401)
def unauthorized(e):
    return f"""<!DOCTYPE html><html><body style="font-family:system-ui;padding:60px;text-align:center">
    <h1>401 — Not Authenticated</h1><p>{e.description}</p></body></html>""", 401


@app.errorhandler(403)
def forbidden(e):
    return f"""<!DOCTYPE html><html><body style="font-family:system-ui;padding:60px;text-align:center">
    <h1>403 — Access Denied</h1><p>{e.description}</p>
    <p style="color:#888;font-size:14px">Contact chris.mcmullen@dosedaily.co for access.</p></body></html>""", 403


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("ENV") == "dev")
