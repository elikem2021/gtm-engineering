"""Minimal HTTP server exposing the knowledge base.

stdlib http.server — no FastAPI dependency for the embed-everywhere use case.
Drop behind a reverse proxy for prod.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from gtm_engine.knowledge.searchable_kb import KnowledgeBase

KB: KnowledgeBase | None = None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/ask":
            self.send_response(404)
            self.end_headers()
            return
        params = parse_qs(parsed.query)
        q = (params.get("q") or [""])[0]
        if not q:
            self._reply(400, {"error": "missing ?q="})
            return
        assert KB is not None
        result = KB.ask(q)
        self._reply(200, result)

    def _reply(self, code: int, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):  # silence default access log
        return


def main() -> int:
    global KB
    p = argparse.ArgumentParser()
    p.add_argument("--kb", required=True)
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8080)
    args = p.parse_args()

    KB = KnowledgeBase()
    n = KB.ingest(args.kb)
    print(f"Indexed {n} chunks from {args.kb}")
    print(f"Listening on http://{args.host}:{args.port}/ask?q=...")

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
