# Changelog

## 0.1.2

- Update Wealthfolio from `3.14.0` to `3.14.1` with a pinned image digest.

## 0.1.1

- Update Wealthfolio from `3.13.1` to `3.14.0` with a pinned image digest.
- Require BusyBox, busybox-binsh and ssl_client `1.37.0-r35` or newer from Alpine 3.24.

## 0.1.0

- Package the official Wealthfolio 3.13.1 Linux image for amd64 and aarch64.
- Require native password authentication and keep the host TCP port disabled by default.
- Store encrypted profile databases, extensions and a persistent server key in the private add-on data directory.
- Enable scoped, audited native MCP on demand.
- Provide direct Web UI access at the root of its own origin.
