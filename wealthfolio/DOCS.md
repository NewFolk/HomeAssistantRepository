# Wealthfolio for Home Assistant

## Install on a test Home Assistant OS instance

### Local source build

1. Enable Advanced Mode in your Home Assistant user profile.
2. Copy the complete `wealthfolio` directory from this checkout into Home Assistant's
   local apps folder as `/addons/wealthfolio`. If you use Samba, this is the
   `addons` share. Keep `config.yaml`, `Dockerfile`, `run.sh`, `options.jq`,
   `LICENSE`, and `NOTICE.md` together.
3. Go to **Settings → Apps → App store**, refresh the store and install
   **Wealthfolio for Home Assistant** from **Local apps**. Supervisor builds
   the image for your device.

### Custom repository and prebuilt images

Once the add-on is available on the repository's default branch, add
`https://github.com/NewFolk/HomeAssistantRepository` to the App store,
refresh the store and install **Wealthfolio for Home Assistant**.
The repository's source configuration builds on the device.

[![Add the repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FNewFolk%2FHomeAssistantRepository)

A published Wealthfolio release can also provide `wealthfolio-prebuilt.tar.gz`.
Extract its `wealthfolio` folder into the local apps folder in step 2 and
refresh the store. Its configuration includes the project GHCR image, so
Supervisor pulls the matching version for your architecture. The package must
be visible to your Supervisor. Choose either source or prebuilt for the local
folder. Back up the app before replacing source or changing installation
channels. A repository install and a local install use different Supervisor IDs
and have different data directories.

## First start and web access

1. Generate a hash locally with the Argon2 CLI. On macOS, install the CLI with
   `brew install argon2`. Run these commands in Bash.

   ```bash
   read -rs -p 'Wealthfolio password: ' wealthfolio_password
   printf '\n'
   printf '%s' "$wealthfolio_password" |
     argon2 "$(openssl rand -hex 16)" -id -v 13 -m 16 -t 3 -p 1 -l 32 -e
   unset wealthfolio_password
   ```
2. Paste the entire `$argon2id$…` result into **Password hash** under
   **Configuration** and save. Use the original password to sign in.
3. For direct web access, find **Network** under **Configuration**, show disabled
   ports if necessary, and assign a free host port such as `8088` to `8088/tcp`.
   Save and start the app. Open **Open Web UI** or
   `http://<HA_HOST>:<HOST_PORT>/`. Choose or create a Wealthfolio profile.
4. For regular use, serve Wealthfolio at the root of a private HTTPS origin
   such as `https://wealthfolio.example.net/` with an existing reverse proxy.
   Forward the public `Host` header and `X-Forwarded-Proto: https`, allow long-lived
   requests and disable response buffering for portfolio events, AI and MCP.
   Turn on **Require HTTPS for session cookies** if all browser connections
   use HTTPS. Use HTTPS for browser features that require a secure context,
   including the modern CSV import flow.

Home Assistant Ingress uses a changing URL prefix. The upstream HTML, SPA
router, API and events use root-relative URLs. Direct access on a dedicated
origin preserves those upstream paths. The Home Assistant app page provides
an **Open Web UI** button after a port is configured.

## Configuration

| Option | Default | Behavior |
| --- | --- | --- |
| `password_hash` | Unset | Required Argon2id PHC hash. Changing it changes the login password. The encryption key remains the same. |
| `mcp_enabled` | `false` | Enables the native Streamable HTTP endpoint and audit logging. |
| `allowed_origins` | Empty list | Explicit browser origins, with scheme and any non-default port. Use this when a reverse proxy changes `Host`. Use one origin per list item, without paths or wildcards. |
| `secure_cookie` | `false` | When off, upstream sets the Secure flag based on `X-Forwarded-Proto`. When on, the cookie always requires HTTPS. |
| `log_level` | `info` | Sets the server log level. Supported values are `error`, `warn` and `info`. |

Market data providers, extensions, profile preferences and AI providers are
managed inside Wealthfolio. Host port mapping is managed by Supervisor.

## OpenClaw and native MCP

1. Set **Native MCP server** to on and restart the add-on.
2. Open Wealthfolio and select the profile the agent should access. Go to
   **Settings → Agent access → Personal access tokens → Create token**.
   Use **Read-only** or choose only the read scopes you need. Choose an expiry
   and copy the token once. Copy the profile ID from the token's **Other**
   client configuration, under `X-WF-Profile-Id`.
3. Make the token available to the OpenClaw Gateway as the
   `WEALTHFOLIO_TOKEN` environment variable through your OpenClaw installation's
   secret configuration. Put this entry under `mcp.servers` in the OpenClaw
   Gateway configuration.

   ```json5
   {
     mcp: {
       servers: {
         wealthfolio: {
           url: "http://local-wealthfolio:8088/mcp",
           transport: "streamable-http",
           headers: {
             Authorization: "Bearer ${WEALTHFOLIO_TOKEN}",
             "X-WF-Profile-Id": "YOUR_WEALTHFOLIO_PROFILE_UUID",
           },
         },
       },
     },
   }
   ```

   On the shared Supervisor network, use
   `http://local-wealthfolio:8088/mcp` for a local apps installation. For a
   repository installation via the exact URL above, use
   `http://c432b2ce-wealthfolio:8088/mcp`. For other repository URLs, take
   the installed app ID reported by `ha apps list` and replace underscores with
   hyphens. The internal port is always `8088`, even with no host port mapping.
4. From the OpenClaw environment, run `openclaw mcp probe wealthfolio`.
   Check the returned tools. For example, `get_accounts` is available with
   the Accounts read scope. Tool calls appear in Wealthfolio's audit log.

To grant write permissions, adjust the token with **Edit permissions** and
refresh the OpenClaw connection so it discovers the updated tools. Use the
narrowest scopes and a separate, short-lived token for write access.

When both the host port and MCP are enabled, `/mcp` is also available on that
host port. An OpenClaw Gateway outside HAOS can use the private HTTPS origin
with a `/mcp` suffix. To keep MCP on the Supervisor network with web access
through your own reverse proxy, expose only the proxy and block `/mcp` there.
Keep the direct host port restricted to the private network or firewall it
from other clients. Plain HTTP carries passwords, cookies and tokens without
transport encryption.

## IBKR Sync and upstream features

The wrapper uses the full upstream web build. Investment accounts,
multi-currency activities, stocks, ETFs, support for listed options, CSV import,
extensions, custom market-data providers, and the native AI assistant use
Wealthfolio's own implementation. Market data availability, including specific
ETPs and options, depends on the selected provider. Desktop-only features
follow upstream web edition limitations.

[IBKR Sync](https://github.com/AleksandrZhukov/wealthfolio-ibkr-sync) is a
Wealthfolio community extension. Download the release ZIP, then use
**Settings → Add-ons** inside Wealthfolio to install it. IBKR Sync 2.0.2
requires Wealthfolio 3.13 or newer. Follow the extension's configuration to
import a Flex CSV or allow its documented IBKR host and enter the Flex token
and Query ID inside Wealthfolio. The extension requests those statements
directly from IBKR. The optional paid Wealthfolio Connect service is separate.

The wrapper adds no portfolio-data integrations. Configured market data and
broker connections use their upstream services. The built-in AI assistant can
use a local provider such as Ollama. A cloud AI provider configured in
Wealthfolio or OpenClaw can receive data submitted to it.

## Data, backup and rollback

- The entire installation lives under `/data/wealthfolio`, including the
  profile registry, profile databases, extensions, backups and
  `server.key`. The server runs as upstream UID/GID 1000. The wrapper creates the
  key on first startup and refuses to replace it when an existing installation
  is missing that key.
- SQLCipher is required for newly created databases. The server key is stored
  with mode `0600` in the private add-on directory. Treat a full backup as
  sensitive because it contains both the key and data.
- Use Home Assistant's backup screen and include this app. Supervisor's
  **cold backup** stops the app for the archive. Keep the entire private data
  directory together with its database sidecars, including WAL files where
  present. Keep the local app source or prebuilt bundle separately for
  reinstalling a local app on a fresh instance.
- Before an upgrade, take a cold backup and retain the previous app release.
  Upstream may migrate the SQLite schema during profile startup. If an upgrade
  fails, restore the pre-upgrade app backup and the same app version as a unit.
  Avoid starting an older binary against migrated data.
- To migrate from another Wealthfolio deployment, use the upstream export or
  portable-backup flow supported by your source version. Keep a separate backup
  before moving data. Directly copying an old database into this directory can
  omit its associated keys and profile data.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Startup reports invalid options | Verify the whole Argon2id hash was pasted, including dollar signs, and each allowed origin is an HTTP(S) origin. |
| Missing server key | Restore `server.key` and the data from the same backup. |
| No Open Web UI button | Assign a host port to `8088/tcp` and save. |
| Login succeeds but profiles fail behind HTTPS | Preserve the public `Host` or add the exact browser origin, and forward the HTTPS scheme. |
| MCP returns 404 or 405 | Enable native MCP and restart, and verify that the reverse proxy passes `/mcp`. |
| MCP returns 401 | Check the Bearer token, its expiry, and its profile ID. |
| OpenClaw cannot resolve the host | Check that its Gateway is on the Supervisor network, and use the exact installed app ID to form the hostname. |

## Validation and release

CI builds and tests both architectures. Its container tests cover configuration,
login, direct frontend files and SPA routes, profile access and SSE, extension
and secret persistence, cold copy and restore, and a real scoped MCP tool call.
An update PR tests the previously published package against the new image using
the same persistent storage. The initial package has no published baseline.

Before promoting the app from experimental, verify the store installation,
port mapping and options UI, app startup and actual backup and restore on a
test HAOS system. Check the browser over the intended HTTPS origin, OpenClaw
DNS and authentication from its HA app, and Flex Query with a disposable broker
fixture. The container restore test exercises the data but does not run
Supervisor's backup service.

The scheduled updater checks for stable upstream releases and opens a coordinated
PR with the upstream image digest, add-on version and changelog. It merges only
after complete CI passes for the same commit against the unchanged base.
Maintainers can run **Release Wealthfolio** on the default branch to rerun CI,
publish the two tested images as one GHCR tag and attach the prebuilt app
configuration to a GitHub Release. GHCR installation requires a package visible
to the target Supervisor.
