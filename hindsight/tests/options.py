"""Use the repository's pinned Supervisor options fixture and verify the launcher contract."""

from pathlib import Path
import runpy

import voluptuous as vol
import yaml

root = Path(__file__).resolve().parents[2]
validate = runpy.run_path(str(root / "openlist/tests/supervisor-options.py"))["validate"]
config = yaml.safe_load((root / "hindsight/config.yaml").read_text())
valid = dict(config["options"], api_key="a" * 32, ui_key="b" * 32)
assert validate(valid, config["schema"]) == valid
for name in ("api_key", "ui_key"):
    for value in (None, "", "x" * 31):
        options = valid.copy()
        if value is None:
            del options[name]
        else:
            options[name] = value
        try:
            validate(options, config["schema"])
        except vol.Invalid:
            continue
        raise AssertionError(f"Supervisor accepted missing or short {name}")

# Supervisor has no cross-field constraints. Exercise the launcher's second
# validation pass on the values that the real Supervisor schema accepts.
environment = runpy.run_path(str(root / "hindsight/run.py"))["environment"]
translations = yaml.safe_load((root / "hindsight/translations/en.yaml").read_text())
assert translations["configuration"].keys() == config["schema"].keys()


def configure(**overrides):
    options = dict(valid, llm_api_key="fixture-llm")
    options.update(overrides)
    return environment(validate(options, config["schema"]))


def reject(*expected, **overrides):
    try:
        configure(**overrides)
    except ValueError as error:
        message = str(error)
        for field in expected:
            assert field in message, field
        for secret in (valid["api_key"], valid["ui_key"], "fixture-llm", "private-value"):
            assert secret not in message
        return
    raise AssertionError(f"Launcher accepted invalid configuration for {expected}")


reject("ui_key", "api_key", "embeddings_base_url", "reranker_model", "reranker_api_key",
       ui_key=valid["api_key"], embeddings_provider="tei", reranker_provider="cohere")
reject("llm_base_url", "reranker_base_url", llm_provider="ollama",
       embeddings_api_key="local", reranker_provider="tei")
reject("api_key", api_key="x " * 32)
reject("llm_model", llm_model="   ")
reject("llm_api_key", llm_api_key="  ")
reject("embeddings_api_key", llm_provider="anthropic")
reject("embeddings_api_key", embeddings_base_url="https://other.example.org/v1")
reject("embeddings_api_key", llm_base_url="https://other.example.org/v1")
reject("embeddings_base_url", embeddings_base_url="https://user:private-value@example.org/v1")
reject("reranker_base_url", reranker_provider="tei", reranker_base_url="ftp://example.org")

embed_key = "HINDSIGHT_API_EMBEDDINGS_OPENAI_API_KEY"
assert configure()[embed_key] == "fixture-llm"
url = "https://other.example.org/v1"
assert configure(llm_base_url=url, embeddings_base_url=url + "/")[embed_key] == "fixture-llm"
assert configure(embeddings_api_key="separate")[embed_key] == "separate"
assert configure(embeddings_base_url=url, embeddings_api_key="local")[embed_key] == "local"

local = configure(llm_provider="ollama", llm_api_key="", llm_base_url=url,
                  embeddings_provider="tei", embeddings_base_url="http://example.org:8080",
                  reranker_provider="tei", reranker_base_url="http://example.org:8081",
                  embeddings_api_key="unused", reranker_api_key="unused", reranker_model="unused")
assert "unused" not in local.values() and embed_key not in local and "HINDSIGHT_API_LLM_API_KEY" not in local
assert local["HINDSIGHT_API_EMBEDDINGS_TEI_URL"] == "http://example.org:8080"
assert local["HINDSIGHT_API_RERANKER_TEI_URL"] == "http://example.org:8081"
cohere = configure(reranker_provider="cohere", reranker_model="fixture", reranker_api_key="rank")
assert cohere["HINDSIGHT_API_RERANKER_COHERE_API_KEY"] == "rank"
assert "HINDSIGHT_API_RERANKER_COHERE_BASE_URL" not in cohere
