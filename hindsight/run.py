"""Translate Supervisor options, then run the upstream launcher as its service user."""

import json
import os
from pathlib import Path
import pwd
import sys


def environment(options):
    def required(name):
        value = options.get(name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Set {name} in the app configuration.")
        return value

    api_key = required("api_key")
    ui_key = required("ui_key")
    if min(len(ui_key.strip()), len(api_key.strip())) < 32 or api_key == ui_key:
        raise ValueError("Set distinct api_key and ui_key values of at least 32 characters.")
    if not api_key.isascii() or any(not 33 <= ord(c) <= 126 for c in api_key):
        raise ValueError("Use printable ASCII without spaces for api_key (HTTP bearer token).")

    env = {
        "HINDSIGHT_CP_ACCESS_KEY": ui_key,
        "HINDSIGHT_CP_DATAPLANE_API_KEY": api_key,
        "HINDSIGHT_API_TENANT_API_KEY": api_key,
        "HINDSIGHT_API_MCP_ENABLED": str(options["mcp_enabled"]).lower(),
        "HINDSIGHT_API_LLM_PROVIDER": required("llm_provider"),
        "HINDSIGHT_API_LLM_MODEL": required("llm_model"),
        "HINDSIGHT_API_EMBEDDINGS_PROVIDER": required("embeddings_provider"),
        "HINDSIGHT_API_RERANKER_PROVIDER": required("reranker_provider"),
    }
    for option in ("llm_api_key", "llm_base_url"):
        if options.get(option):
            env["HINDSIGHT_API_" + option.upper()] = options[option]

    if options["embeddings_provider"] == "tei":
        env["HINDSIGHT_API_EMBEDDINGS_TEI_URL"] = required("embeddings_base_url")
    else:
        env["HINDSIGHT_API_EMBEDDINGS_OPENAI_MODEL"] = required("embeddings_model")
        # Only share credentials for the same OpenAI-compatible endpoint.
        same_endpoint = options["llm_provider"] == "openai" and (
            options.get("llm_base_url") or "https://api.openai.com/v1"
        ).rstrip("/") == (options.get("embeddings_base_url") or "https://api.openai.com/v1").rstrip("/")
        key = options.get("embeddings_api_key") or (same_endpoint and options.get("llm_api_key"))
        if not key:
            raise ValueError("Set embeddings_api_key for the embedding endpoint (use 'local' for a keyless server).")
        env["HINDSIGHT_API_EMBEDDINGS_OPENAI_API_KEY"] = key
        if options.get("embeddings_base_url"):
            env["HINDSIGHT_API_EMBEDDINGS_OPENAI_BASE_URL"] = options["embeddings_base_url"]

    if options["reranker_provider"] == "tei":
        env["HINDSIGHT_API_RERANKER_TEI_URL"] = required("reranker_base_url")
    elif options["reranker_provider"] == "cohere":
        env["HINDSIGHT_API_RERANKER_COHERE_MODEL"] = required("reranker_model")
        env["HINDSIGHT_API_RERANKER_COHERE_API_KEY"] = required("reranker_api_key")
        if options.get("reranker_base_url"):
            env["HINDSIGHT_API_RERANKER_COHERE_BASE_URL"] = options["reranker_base_url"]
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
