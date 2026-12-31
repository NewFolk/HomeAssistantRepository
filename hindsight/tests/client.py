"""Exercise the published interfaces from a sibling container using synthetic data."""

import asyncio
from http.cookiejar import CookieJar
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPCookieProcessor, Request

API = "http://memory:8888"
UI = "http://memory:9999"
BANK = "/v1/default/banks/release-check"
FACT = "The project codename is \u0421\u0435\u0432\u0435\u0440."
browser = build_opener(HTTPCookieProcessor(CookieJar()))


def request(url, body=None, headers=None, method=None, status=200):
    req = Request(url, method=method, headers={"Content-Type": "application/json", **(headers or {})},
                  data=None if body is None else json.dumps(body).encode())
    try:
        response = browser.open(req, timeout=60)
    except HTTPError as error:
        response = error
    with response:
        payload = response.read()
        if response.status != status:
            raise AssertionError(f"{req.get_method()} {url}: expected {status}, got {response.status}")
        return payload


async def check_tools(url, auth):
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with httpx.AsyncClient(headers=auth) as http:
        async with streamable_http_client(url, http_client=http) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                assert {"retain", "recall", "reflect"} <= names, names
                result = await session.call_tool("recall", {
                    "query": "What is the project codename?", "types": ["world"], "budget": "low",
                })
                assert not result.isError and any(FACT in item.text for item in result.content if item.type == "text")


def main(mode):
    keys = json.loads(Path("/tmp/options.json").read_text())
    auth = {"Authorization": "Bearer " + keys["api_key"]}
    for _ in range(150):
        try:
            if json.loads(request(UI + "/api/health"))["dataplane"]["status"] == "connected":
                break
        except (URLError, OSError, AssertionError):
            pass
        time.sleep(2)
    else:
        raise RuntimeError("The Control Plane did not connect to the API within five minutes.")

    assert json.loads(request(API + "/health/ready"))["status"] == "healthy"
    for headers in ({}, {"Authorization": "Bearer invalid"}):
        request(API + "/v1/default/banks", headers=headers, status=401)
    request(UI + "/api/banks", status=401)
    html = request(UI + "/login").decode()
    script = re.search(r'<script[^>]+src="(/_next/[^"]+\.js)"', html)
    assert script and len(request(UI + script[1])) > 100
    request(UI + "/api/auth/login", {"key": "invalid"}, status=401)
    request(UI + "/api/auth/login", {"key": keys["ui_key"]})
    request(UI + "/dashboard")
    request(UI + "/api/banks")

    rpc = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    mcp = API + "/mcp/release-check/"
    accept = {"Accept": "application/json, text/event-stream"}
    if keys["mcp_enabled"]:
        request(mcp, rpc, accept, status=401)
    else:
        request(mcp, rpc, {**accept, **auth}, status=404)

    if mode == "seed":
        # Chunks mode stores the input verbatim. This tests the real storage,
        # embedding and recall pipeline without depending on LLM output quality.
        request(API + BANK, {"retain_extraction_mode": "chunks"}, auth, "PUT")
        request(API + BANK + "/memories", {"items": [{
            "content": FACT, "document_id": "release-note", "tags": ["source:codex"],
        }], "async": False}, auth)
    results = json.loads(request(API + BANK + "/memories/recall", {
        "query": "What is the project codename?", "types": ["world"], "budget": "low",
    }, auth))["results"]
    assert any(FACT in fact["text"] for fact in results), "Stored Unicode fact missing from recall"
    if keys["mcp_enabled"]:
        asyncio.run(check_tools(mcp, auth))
    print(f"{mode}: UI, REST, MCP and Unicode memory checks passed", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
