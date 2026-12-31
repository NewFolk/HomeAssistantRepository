# Changelog

## 0.1.1

- Open the Control Plane through Home Assistant Ingress with the native UI login, even when both host ports are disabled.
- Require API and UI keys of at least 32 characters in the Supervisor configuration form.

## 0.1.0

- Package the official Hindsight 1.4.1 slim image with the Control Plane, REST API, MCP and embedded PostgreSQL.
- Require separate UI and API credentials, make host ports opt-in and persist state in cold Home Assistant backups.
- Support multilingual embeddings and optional remote reranking without loading model weights on the HA host.
