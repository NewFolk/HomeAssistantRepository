# Changelog

## 0.2.42

- Update workspace-mcp from `2.11.2` to `2.12.0`.
- Update fastmcp from `4.2.11` to `4.2.12`.

## 0.2.41

- Update workspace-mcp from `2.11.0` to `2.11.2`.

## 0.2.40

- Update workspace-mcp from `2.10.2` to `2.11.0`.
- Update mcp from `2.4.0` to `2.4.1`.
- Refresh the pinned Python 3.15 base image digest.

## 0.2.39

- Update fastmcp from `4.2.10` to `4.2.11`.

## 0.2.38

- Update mcp from `2.3.0` to `2.4.0`.
- Refresh the pinned Python 3.15 base image digest.

## 0.2.37

- Update fastmcp from `4.2.9` to `4.2.10`.

## 0.2.36

- Update workspace-mcp from `2.10.1` to `2.10.2`.

## 0.2.35

- Update workspace-mcp from `2.10.0` to `2.10.1`.
- Update fastmcp from `4.2.8` to `4.2.9`.
- Refresh the pinned Python 3.15 base image digest.

## 0.2.34

- Update workspace-mcp from `2.9.0` to `2.10.0`.
- Update fastmcp from `4.2.7` to `4.2.8`.
- Refresh the pinned Python 3.15 base image digest.

## 0.2.33

- Update workspace-mcp from `2.8.0` to `2.9.0`.

## 0.2.32

- Update fastmcp from `4.2.6` to `4.2.7`.

## 0.2.31

- Update workspace-mcp from `2.7.1` to `2.8.0`.

## 0.2.30

- Refresh the pinned Python 3.15 base image digest.

## 0.2.29

- Update workspace-mcp from `2.7.0` to `2.7.1`.

## 0.2.28

- Update fastmcp from `4.2.5` to `4.2.6`.

## 0.2.27

- Update workspace-mcp from `2.6.0` to `2.7.0`.
- Refresh the pinned Python 3.15 base image digest.

## 0.2.26

- Update fastmcp from `4.2.4` to `4.2.5`.

## 0.2.25

- Update fastmcp from `4.2.3` to `4.2.4`.
- Use FastMCP's one-time OAuth refresh-token rotation and keep filtering MCP-only scopes from Google requests.

## 0.2.24

- Update workspace-mcp from `2.5.0` to `2.6.0`.
- Update fastmcp from `4.2.2` to `4.2.3`.

## 0.2.23

- Update fastmcp from `4.2.1` to `4.2.2`.

## 0.2.22

- Update fastmcp from `4.2.0` to `4.2.1`.

## 0.2.21

- Update workspace-mcp from `2.4.2` to `2.5.0`.

## 0.2.20

- Update fastmcp from `4.1.8` to `4.2.0`.

## 0.2.19

- Update workspace-mcp from `2.4.1` to `2.4.2`.

## 0.2.18

- Update workspace-mcp from `2.4.0` to `2.4.1`.
- Update fastmcp from `4.1.7` to `4.1.8`.

## 0.2.17

- Update fastmcp from `4.1.6` to `4.1.7`.

## 0.2.16

- Update workspace-mcp from `2.3.0` to `2.4.0`.

## 0.2.15

- Refresh the pinned Python 3.15 base image digest.

## 0.2.14

- Refresh the pinned Python 3.15 base image digest.

## 0.2.13

- Update fastmcp from `4.1.5` to `4.1.6`.

## 0.2.12

- Update fastmcp from `4.1.4` to `4.1.5`.
- Refresh the pinned Python 3.15 base image digest.

## 0.2.11

- Update workspace-mcp from `2.2.1` to `2.3.0`.
- Update Python from `3.14` to `3.15` with a pinned image digest.

## 0.2.10

- Update workspace-mcp from `1.11.1` to `2.2.1`.

## 0.2.9

- Preserve the existing encrypted FastMCP storage location when upstream adds a separate disk backend.
- Verify refresh tokens with their correct token type so duplicate refresh requests reuse the cached rotation result during the grace window.
- Add real rotation/retry/expiry checks with a mocked Google transport and published-image upgrade tests on both architectures.
- Automate coordinated stable runtime updates and Python image digest refreshes, publishing only the exact commit that passes the full CI and upgrade tests.

## 0.2.8

- Upgrade to Python 3.14 with a pinned base image digest.
- Pin the tested FastMCP and MCP versions used by the OAuth compatibility hooks.
- Build and smoke-test both supported architectures in CI, including OAuth client registration, scope filtering, and registration persistence after container recreation.

## 0.2.7

- Remove redundant default metadata fields.
- Rely on the native Docker health check instead of the obsolete add-on watchdog field.

## 0.2.6

- Fix refresh-token rotation edge case: add a short grace window (default 120s) so duplicate/retied refresh requests using the previous refresh token do not fail with `invalid_grant`.
- Prevents clients like `mcporter` from clearing local tokens after a transient/duplicate `/token` request.

## 0.2.5

- Fix OAuth refresh flow: strip MCP-only compat scopes (e.g. `mcp:tools`) before upstream Google refresh_token call.
- Prevents `invalid_scope` during refresh which can cause clients like `mcporter` to invalidate/delete cached tokens.

## 0.2.4

- Persist OAuth proxy state on disk (`/data/oauth-proxy`) by default so MCP client auth survives add-on restarts/updates.
- Added `FASTMCP_HOME=/data/fastmcp` to keep FastMCP runtime state under HA persistent storage.
- Added add-on store icon/logo.

## 0.2.3

- Security hardening: switched add-on networking from `host_network: true` to `host_network: false`.
- Restores standard Home Assistant port publishing behavior, so host-side port overrides from Add-on UI work reliably again.
- Updated docs/runbook notes for reverse proxy upstream and port override checks.

## 0.2.2

- Added handler-level compatibility patch for OAuth2.1 registration path:
  - `mcp.server.auth.handlers.register.RegistrationHandler.handle`
- Added init-time valid scope merge patch:
  - `fastmcp.server.auth.oauth_proxy.OAuthProxy.__init__`
- Kept upstream scope sanitization in place:
  - `fastmcp.server.auth.oauth_proxy.OAuthProxy._build_upstream_authorize_url`
- Updated technical note with full post-mortem and effective hook points for this stack.

## 0.2.1

- Fixed scope-interop patch target for `workspace-mcp==1.11.1`:
  - patch now hooks FastMCP internals directly:
    - `fastmcp.server.auth.providers.in_memory.InMemoryClientStore.register_client`
    - `fastmcp.server.auth.oauth_proxy.OAuthProxy._build_upstream_authorize_url`
- Keeps `mcp:tools` valid on client registration plane while ensuring only Google/OIDC scopes are sent upstream to Google authorize endpoint.
- Added post-mortem comments to `TECHNICAL_NOTE_SCOPE_INTEROP.md` about why `0.2.0` patch did not activate.

## 0.2.0

- Implemented OAuth2.1 scope-plane separation for MCP/Google interop.
- Added runtime patch (`patches/sitecustomize.py`) to:
  - accept client-side MCP scopes (default: `mcp:tools`) in local scope validation
  - filter non-Google scopes before upstream Google authorize request
- Added add-on option `client_compat_scopes` (default `mcp:tools`).
- Removed previous build-time patch that inserted `mcp:tools` into Google `BASE_SCOPES`.
- Added technical note: `TECHNICAL_NOTE_SCOPE_INTEROP.md`.

## 0.1.5

- Added compatibility patch for OAuth scope negotiation with clients like `mcporter` that request `mcp:tools`.
- During image build, the installed `workspace-mcp` scope list is patched to include `mcp:tools` in `BASE_SCOPES`.
- Fixes auth failure: `Requested scopes are not valid: mcp:tools`.

## 0.1.4

- Enabled `host_network: true` so the add-on can bind directly on the HAOS host network.
- This is required for common reverse-proxy setups (e.g. Keenetic/Nginx) that upstream to `HA_HOST:8000`.

## 0.1.3

- Fixed Home Assistant Supervisor validation: `watchdog` now uses full URL format `http://[HOST]:[PORT:8000]/health`.
- Resolves add-on hiding caused by invalid `config.yaml` schema value.

## 0.1.2

- Changed add-on visibility defaults: `advanced: false`, `stage: stable`.
- This makes `google_workspace_mcp` visible in Add-on Store without enabling advanced mode.

## 0.1.1

- Fixed boolean option parsing in `run.sh` to reliably pass `true/false` values to runtime env.
- Set add-on `watchdog` to `/health` (HA watchdog path format).
- Expanded operational docs for security baseline, update flow, and rollback.

## 0.1.0

- Initial release
- Home Assistant add-on wrapper for `workspace-mcp`
- Configurable OAuth/runtime options via add-on configuration
- Persistent credential storage in `/data/credentials`
