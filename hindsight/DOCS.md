# Install and operate Hindsight

## First start

1. Install **Hindsight** from the NewFolk repository in the Home Assistant app
   store. The Supervisor builds the app from the pinned upstream slim image.
2. In **Configuration**, create two different random secrets with a password
   manager. Set `api_key` for REST/MCP and `ui_key` for the administrator.
   Use at least 32 characters each and a printable ASCII token for the API.
3. Choose a language model and an embedding service. With the defaults, set
   `llm_api_key` to an OpenAI API key with access to both configured models.
   For an entirely self-hosted setup, use the example below. Model services
   receive the texts they process. Check their retention terms before adding
   private material.
4. Leave both host ports disabled for normal Home Assistant use. Start the
   app, wait for the Control Plane to become ready and select **Open Web UI**.
   Sign in with `ui_key`. The app uses Home Assistant Ingress and the native
   Hindsight login. Enable **Show in sidebar** for quick access.
5. Create a test bank, open its Documents view and reload the page. Enable
   **Start on boot** and **Watchdog** once startup succeeds.

When upgrading from 0.1.0 or 0.1.1, keep both keys and existing model settings.
Reload the Home Assistant frontend after updating. A stale link containing
`None` belongs to the old direct-port configuration. Use **Open Web UI**
from the updated app page.

Ingress accepts only the Supervisor on internal port 8099. It adapts the
upstream Next.js paths and scopes the UI cookie to the Ingress path.
For another HA app, use the internal hostname shown on the app info page
with port 8888. Optional host mappings expose HTTP for REST/MCP (8888)
or the standalone UI (9999). They bypass the HA session and still require
the corresponding Hindsight key. For remote direct access use a private
tunnel or a trusted HTTPS proxy with a dedicated hostname.

## Required settings by provider

Supervisor checks individual fields. Saving the form can still leave an
incomplete combination. At startup the app lists configuration errors together
in **Log** before launching PostgreSQL, the API or Ingress. Correct the named
fields in **Configuration**, save and start again. A successful preflight
does not check model availability, permissions or network connectivity.

| Selection | What to set |
| --- | --- |
| Every installation | Different `api_key` and `ui_key`, at least 32 characters each. Use printable ASCII without spaces for `api_key`. |
| Hosted or OpenAI-compatible LLM | `llm_model` and `llm_api_key`. For a custom service set `llm_base_url`. Use `local` for a keyless OpenAI-compatible endpoint. |
| Ollama | `llm_model` and `llm_base_url` ending in `/v1`. Set `llm_api_key` only if the service requires one. |
| OpenAI-compatible embeddings | `embeddings_model` and, for a custom API, `embeddings_base_url`. Supply `embeddings_api_key` unless the LLM also uses `openai` at the same endpoint. |
| TEI embeddings | `embeddings_base_url` pointing to the server root. Leave the default embedding model field unchanged. |
| RRF | No reranking settings required. |
| TEI reranking | `reranker_base_url` pointing to the reranker server root. |
| Cohere reranking | `reranker_model` and `reranker_api_key`. Leave `reranker_base_url` empty for hosted Cohere. For compatible servers use the **full** request URL, for example `https://inference.example.org/v2/rerank`. |

Use HTTP(S) endpoints without embedded credentials. Review URLs and clear old
keys before switching services. TEI chooses its models on the server and
receives no provider key from the app. Use a trusted network for these calls.

## Choose models

| Operation | Default | Other supported setups |
| --- | --- | --- |
| Extract facts, consolidate, reflect | OpenAI `gpt-4o-mini` | Select Anthropic, Gemini, Groq, OpenRouter, Ollama or an OpenAI-compatible endpoint. Set the corresponding model, key and base URL as needed. |
| Embed text and queries | OpenAI `text-embedding-3-small` | OpenAI-compatible embeddings with an independent model/key/URL, or a TEI embedding server. |
| Rank recall candidates | Hindsight RRF (reciprocal rank fusion) | A TEI reranker or a Cohere-compatible reranking service. See the required settings above. |

The slim image runs retrieval, the worker and PostgreSQL on HA. Inference runs
at the endpoints you configure. RRF keeps the fused ordering across retrieval
methods without an additional model call. Knowledge banks use the upstream
text embedding mode. Size the host for the database, indexes and upload volume
as well as the app processes. The package limits the worker to three slots and
the LLM to four concurrent calls. Monitor HA memory and free disk space during
the first representative import. [Upstream sizing and installation](https://hindsight.ai/oss/developer/installation)

### Russian, English and German

Hindsight asks the extraction LLM to preserve the input language.
Check the extracted facts and specify the desired language and format in
Reflect requests. Language preservation and cross-language retrieval depend
on the models and the input.

The upstream full image's default small BGE embedder targets English. Its default
`hs-rerank-1` language list includes English and German and omits Russian.
Here the default embedder supports multilingual retrieval. Native PostgreSQL
text search uses the `simple` dictionary to preserve words across scripts.
It has no Russian or German stemming. Semantic vectors supply cross-language
matches. [Hindsight multilingual guide](https://hindsight.ai/oss/developer/multilingual)
and [OpenAI embedding evaluation](https://openai.com/index/new-embedding-models-and-api-updates/).

In a small CPU check, nine synthetic household notes in English, German and
Russian were queried in another language. With cosine similarity, the correct
note ranked first for 9 of 9 queries using multilingual MiniLM and 1 of 9
using English BGE-small. This tests the embedding step on short texts only.
It does not measure extraction, hybrid recall or reranking on your data.

For multilingual retrieval on your own inference host, serve `BAAI/bge-m3`
for embeddings and optionally `BAAI/bge-reranker-v2-m3` on a second endpoint.
A smaller CPU option is `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
Choose the embedding model before loading a production bank. A change of model
can make existing vectors incomparable even when both models emit the same
dimension. Test on a separate instance and re-ingest source documents into a
fresh store before switching. [BGE-M3](https://huggingface.co/BAAI/bge-m3),
[reranker](https://huggingface.co/BAAI/bge-reranker-v2-m3) and
[MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).

Example settings for an Ollama language model and two external TEI servers.
Replace the host, ports and LLM model with ones available on your network.
Keep the two app access keys in the HA form. TEI selects models server-side.
`localhost` inside the app is the Hindsight container.

```yaml
llm_provider: ollama
llm_model: gemma3:12b
llm_base_url: http://inference.lan:11434/v1
embeddings_provider: tei
embeddings_base_url: http://inference.lan:8080
reranker_provider: tei
reranker_base_url: http://inference.lan:8081
```

With two different OpenAI-compatible endpoints, specify `embeddings_api_key`
separately. For a keyless embedding endpoint use the placeholder `local`.
The app shares the LLM key only when both settings point to the same OpenAI
endpoint. [Upstream model settings](https://hindsight.ai/oss/developer/configuration)

## Connect a trusted client

- REST uses `http://<app-hostname>:8888/v1/default/banks`. Send
  `Authorization: Bearer <api_key>` with each memory operation.
- For streamable HTTP MCP use `http://<app-hostname>:8888/mcp/<bank-id>/`
  and the same bearer header. Use a separately authenticated HTTPS gateway
  when a client cannot attach the header. Turning off `mcp_enabled` and
  restarting removes MCP while REST and the UI stay available.
- The UI session uses its own key. Both keys work independently of HA login.
  Rotate a key in HA options and restart. Update the clients that use it.
  Public diagnostic endpoints such as `/health` are accessible on the app network.

The built-in API-key extension grants one trusted tenant access to **all
banks**. The bank in an MCP URL selects the working context. A holder of the
same bearer key can select another bank or access REST. For mutually untrusted
clients, enforce bank and operation permissions in a gateway before sharing
access, or use separate instances. Keep the upstream key at that trust boundary.
[Hindsight extensions](https://hindsight.ai/oss/developer/extensions) and
[MCP server](https://hindsight.ai/oss/developer/mcp-server).

A shared project bank can hold decisions from several assistants. Supply a
stable document ID, the originating client, the actual author/actor and a
project tag with each retained item. For example, a Codex change reported by
OpenClaw can carry `source:openclaw` and `actor:codex`. Write clients should
retain deliberately selected facts and decisions. A conversation enters
memory when a connected client sends it to Hindsight.

## Backup, restore and upgrade

The Supervisor mounts the app's private `/data`. The service runs as the
upstream `hindsight` user with its home at `/data/hindsight`. The complete pg0
instance lives under `.pg0` there. PostgreSQL listens on loopback. Native
uploaded files are stored in the database. No separate database add-on or
shared HA configuration directory is required.

1. In HA **Settings → System → Backups**, include Hindsight in a backup.
   The package requests a cold backup. Allow ongoing work to finish and expect
   the service to pause briefly. Store an encrypted copy and its recovery key
   separately. The backup includes memories, uploaded material and app secrets.
2. Before an upgrade, record a known document ID and a query that retrieves it.
   Create a backup. Apply the app update and wait for startup and migrations.
3. For recovery, restore the Hindsight app and its data from the same backup
   using HA. Prefer a separate test system for a restore drill. Check the
   restored model endpoints, login and client keys. Open the bank and recall the
   known document. Only then resume writes. Keep the backup until verified.
4. To roll back a schema-changing update, restore the matching previous app
   version and its pre-upgrade data together. Starting an older image on a
   database already migrated by a newer release can fail.

[Update Hindsight](https://github.com/NewFolk/HomeAssistantRepository/actions/workflows/update-hindsight.yaml)
runs daily at 07:53 UTC and supports manual runs. For a newer stable upstream
release, including a major release, it pins the slim image by digest, bumps
the app version and opens a PR with release notes. The workflow merges only
after full CI passes for the same commit against an unchanged main branch.
This includes native amd64 and aarch64 upgrades on populated volumes. Home
Assistant controls installation of the published version. Test a protected
HA backup restore on a separate system before entrusting important data.

## Acceptance on Home Assistant OS

Use a disposable bank first. With both host ports disabled, select **Open
Web UI**, check that a wrong key is rejected and sign in with the UI key.
Open a bank, navigate to Documents and reload the page. Confirm that the
document list loads and that logging out requires signing in again. From a
trusted client verify that REST rejects a wrong key and that MCP can recall
a known document after a restart. Repeat the check on a separate system
restored from a protected HA backup before moving important records.

For model evaluation, retain several short facts in Russian, English
and German, including two plausible but different project decisions. Ask about
each decision in another language, inspect the retrieved document IDs and
check the actor/source tags. Compare RRF and a multilingual reranker with the
same questions.
