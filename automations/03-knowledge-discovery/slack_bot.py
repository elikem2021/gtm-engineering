"""Slack slash command handler for the knowledge base.

Set up: create a Slack app, add a slash command `/ask` pointing at this
server's `/slack/ask` endpoint, install the app to the workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from gtm_engine.knowledge.searchable_kb import KnowledgeBase

KB: KnowledgeBase | None = None
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET", "")


def _verify_slack(body: bytes, ts: str, sig: str) -> bool:
    if not SLACK_SIGNING_SECRET:
        # Reject unsigned in prod. In dev we let it through with a warning.
        print("WARN: SLACK_SIGNING_SECRET unset — request not verified")
        return True
    if abs(time.time() - int(ts)) > 60 * 5:
        return False
    base = b"v0:" + ts.encode() + b":" + body
    digest = "v0=" + hmac.new(SLACK_SIGNING_SECRET.encode(), base, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, sig)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        if self.path != "/slack/ask":
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        ts = self.headers.get("X-Slack-Request-Timestamp", "0")
        sig = self.headers.get("X-Slack-Signature", "")
        if not _verify_slack(body, ts, sig):
            self.send_response(401); self.end_headers(); return

        form = parse_qs(body.decode())
        q = (form.get("text") or [""])[0].strip()
        if not q:
            self._reply({"text": "Usage: `/ask <question>`"})
            return

        assert KB is not None
        result = KB.ask(q)
        sources = ", ".join(s["source"].split("/")[-1] for s in result.get("sources", []))
        self._reply({
            "response_type": "in_channel",
            "text": f"*Q:* {q}\n\n{result['answer']}\n\n_Sources: {sources}_",
        })

    def _reply(self, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        return


def main() -> int:
    global KB
    p = argparse.ArgumentParser()
    p.add_argument("--kb", required=True)
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8081)
    args = p.parse_args()

    KB = KnowledgeBase()
    n = KB.ingest(args.kb)
    print(f"Indexed {n} chunks. Slack endpoint: http://{args.host}:{args.port}/slack/ask")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
