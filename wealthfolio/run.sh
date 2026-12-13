#!/bin/sh
set -eu
umask 077

fail() {
    printf 'Wealthfolio: %s\n' "$1" >&2
    exit 1
}

options="$(jq -ce -f /usr/local/share/wealthfolio-ha/options.jq /data/options.json 2>/dev/null)" ||
    fail "Invalid options. Set a valid Argon2id password_hash and check the other configured values."

data=/data/wealthfolio
key="$data/server.key"

[ ! -L "$data" ] && [ ! -L "$key" ] || fail "Refusing symbolic links for the data directory or server key."
install -d -m 0700 -o 1000 -g 1000 "$data"
if [ ! -e "$key" ]; then
    [ -z "$(ls -A "$data")" ] || fail "Server key missing for existing data. Restore it from the same backup."
    temp_key="$(mktemp /data/.wealthfolio-key.XXXXXX)"
    trap 'rm -f "$temp_key"' EXIT
    openssl rand -base64 32 > "$temp_key"
    ln "$temp_key" "$key"
    rm -f "$temp_key"
    trap - EXIT
    sync -f "$data"
fi
if [ ! -f "$key" ] || [ "$(wc -c < "$key" | tr -d '[:space:]')" != 45 ] ||
    ! grep -qxE '[A-Za-z0-9+/]{43}=' "$key"; then
    fail "Invalid server key file. Restore a matching backup."
fi
chmod 0600 "$key"
chown 1000:1000 "$key"

export WF_SECRET_KEY_FILE="$key"
export WF_DB_PATH="$data/app.db"
export WF_DATA_DIR="$data"
export WF_DB_REQUIRE_ENCRYPTION=1
export WF_AUTH_REQUIRED=true
export WF_MCP_AUDIT_ENABLED=true
export WF_LISTEN_ADDR=0.0.0.0:8088
WF_AUTH_PASSWORD_HASH="$(printf '%s' "$options" | jq -r '.password_hash')"
WF_MCP_ENABLED="$(printf '%s' "$options" | jq -r '.mcp_enabled')"
WF_CORS_ALLOW_ORIGINS="$(printf '%s' "$options" | jq -r '.allowed_origins')"
WF_COOKIE_SECURE="$(printf '%s' "$options" | jq -r '.secure_cookie')"
RUST_LOG="$(printf '%s' "$options" | jq -r '.log_level')"
# A nonempty string without an origin selects the upstream empty allowlist.
WF_CORS_ALLOW_ORIGINS="${WF_CORS_ALLOW_ORIGINS:- }"
export WF_AUTH_PASSWORD_HASH WF_MCP_ENABLED WF_CORS_ALLOW_ORIGINS WF_COOKIE_SECURE RUST_LOG

# Tini forwards stop signals to the upstream process even when it runs as a
# container child without a SIGTERM handler.
exec su-exec 1000:1000 /sbin/tini -- "$@"
