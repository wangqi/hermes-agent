#!/usr/bin/env bash
# xurl_auth.sh — Configure xurl OAuth1 or OAuth2 authentication
# Usage: ./scripts/xurl_auth.sh [oauth1|oauth2] [--app APP_NAME]
#        Defaults to oauth1 if not specified.
#
# OAuth1 reads from .env (non-interactive):
#   X_CONSUMER_KEY        API Key
#   X_CONSUMER_SECRET     API Key Secret
#   X_ACCESS_TOKEN        Access Token
#   X_ACCESS_TOKEN_SECRET Access Token Secret
#
# OAuth2 opens a browser for interactive login.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/../.env"
AUTH_TYPE="oauth1"
APP_NAME=""

# Parse positional and flag args
while [[ $# -gt 0 ]]; do
  case "$1" in
    oauth1|oauth2) AUTH_TYPE="$1"; shift ;;
    --app) APP_NAME="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

APP_FLAG=(${APP_NAME:+--app "$APP_NAME"})
APP_LABEL="${APP_NAME:+ for app '$APP_NAME'}"

# ── OAuth2 ────────────────────────────────────────────────────────────────────
if [[ "$AUTH_TYPE" == "oauth2" ]]; then
  echo "Configuring xurl OAuth2 authentication${APP_LABEL}..."
  echo "(A browser window will open for login)"
  xurl auth oauth2 "${APP_FLAG[@]}"
  echo ""
  echo "Verifying..."
  xurl "${APP_FLAG[@]}" --auth oauth2 whoami
  exit 0
fi

# ── OAuth1 ────────────────────────────────────────────────────────────────────

# Load .env
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Error: .env not found at $ENV_FILE" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

# Validate required vars
missing=()
[[ -z "${X_CONSUMER_KEY:-}" ]]         && missing+=(X_CONSUMER_KEY)
[[ -z "${X_CONSUMER_SECRET:-}" ]]      && missing+=(X_CONSUMER_SECRET)
[[ -z "${X_ACCESS_TOKEN:-}" ]]         && missing+=(X_ACCESS_TOKEN)
[[ -z "${X_ACCESS_TOKEN_SECRET:-}" ]]  && missing+=(X_ACCESS_TOKEN_SECRET)

if [[ ${#missing[@]} -gt 0 ]]; then
  echo "Error: missing required .env variables: ${missing[*]}" >&2
  echo ""
  echo "Add to .env:"
  for var in "${missing[@]}"; do
    echo "  $var=your_value_here"
  done
  exit 1
fi

echo "Configuring xurl OAuth1 authentication${APP_LABEL}..."
xurl auth oauth1 "${APP_FLAG[@]}" \
  --consumer-key    "$X_CONSUMER_KEY" \
  --consumer-secret "$X_CONSUMER_SECRET" \
  --access-token    "$X_ACCESS_TOKEN" \
  --token-secret    "$X_ACCESS_TOKEN_SECRET"

echo ""
echo "Verifying..."
xurl "${APP_FLAG[@]}" --auth oauth1 whoami
