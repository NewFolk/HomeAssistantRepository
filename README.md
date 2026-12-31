<p align="center">
  <img src="docs/assets/home-assistant-banner.jpg" alt="A compact home server in a calm, sunlit living space" width="100%">
</p>

<h1 align="center">Home Assistant Add-ons by NewFolk</h1>

<p align="center">
  Tools for AI agents, personal cloud storage and investment tracking,<br>
  packaged to run on your own Home Assistant OS instance.
</p>

<p align="center">
  <a href="https://github.com/NewFolk/HomeAssistantRepository/actions/workflows/lint.yaml"><img src="https://github.com/NewFolk/HomeAssistantRepository/actions/workflows/lint.yaml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://github.com/NewFolk/HomeAssistantRepository/commits/main/"><img src="https://img.shields.io/github/last-commit/NewFolk/HomeAssistantRepository/main?label=last%20update&amp;color=64748b" alt="Last update"></a>
  <a href="https://github.com/NewFolk/HomeAssistantRepository/stargazers"><img src="https://img.shields.io/github/stars/NewFolk/HomeAssistantRepository?style=flat&amp;color=64748b" alt="GitHub stars"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FNewFolk%2FHomeAssistantRepository"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Add this repository to Home Assistant"></a>
</p>

<p align="center">Open the link, confirm the repository in Home Assistant and choose an add-on below.</p>

## Available add-ons

| Add-on | What it offers | Availability | Home Assistant |
| :---: | --- | --- | :---: |
| <img src="google_workspace_mcp/icon.png" width="48" alt=""><br>**[Google Workspace MCP](google_workspace_mcp/README.md)** | Connect AI clients to Gmail, Calendar, Drive, Docs, Sheets and more through an OAuth-enabled MCP server running on HA.<br>[Documentation](google_workspace_mcp/DOCS.md) · [Changelog](google_workspace_mcp/CHANGELOG.md) | Stable<br>`amd64` · `aarch64` | [Open in HA](https://my.home-assistant.io/redirect/supervisor_app/?app=c432b2ce_google_workspace_mcp) |
| <img src="hindsight/icon.png" width="48" alt=""><br>**[Hindsight](hindsight/README.md)** | Persistent, shared AI agent memory with a web UI, REST API and MCP. Supports Ingress, HA backups and multilingual model services.<br>[Documentation](hindsight/DOCS.md) · [Changelog](hindsight/CHANGELOG.md) | Stable<br>`amd64` · `aarch64` | [Open in HA](https://my.home-assistant.io/redirect/supervisor_app/?app=c432b2ce_hindsight) |
| <img src="openlist/icon.png" width="48" alt=""><br>**[OpenList](openlist/README.md)** | Browse and share files across storage providers. Includes Ingress, optional administrator auto-login, persistent settings and access to `/share` and `/media`. The direct port is disabled by default.<br>[Documentation](openlist/DOCS.md) · [Changelog](openlist/CHANGELOG.md) | Experimental<br>`amd64`<br>Upstream `v4.2.10` | [Open in HA](https://my.home-assistant.io/redirect/supervisor_app/?app=c432b2ce_openlist) |
| <img src="wealthfolio/icon.png" width="48" alt=""><br>**[Wealthfolio](wealthfolio/README.md)** | Self-hosted investment tracking with native password login, encrypted SQLite storage and optional MCP access for OpenClaw.<br>[Documentation](wealthfolio/DOCS.md) · [Changelog](wealthfolio/CHANGELOG.md) | Experimental<br>`amd64` · `aarch64` | [Open in HA](https://my.home-assistant.io/redirect/supervisor_app/?app=c432b2ce_wealthfolio) |

## Installation

Use the **Add repository** button above once, then use an add-on's **Open in HA** link to open its store page. Select **Install** and follow the linked documentation to configure and start the service.

<details>
<summary>Manual repository setup</summary>

1. In Home Assistant, go to **Settings → Apps → Install app** (called **Add-ons → Add-on Store** in earlier versions).
2. Open the **⋮** menu and select **Repositories**.
3. Add the following URL.

   ```text
   https://github.com/NewFolk/HomeAssistantRepository
   ```

4. Find the add-ons under **Anton's Home Assistant Add-ons** in the store.

</details>

## Updates and support

Stable upstream releases (including major versions), Python runtime updates and Dependabot GitHub Actions updates are published automatically after the full CI suite passes. Failed tests block publication. Home Assistant manages installation of updates on your device.

For setup, backup and recovery instructions, see the documentation for each add-on. Keep OAuth credentials, API keys and other secrets in Home Assistant add-on options.

These are independent community packages of existing upstream applications. The add-on READMEs link to the original projects.

[Build and test history](https://github.com/NewFolk/HomeAssistantRepository/actions) · [Report an issue](https://github.com/NewFolk/HomeAssistantRepository/issues)
