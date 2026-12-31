# Hindsight for Home Assistant

Hindsight gives AI clients persistent memory organized into banks. The app runs
the upstream API, worker, Control Plane and embedded PostgreSQL on amd64 and
aarch64. The slim image delegates model inference to services you select.

Start with the [installation and recovery guide](DOCS.md). Configure separate
UI and client credentials before the first start. The HA host publishes neither
port until you enable one in the Network settings.

Experimental until installation, backup and recovery have been exercised on
Home Assistant OS. See [Hindsight](https://hindsight.ai/oss/) and
[packaging credits](NOTICE.md).
