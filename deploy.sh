#!/usr/bin/env bash
# Deploy Dose HQ to Cloud Run (mirrors WBR deploy pattern)
# Usage: ./deploy.sh
set -euo pipefail

export CLOUDSDK_PYTHON=/usr/local/bin/python3.12

PROJECT="dosedaily-prod"
REGION="us-central1"
REPO="wbr-dashboard"
IMAGE="us-central1-docker.pkg.dev/${PROJECT}/${REPO}/dose-hq-app"
SERVICE="dose-hq"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

cd "${SCRIPT_DIR}"

echo "=== Dose HQ Deploy ==="

# Rebuild homepage HTML from config
echo "→ Rebuilding homepage from dashboards.yaml..."
python3 "${SCRIPT_DIR}/build_homepage.py"
cp "${SCRIPT_DIR}/index.html" static/index.html
echo "→ Homepage rebuilt"

# Build with Cloud Build and push to Artifact Registry
echo "→ Building container with Cloud Build..."
gcloud builds submit \
    --tag="${IMAGE}:latest" \
    --project="${PROJECT}" \
    --quiet

# Deploy to Cloud Run
echo "→ Deploying to Cloud Run..."
gcloud run deploy "${SERVICE}" \
    --image="${IMAGE}:latest" \
    --region="${REGION}" \
    --project="${PROJECT}" \
    --platform=managed \
    --no-allow-unauthenticated \
    --set-env-vars="GCP_PROJECT=${PROJECT}" \
    --memory=512Mi \
    --cpu=1 \
    --min-instances=0 \
    --max-instances=3 \
    --timeout=60 \
    --quiet

# Get the service URL
URL=$(gcloud run services describe "${SERVICE}" \
    --region="${REGION}" \
    --project="${PROJECT}" \
    --format="value(status.url)" 2>/dev/null)

echo ""
echo "=== Deploy Complete ==="
echo "Service URL: ${URL}"
echo ""
echo "Next steps if first deploy:"
echo "  1. Go to Cloud Console → Security → Identity-Aware Proxy"
echo "  2. Enable IAP for the '${SERVICE}' Cloud Run service"
echo "  3. Users in dim_reference.dose_hq_access will be able to view the dashboard"
