# Hindsight for Home Assistant

Hindsight gives AI clients persistent memory organized into banks. The app runs
the upstream API, worker, Control Plane and embedded PostgreSQL on amd64 and
aarch64. The slim image delegates model inference to services you select.

Start with the [installation and recovery guide](DOCS.md). Configure separate
UI and client credentials before the first start. Open the UI through Home
Assistant Ingress and sign in with the UI key. The HA host publishes neither
port until you enable one in the Network settings.

The app remains experimental pending a full Home Assistant backup restore
drill. After an update, verify the Ingress login, open a bank, reload its
Documents view and check a known memory through your client. See [Hindsight](https://hindsight.ai/oss/) and
[packaging credits](NOTICE.md).
