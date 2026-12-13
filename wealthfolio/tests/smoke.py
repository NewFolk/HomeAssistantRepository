"""Exercise the actual package using only synthetic data and throwaway Docker resources."""

import base64
import http.cookiejar
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.request
import uuid
import zipfile


PASSWORD = "wealthfolio smoke fixture"
PASSWORD_HASH = "$argon2id$v=19$m=4096,t=3,p=1$cHVibGljLXNtb2tlLXRlc3Qtc2FsdA$JaF/4zgQJN6EL8qPI10CMyRUUqmWb84rJxJxjIp+14E"
ORIGIN = "https://wealthfolio.example.test"
PROFILE = "Synthetic portfolio"
ACCOUNT = "Synthetic brokerage"


def docker(*args, input=None, check=True):
    result = subprocess.run(
        ["docker", *args], input=input, capture_output=True, check=check
    )
    return result.stdout + result.stderr if args[0] == "logs" else result.stdout


class Client:
    def __init__(self, base):
        self.base = base
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self.scope = {}

    def request(self, path, body=None, *, status=200, headers=None, stream=False):
        request_headers = {**(headers or {})}
        if body is not None:
            request_headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self.base + path, headers=request_headers,
            data=json.dumps(body).encode() if body is not None else None,
        )
        try:
            response = self.opener.open(request, timeout=15)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            assert response.status == status, f"{path}: HTTP {response.status}, expected {status}"
            if stream:
                assert response.headers.get_content_type() == "text/event-stream"
                return response.headers
            return response.headers, response.read()

    def api(self, path, body=None, *, status=200, headers=None):
        _, data = self.request(
            "/api/v1" + path, body, status=status, headers={**self.scope, **(headers or {})}
        )
        return json.loads(data) if data and status < 400 else None

    def login(self):
        headers, _ = self.request("/api/v1/auth/login", {"password": PASSWORD})
        cookie = headers["Set-Cookie"]
        assert "HttpOnly" in cookie and "SameSite=" in cookie and "Path=/" in cookie

    def unlock(self, profile):
        session = self.api(
            "/profiles/unlock_profile", {"profileId": profile}, headers={"Origin": self.base}
        )
        self.scope = {"X-WF-Profile-Scope": session["scopeId"]}


def addon_zip():
    real_package = os.environ.get("WEALTHFOLIO_TEST_ADDON_ZIP")
    if real_package:
        return "ibkr-sync", Path(real_package).read_bytes()

    addon = io.BytesIO()
    with zipfile.ZipFile(addon, "w") as archive:
        archive.writestr("manifest.json", json.dumps({
            "id": "smoke-test",
            "name": "Smoke Test",
            "version": "1.0.0",
            "main": "addon.js",
        }))
        archive.writestr("addon.js", "export default {};")
    return "smoke-test", addon.getvalue()


def frontend(client):
    browser = {"Accept": "text/html"}
    _, home = client.request("/", headers=browser)
    assert b"<title>Wealthfolio</title>" in home
    _, route = client.request("/settings/general", headers=browser)
    assert route == home
    for extension, media in (("js", "javascript"), ("css", "text/css")):
        path = re.search(rb"""["'](/assets/[^"']+\.""" + extension.encode() + rb""")["']""", home)
        assert path, f"Missing frontend {extension} asset"
        headers, data = client.request(path[1].decode())
        assert media in headers.get_content_type() and data
    # Ingress strips its prefix before forwarding; a browser still resolves
    # these root-absolute assets outside the Ingress URL.
    assert b'"/splash.css"' in home
    headers, _ = client.request("/api/v1/healthz", headers={"Origin": ORIGIN})
    assert headers["Access-Control-Allow-Origin"] == ORIGIN
    headers, _ = client.request("/api/v1/healthz", headers={"Origin": "https://unknown.example.test"})
    assert headers["Access-Control-Allow-Origin"] is None


def mcp(client, token, profile):
    headers = {
        "Accept": "application/json, text/event-stream",
        "Authorization": f"Bearer {token}",
        "X-WF-Profile-Id": profile,
        "MCP-Protocol-Version": "2025-03-26",
    }

    def send(method, params=None, request_id=1, status=200):
        message = {"jsonrpc": "2.0", "method": method}
        if request_id is not None:
            message["id"] = request_id
        if params:
            message["params"] = params
        response = urllib.request.Request(
            client.base + "/mcp",
            headers={**headers, "Content-Type": "application/json"},
            data=json.dumps(message).encode(),
        )
        with urllib.request.urlopen(response, timeout=15) as result:
            assert result.status == status
            if status == 202:
                return None
            if result.headers.get_content_type() == "text/event-stream":
                payload = next(
                    line[5:] for line in result if line.startswith(b"data:") and line[5:].strip()
                )
                reply = json.loads(payload)
            else:
                reply = json.load(result)
            assert "result" in reply, f"MCP {method} returned an error"
            return result.headers, reply["result"]

    response_headers, _ = send("initialize", {
        "protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "wealthfolio-smoke", "version": "1.0"},
    })
    if session_id := response_headers.get("Mcp-Session-Id"):
        headers["Mcp-Session-Id"] = session_id
    send("notifications/initialized", request_id=None, status=202)
    _, catalog = send("tools/list", request_id=2)
    tool_names = {tool["name"] for tool in catalog["tools"]}
    assert "get_accounts" in tool_names
    assert "commit_account_change" not in tool_names
    _, result = send("tools/call", {"name": "get_accounts", "arguments": {}}, request_id=3)
    assert not result.get("isError") and ACCOUNT in json.dumps(result)


def openclaw_probe(client, token, profile):
    """Optionally verify OpenClaw without using the operator's gateway state."""
    executable = os.environ.get("WEALTHFOLIO_TEST_OPENCLAW")
    if not executable:
        return
    with tempfile.TemporaryDirectory() as state:
        config = Path(state) / "openclaw.json"
        config.write_text(json.dumps({"mcp": {"servers": {"wealthfolio": {
            "url": client.base + "/mcp",
            "transport": "streamable-http",
            "headers": {
                "Authorization": "Bearer ${WEALTHFOLIO_TOKEN}",
                "X-WF-Profile-Id": profile,
            },
        }}}}))
        result = subprocess.run(
            [executable, "mcp", "probe", "wealthfolio", "--json"], cwd=state,
            env={**os.environ, "OPENCLAW_STATE_DIR": state,
                 "OPENCLAW_CONFIG_PATH": str(config), "WEALTHFOLIO_TOKEN": token},
            capture_output=True, timeout=60, check=True,
        )
        assert "get_accounts" in json.dumps(json.loads(result.stdout))


def main(image, baseline=None):
    suffix = f"wealthfolio-test-{uuid.uuid4().hex[:12]}"
    network = suffix
    name = suffix
    volume = suffix
    restored = f"{suffix}-restore"
    docker("network", "create", network)
    try:
        for target in (volume, restored):
            docker("volume", "create", target)

        def volume_command(target, command, *, input=None):
            return docker(
                "run", "--rm", "-i", "--network", "none", "-v", f"{target}:/data",
                "--entrypoint", "/bin/sh", image, "-ec", command, input=input,
            )

        def options(target, values):
            volume_command(target, "cat > /data/options.json", input=json.dumps(values).encode())

        def start(target, selected=image, *, listen=True):
            docker(
                "run", "-d", "--name", name, "--network", network, "--network-alias",
                "local-wealthfolio", "-p", "127.0.0.1::8088", "-v", f"{target}:/data", selected,
            )
            if listen:
                address = docker("port", name, "8088/tcp", check=False).decode().strip()
                if not address:
                    raise RuntimeError(docker("logs", name).decode())
                return Client("http://" + address)

        def ready(client):
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                try:
                    client.request("/api/v1/readyz")
                    return
                except (AssertionError, OSError):
                    if docker("inspect", "-f", "{{.State.Running}}", name).strip() == b"false":
                        raise RuntimeError(docker("logs", name).decode())
                    time.sleep(0.5)
            raise RuntimeError("Wealthfolio readiness timed out")

        def stop():
            docker("stop", "-t", "10", name)
            status = docker("inspect", "-f", "{{.State.ExitCode}}", name).strip()
            assert status in (b"0", b"143"), f"Unexpected exit on SIGTERM: {status!r}"
            docker("rm", name)

        for invalid in (
            {"password_hash": "invalid"},
            {"password_hash": PASSWORD_HASH, "allowed_origins": ["*"]},
            {"password_hash": PASSWORD_HASH, "mcp_enabled": "true"},
        ):
            options(volume, invalid)
            start(volume, listen=False)
            assert docker("wait", name).strip() == b"1"
            assert b"Invalid options" in docker("logs", name)
            docker("rm", name)
        volume_command(volume, "test ! -e /data/wealthfolio")

        valid = {"password_hash": PASSWORD_HASH, "allowed_origins": [ORIGIN]}
        options(volume, valid)
        client = start(volume, baseline or image)
        ready(client)
        frontend(client)
        client.api("/accounts", status=401)
        client.api("/auth/login", {"password": "invalid"}, status=401)
        client.request("/mcp", status=404)
        client.login()
        profile = client.api("/profiles/create_profile", {"name": PROFILE, "avatarId": "default"})["id"]
        client.unlock(profile)
        client.request("/api/v1/events/stream", headers=client.scope, stream=True)
        client.api("/accounts", {
            "name": ACCOUNT, "accountType": "SECURITIES", "currency": "USD",
            "isDefault": False, "isActive": True, "trackingMode": "TRANSACTIONS",
        })
        addon_id, extension = addon_zip()
        client.api("/addons/install-zip", {"zipDataB64": base64.b64encode(extension).decode()})
        client.api(f"/addons/{addon_id}/secrets", {
            "key": "fixture", "secret": "synthetic extension value",
        }, status=204)
        assert docker("exec", name, "stat", "-c", "%u:%g %a", "/data/wealthfolio/server.key").strip() == b"1000:1000 600"
        assert b"Uid:\t1000" in docker("exec", name, "cat", "/proc/1/status")
        assert docker("exec", name, "find", "/data/wealthfolio", "-name", "*-wal").strip()
        profile_db = docker(
            "exec", name, "find", "/data/wealthfolio", "-path", f"*/{profile}/app.db"
        ).decode().strip()
        assert profile_db, "Profile database missing"
        signature = docker("exec", name, "head", "-c", "16", profile_db)
        assert len(signature) == 16 and signature != b"SQLite format 3\0"
        stop()

        def fingerprint(target):
            return volume_command(target, "sha256sum /data/wealthfolio/server.key").split()[0]

        key_hash = fingerprint(volume)
        options(volume, {**valid, "mcp_enabled": True})
        client = start(volume)
        ready(client)
        client.request("/mcp", {}, status=401)
        client.login()
        client.unlock(profile)

        def verify_data(active_client):
            assert any(account["name"] == ACCOUNT for account in active_client.api("/accounts"))
            assert addon_id in json.dumps(active_client.api("/addons/installed"))
            secret = active_client.api(f"/addons/{addon_id}/secrets?key=fixture")
            assert secret == "synthetic extension value"

        verify_data(client)
        token = client.api("/agent-access/tokens", {
            "name": "Synthetic read-only client", "scopes": ["accounts:read"],
        }, status=201)["token"]
        mcp(client, token, profile)
        openclaw_probe(client, token, profile)
        assert "get_accounts" in json.dumps(client.api("/agent-access/audit"))
        peer_response = docker(
            "run", "--rm", "-i", "--network", network, "--entrypoint", "/bin/sh", image,
            "-ec",
            'read -r token; wget -qO- -T 10 '
            '--header="Authorization: Bearer $token" --header="X-WF-Profile-Id: $1" '
            '--header="Accept: application/json, text/event-stream" '
            '--header="Content-Type: application/json" --post-data="$2" '
            'http://local-wealthfolio:8088/mcp',
            "peer", profile, json.dumps({
                "jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                           "clientInfo": {"name": "docker-peer", "version": "1.0"}},
            }), input=(token + "\n").encode(),
        )
        assert b'"protocolVersion"' in peer_response
        logs = docker("logs", name)
        assert all(value.encode() not in logs for value in (PASSWORD, PASSWORD_HASH, token))
        stop()
        assert fingerprint(volume) == key_hash

        # Supervisor's cold backup stops the app and archives all of /data.
        backup = volume_command(volume, "tar -cpf - -C /data .")
        volume_command(restored, "tar -xpf - -C /data", input=backup)
        assert fingerprint(restored) == key_hash
        client = start(restored)
        ready(client)
        client.login()
        client.unlock(profile)
        verify_data(client)
        mcp(client, token, profile)
        stop()

        volume_command(restored, "rm /data/wealthfolio/server.key")
        start(restored, listen=False)
        assert docker("wait", name).strip() == b"1"
        assert b"Server key missing for existing data" in docker("logs", name)
        volume_command(restored, "test ! -e /data/wealthfolio/server.key")
    finally:
        docker("rm", "-f", name, check=False)
        docker("volume", "rm", volume, restored, check=False)
        docker("network", "rm", network, check=False)
    print("Wealthfolio runtime, restart, backup and MCP checks passed.")


if __name__ == "__main__":
    main(*sys.argv[1:])
