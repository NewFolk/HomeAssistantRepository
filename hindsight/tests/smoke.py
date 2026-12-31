"""Run an offline install, cold restore and optional previous-image upgrade."""

import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import uuid


def docker(*args, check=True, **kwargs):
    return subprocess.run(["docker", *map(str, args)], check=check, **kwargs)


def main(image, baseline=None):
    prefix = "hindsight-test-" + uuid.uuid4().hex[:12]
    network, app, mock = prefix, prefix + "-app", prefix + "-provider"
    volume, restored = prefix + "-data", prefix + "-restored"
    tests = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp) / "options.json"
        options = {
            "api_key": secrets.token_hex(24), "ui_key": secrets.token_hex(24), "mcp_enabled": True,
            "llm_provider": "openai", "llm_model": "fixture", "llm_api_key": "local",
            "llm_base_url": "http://provider:8000/v1", "embeddings_provider": "openai",
            "embeddings_model": "fixture", "embeddings_base_url": "http://provider:8000/v1",
            "reranker_provider": "rrf",
        }
        try:
            docker("network", "create", "--internal", network)
            for name in (volume, restored):
                docker("volume", "create", name)
            docker("create", "--name", mock, "--network", network, "--network-alias", "provider",
                   "--entrypoint", "python3", image, "/tmp/provider.py")
            for script in ("provider.py", "client.py"):
                docker("cp", tests / script, f"{mock}:/tmp/{script}")
            docker("start", mock)
            for mode, candidate, storage in (("seed", baseline or image, volume),
                                             ("recreate", image, volume), ("restore", image, restored)):
                options["mcp_enabled"] = mode == "seed"
                config.write_text(json.dumps(options))
                docker("create", "--init", "--name", app, "--network", network, "--network-alias", "memory",
                       "--volume", f"{storage}:/data", candidate)
                if mode != "restore":
                    docker("cp", config, f"{app}:/data/options.json")
                docker("cp", config, f"{mock}:/tmp/options.json")
                docker("start", app)
                docker("exec", mock, "python3", "/tmp/client.py", mode)
                docker("stop", "--timeout", "75", app)
                status = docker("inspect", "-f", "{{.State.ExitCode}}", app, capture_output=True, text=True)
                assert status.stdout.strip() == "0", f"Unclean shutdown: {status.stdout.strip()}"
                logs = docker("logs", app, capture_output=True, text=True)
                for key in ("api_key", "ui_key"):
                    if options[key] in logs.stdout + logs.stderr:
                        raise ValueError(f"{key} appeared in application logs")
                docker("rm", app)
                if mode == "recreate":
                    # Simulate the stopped /data archive boundary used by a cold HA backup.
                    docker("run", "--rm", "--network", "none", "-v", f"{volume}:/source:ro",
                           "-v", f"{restored}:/restore", "--entrypoint", "bash", image,
                           "-euo", "pipefail", "-c", "tar -C /source -cf - . | tar -C /restore -xpf -")
        except Exception:
            log = docker("logs", "--tail", "100", app, capture_output=True, text=True, check=False)
            diagnostic = log.stdout + log.stderr
            for key in ("api_key", "ui_key"):
                diagnostic = diagnostic.replace(options[key], "[redacted]")
            print(diagnostic, file=sys.stderr)
            raise
        finally:
            docker("rm", "-f", app, mock, check=False, capture_output=True)
            docker("volume", "rm", volume, restored, check=False)
            docker("network", "rm", network, check=False)


if __name__ == "__main__":
    main(*sys.argv[1:])
