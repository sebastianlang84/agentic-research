#!/usr/bin/env python3
"""Local logging proxy for Claude Code requests (measurement validity: where does each source sit?).

Forwards every request unchanged to https://api.anthropic.com and writes the JSON request body of
each POST /v1/messages to LOGDIR/<n>.json. Headers (they carry the access token) are never logged.
The bodies hold everything Claude Code sends: prompts, file contents, paths, account and machine
details. Use it only with a throwaway setup and do not publish the logs.
usage: proxy_log.py PORT LOGDIR      then run claude with ANTHROPIC_BASE_URL=http://127.0.0.1:PORT
"""
import itertools, json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import requests

UP = "https://api.anthropic.com"
LOG = Path(sys.argv[2])
LOG.mkdir(parents=True, exist_ok=True)
CNT = itertools.count(1)
HOP = {"host", "content-length", "connection", "accept-encoding", "transfer-encoding"}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _go(self, method):
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        if method == "POST" and "/v1/messages" in self.path and "count_tokens" not in self.path:
            try:
                (LOG / f"{next(CNT):04d}.json").write_text(json.dumps(json.loads(body), indent=1))
            except Exception:
                pass
        hdr = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        r = requests.request(method, UP + self.path, headers=hdr, data=body, stream=True, timeout=600)
        self.send_response(r.status_code)
        for k, v in r.headers.items():
            if k.lower() not in HOP | {"content-encoding"}:
                self.send_header(k, v)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        for chunk in r.iter_content(chunk_size=None):
            if chunk:
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                self.wfile.flush()
        self.wfile.write(b"0\r\n\r\n")

    def do_POST(self):
        self._go("POST")

    def do_GET(self):
        self._go("GET")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
