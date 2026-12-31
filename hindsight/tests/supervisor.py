"""Simulate Supervisor stripping the Ingress prefix and forwarding to port 8099."""

from aiohttp import ClientSession, web

PREFIX = "/api/hassio_ingress/test-session"


async def forward(request):
    prefix_header = "X-Ingress-Path" if request.path.endswith("/api/health") else "X-Forwarded-Prefix"
    headers = {"Host": request.host, prefix_header: PREFIX}
    for name in ("Content-Type", "Cookie", "RSC", "Next-Router-State-Tree", "Next-Url", "Accept",
                 "Next-Router-Prefetch", "Next-Router-Segment-Prefetch", "Next-Router-Stale-Time"):
        if name in request.headers:
            headers[name] = request.headers[name]
    async with ClientSession() as session:
        async with session.request(request.method, "http://memory:8099" + request.raw_path[len(PREFIX):],
                                   data=await request.read(), headers=headers, allow_redirects=False) as response:
            response_headers = {name: response.headers[name] for name in
                                ("Content-Type", "Location", "Set-Cookie", "Vary") if name in response.headers}
            return web.Response(body=await response.read(), status=response.status, headers=response_headers)


app = web.Application()
app.router.add_route("*", PREFIX + "/{path:.*}", forward)
web.run_app(app, port=8001)
