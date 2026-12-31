# Changelog

## 0.1.3

- Mark Hindsight stable in the Home Assistant store and document daily automatic release checks.
- Keep the existing upstream image, settings, network access and storage layout.

## 0.1.2

- Report missing provider settings, invalid endpoints and duplicate app keys together before starting services.
- Explain TEI, Cohere and shared OpenAI credentials in the Home Assistant form and installation guide.
- Extend release checks for provider routing, Ingress sessions and MCP recall.

## 0.1.1

- Open the Control Plane through Home Assistant Ingress with the native UI login, even when both host ports are disabled.
- Require API and UI keys of at least 32 characters in the Supervisor configuration form.

## 0.1.0

- Package the official Hindsight 1.4.1 slim image with the Control Plane, REST API, MCP and embedded PostgreSQL.
- Require separate UI and API credentials, make host ports opt-in and persist state in cold Home Assistant backups.
- Support multilingual embeddings and optional remote reranking without loading model weights on the HA host.
