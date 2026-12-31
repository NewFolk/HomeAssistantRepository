"""Offline OpenAI, TEI and Cohere fixtures for the container contract test."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

VECTOR = [1.0] + [0.0] * 383


class Provider(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/embedding/info", "/ranking/info"):
            self.reply({"model_id": "fixture"})
        else:
            self.send_error(404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/v1/embeddings":
            inputs = body["input"]
            count = len(inputs) if isinstance(inputs, list) else 1
            reply = {"data": [{"index": n, "embedding": VECTOR} for n in range(count)]}
        elif self.path in ("/embedding/embed", "/ranking/rerank"):
            if self.headers.get("Authorization"):
                self.send_error(403)
                return
            if self.path == "/embedding/embed":
                reply = [VECTOR for _ in body["inputs"]]
                Path("/tmp/tei-embedding").touch()
            else:
                reply = [{"index": n, "score": 0.99} for n in range(len(body["texts"]))]
                Path("/tmp/tei-rerank").touch()
        elif self.path == "/custom/v2/rerank":
            if self.headers.get("Authorization") != "Bearer fixture-rank" or body.get("model") != "fixture-model":
                self.send_error(403)
                return
            reply = {"results": [{"index": n, "relevance_score": 0.99} for n in range(len(body["documents"]))]}
            Path("/tmp/cohere-rerank").touch()
        elif self.path == "/v1/chat/completions":
            reply = {
                "id": "test", "object": "chat.completion", "created": 1, "model": "fixture",
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }
        else:
            self.send_error(404)
            return
        self.reply(reply)

    def reply(self, reply):
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Provider).serve_forever()
