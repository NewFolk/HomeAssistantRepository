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
            docker("network", "create", "--internal", "--subnet", "172.30.32.0/24", network)
            for name in (volume, restored):
                docker("volume", "create", name)
            docker("create", "--name", mock, "--publish", "127.0.0.1::8001",
                   "--entrypoint", "python3", image, "/tmp/provider.py")
            docker("network", "connect", "--ip", "172.30.32.2", "--alias", "provider", network, mock)
            for script in ("provider.py", "client.py", "supervisor.py"):
                docker("cp", tests / script, f"{mock}:/tmp/{script}")
            docker("start", mock)
            docker("exec", "-d", mock, "python3", "/tmp/supervisor.py")
            for mode, candidate, storage in (
                ("seed", baseline or image, volume),
                ("recreate", image, volume),
                ("restore", image, restored),
                ("tei", image, restored),
                ("cohere", image, restored),
            ):
                options["mcp_enabled"] = mode in ("seed", "recreate", "restore")
                # All fixture routes return identical vectors. Only change providers after restore.
                if mode == "tei":
                    options.update(embeddings_provider="tei", embeddings_base_url="http://provider:8000/embedding",
                                   reranker_provider="tei", reranker_base_url="http://provider:8000/ranking")
                elif mode == "cohere":
                    options.update(reranker_provider="cohere", reranker_model="fixture-model",
                                   reranker_api_key="fixture-rank", reranker_base_url="http://provider:8000/custom/v2/rerank")
                config.write_text(json.dumps(options))
                docker("create", "--init", "--name", app, "--network", network, "--network-alias", "memory",
                       "--volume", f"{storage}:/data", candidate)
                if mode != "restore":
                    docker("cp", config, f"{app}:/data/options.json")
                docker("cp", config, f"{mock}:/tmp/options.json")
                docker("start", app)
                docker("exec", mock, "python3", "/tmp/client.py", mode)
                if mode == "tei":
                    docker("exec", mock, "test", "-f", "/tmp/tei-embedding")
                    docker("exec", mock, "test", "-f", "/tmp/tei-rerank")
                if mode == "cohere":
                    docker("exec", mock, "test", "-f", "/tmp/cohere-rerank")
                if mode == "recreate":
                    from ingress import check_ingress
                    address = docker("port", mock, "8001/tcp", capture_output=True, text=True).stdout.strip()
                    check_ingress("http://" + address, options["ui_key"])
                    docker("run", "--rm", "--network", network, "--entrypoint", "python3", image, "-c",
                           "import http.client; c = http.client.HTTPConnection('memory', 8099); "
                           "c.request('GET', '/api/banks', headers={'X-Forwarded-For': '172.30.32.2', "
                           "'X-Forwarded-Prefix': '/api/hassio_ingress/test-session'}); "
                           "assert c.getresponse().status == 403")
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
