"""Translate Supervisor options, then run the upstream launcher as its service user."""

import json
import os
from pathlib import Path
import pwd
import sys
from urllib.parse import urlsplit


def environment(options):
    errors = []

    def required(name, reason=""):
        value = options.get(name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"Set {name}{reason}.")
            return ""
        return value

    def endpoint(name, reason=""):
        value = required(name, reason) if reason else options.get(name)
        if not value:
            return ""
        try:
            url = urlsplit(value)
            if (url.scheme in ("http", "https") and url.hostname and url.username is None
                    and url.port != 0 and not url.fragment and not any(c.isspace() for c in value)):
                return value
        except ValueError:
            pass
        errors.append(f"Use an HTTP(S) URL without embedded credentials or fragments for {name}.")
        return ""

    api_key = required("api_key")
    ui_key = required("ui_key")
    if api_key and ui_key and api_key.strip() == ui_key.strip():
        errors.append("Use different secrets for api_key and ui_key.")
    for name, value in (("api_key", api_key), ("ui_key", ui_key)):
        if value and len(value.strip()) < 32:
            errors.append(f"Use at least 32 characters for {name}.")
    if any(not 33 <= ord(c) <= 126 for c in api_key):
        errors.append("Use printable ASCII without spaces for api_key (HTTP bearer token).")

    llm = required("llm_provider")
    embeddings = required("embeddings_provider")
    reranker = required("reranker_provider")
    llm_url = endpoint("llm_base_url", " for Ollama on another host" if llm == "ollama" else "")
    llm_key = options.get("llm_api_key") if llm == "ollama" else required("llm_api_key", " for this LLM")
    env = {
        "HINDSIGHT_CP_ACCESS_KEY": ui_key,
        "HINDSIGHT_CP_DATAPLANE_API_KEY": api_key,
        "HINDSIGHT_API_TENANT_API_KEY": api_key,
        "HINDSIGHT_API_MCP_ENABLED": str(options["mcp_enabled"]).lower(),
        "HINDSIGHT_API_LLM_PROVIDER": llm,
        "HINDSIGHT_API_LLM_MODEL": required("llm_model"),
        "HINDSIGHT_API_EMBEDDINGS_PROVIDER": embeddings,
        "HINDSIGHT_API_RERANKER_PROVIDER": reranker,
    }
    if llm_url:
        env["HINDSIGHT_API_LLM_BASE_URL"] = llm_url
    if llm_key:
        env["HINDSIGHT_API_LLM_API_KEY"] = llm_key

    if embeddings == "tei":
        env["HINDSIGHT_API_EMBEDDINGS_TEI_URL"] = endpoint("embeddings_base_url", " for TEI embeddings")
    elif embeddings == "openai":
        env["HINDSIGHT_API_EMBEDDINGS_OPENAI_MODEL"] = required("embeddings_model")
        embed_url = endpoint("embeddings_base_url")
        if embed_url:
            env["HINDSIGHT_API_EMBEDDINGS_OPENAI_BASE_URL"] = embed_url
        default = "https://api.openai.com/v1"
        same_endpoint = llm == "openai" and (llm_url or default).rstrip("/") == (embed_url or default).rstrip("/")
        if same_endpoint and not options.get("embeddings_api_key"):
            key = llm_key
        else:
            key = required("embeddings_api_key", " for this embedding endpoint (use 'local' if keyless)")
        env["HINDSIGHT_API_EMBEDDINGS_OPENAI_API_KEY"] = key
    else:
        errors.append("Choose openai or tei for embeddings_provider.")

    if reranker == "tei":
        env["HINDSIGHT_API_RERANKER_TEI_URL"] = endpoint("reranker_base_url", " for TEI reranking")
    elif reranker == "cohere":
        env["HINDSIGHT_API_RERANKER_COHERE_MODEL"] = required("reranker_model", " for Cohere")
        env["HINDSIGHT_API_RERANKER_COHERE_API_KEY"] = required("reranker_api_key", " for Cohere")
        rerank_url = endpoint("reranker_base_url")
        if rerank_url:
            env["HINDSIGHT_API_RERANKER_COHERE_BASE_URL"] = rerank_url
    elif reranker != "rrf":
        errors.append("Choose rrf, tei or cohere for reranker_provider.")

    if errors:
        raise ValueError("Check Home Assistant Configuration:\n- " + "\n- ".join(errors))
    return env


def main():
    data = Path("/data")
    with (data / "options.json").open() as source:
        env = environment(json.load(source))

    user = pwd.getpwnam("hindsight")
    # Supervisor owns /data. Grant traversal to the service group and give
    # the service a private home for pg0 and all other upstream state.
    os.chown(data, -1, user.pw_gid)
    data.chmod(data.stat().st_mode | 0o010)
    home = Path(user.pw_dir)
    home.mkdir(mode=0o700, exist_ok=True)
    if home.is_symlink() or not home.is_dir():
        raise ValueError("Invalid service home under /data.")
    os.chown(home, user.pw_uid, user.pw_gid)
    home.chmod(0o700)

    os.setgroups([])
    os.setgid(user.pw_gid)
    os.setuid(user.pw_uid)
    os.environ.pop("SUPERVISOR_TOKEN", None)
    os.environ.pop("HASSIO_TOKEN", None)
    os.environ.update(env, HOME=str(home), USER=user.pw_name, LOGNAME=user.pw_name)
    os.execv("/usr/local/bin/hindsight-ha", ["/usr/local/bin/hindsight-ha"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError) as error:
        sys.exit(f"Hindsight configuration error: {error}")
