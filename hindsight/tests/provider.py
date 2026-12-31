"""Small offline OpenAI-compatible provider for the container contract test."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json


class Provider(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/v1/embeddings":
            inputs = body["input"]
            count = len(inputs) if isinstance(inputs, list) else 1
            reply = {"data": [{"index": n, "embedding": [1.0] + [0.0] * 383} for n in range(count)]}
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
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Provider).serve_forever()
