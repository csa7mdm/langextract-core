import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import langextract_core


class GroundingHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/health", "/health/live"):
            self._send_json(
                200,
                {
                    "status": "ok",
                    "service": "langextract-core-api",
                    "version": getattr(langextract_core, "__version__", "0.4.0"),
                },
            )
            return
        self._send_json(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/align":
            self._send_json(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            text = str(data.get("text", ""))
            snippets = [str(s) for s in data.get("snippets", [])]
            threshold = float(data.get("fuzzy_threshold", 0.75))
            t0 = time.perf_counter()
            matches = langextract_core.align_snippets(text, snippets, fuzzy_threshold=threshold)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            self._send_json(200, {"latency_ms": elapsed_ms, "matches": matches})
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), GroundingHandler).serve_forever()
