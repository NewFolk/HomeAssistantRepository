# Changelog

## 0.1.0

- Package the official Hindsight 1.4.1 slim image with the Control Plane, REST API, MCP and embedded PostgreSQL.
- Require separate UI and API credentials, make host ports opt-in and persist state in cold Home Assistant backups.
- Support multilingual embeddings and optional remote reranking without loading model weights on the HA host.
