#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CONFIG_FILE="${1:-$PROJECT_ROOT/.env.s3}"

if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "Missing config file: $CONFIG_FILE"
  echo "Copy config/aws_s3_config.example.env to .env.s3 and fill in your values."
  exit 1
fi

source "$CONFIG_FILE"

: "${AWS_PROFILE:?AWS_PROFILE is required}"
: "${AWS_REGION:?AWS_REGION is required}"
: "${S3_BUCKET:?S3_BUCKET is required}"
: "${S3_PREFIX:?S3_PREFIX is required}"
: "${LOCAL_DATA_LAKE:?LOCAL_DATA_LAKE is required}"

if ! command -v aws >/dev/null 2>&1; then
  echo "aws CLI not found. Install AWS CLI first."
  exit 1
fi

if [[ ! -d "$LOCAL_DATA_LAKE" ]]; then
  echo "Local data lake not found: $LOCAL_DATA_LAKE"
  exit 1
fi

DESTINATION="s3://$S3_BUCKET/$S3_PREFIX"

echo "Uploading Parquet data lake"
echo "  source: $LOCAL_DATA_LAKE"
echo "  target: $DESTINATION"
echo "  region: $AWS_REGION"
echo "  profile: $AWS_PROFILE"

AWS_PROFILE="$AWS_PROFILE" AWS_REGION="$AWS_REGION" \
aws s3 sync \
  "$LOCAL_DATA_LAKE" \
  "$DESTINATION" \
  --exclude "*" \
  --include "*.parquet" \
  --exact-timestamps

echo "Upload complete."
