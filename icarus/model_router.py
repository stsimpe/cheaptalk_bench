"""model_router.py: one OpenAI-compatible address in front of several local vLLM servers, chosen by the
"model" each request names, so a mixed population (campaign.py --agent-model) reaches two models through the
one PHAROS_BASE_URL the repo's client reads. Requests and answers pass through unchanged, the Authorization
header with them; one line per request goes to stdout. Python's standard library only.
  python model_router.py --port 20002 --route Qwen/Qwen3.5-9B=http://127.0.0.1:20001 --route ...
GET /health is 200 when every server's /health is; GET /v1/models lists every server's models (or passes on
the first refusal, e.g. 401 without the key); a POST to a model with no route gets 404.
"""
import argparse
import http.server
import json
import signal
import sys
import threading
import time
import urllib.error
import urllib.request

PASS_HEADERS = ("authorization", "content-type", "accept")


def parse_routes(specs):
    routes = {}
    for spec in specs:
        model, sep, url = spec.partition("=")
        if not sep or not model or not url.startswith("http"):
            raise SystemExit(f"--route wants MODEL=http://host:port, not {spec!r}")
        if model in routes:
            raise SystemExit(f"--route names {model} twice")
        routes[model] = url.rstrip("/")
    return routes


def make_handler(routes, timeout, counts, lock):
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # one line per request is printed by do_POST instead
            pass

        def _send(self, code, body, ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _error(self, code, message):
            self._send(code, json.dumps({"error": {"message": message, "type": "router", "code": code}}).encode())

        def _forward(self, url, method, body=None):
            headers = {k: v for k, v in self.headers.items() if k.lower() in PASS_HEADERS}
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return r.status, r.read(), r.headers.get("Content-Type", "application/json")
            except urllib.error.HTTPError as e:
                return e.code, e.read(), e.headers.get("Content-Type", "application/json")
            except (urllib.error.URLError, OSError) as e:
                msg = json.dumps({"error": {"message": f"server {url} unreachable: {e}", "type": "router",
                                            "code": 502}}).encode()
                return 502, msg, "application/json"

        def do_GET(self):
            if self.path == "/health":
                bad = [m for m, u in routes.items() if self._forward(u + "/health", "GET")[0] != 200]
                return self._send(200, b"") if not bad else self._error(503, f"not up: {', '.join(bad)}")
            if self.path.rstrip("/") == "/v1/models":
                data = []
                for url in routes.values():
                    code, body, ctype = self._forward(url + "/v1/models", "GET")
                    if code != 200:
                        return self._send(code, body, ctype)
                    data += json.loads(body).get("data", [])
                return self._send(200, json.dumps({"object": "list", "data": data}).encode())
            self._error(404, f"the router answers GET /health and /v1/models only, not {self.path}")

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            try:
                model = json.loads(body).get("model")
            except (ValueError, AttributeError):
                model = None
            url = routes.get(model)
            if url is None:
                return self._error(404, f"no server for model {model!r}; served: {', '.join(routes)}")
            t0 = time.time()
            code, out, ctype = self._forward(url + self.path, "POST", body)
            line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {model} {self.path} {code} {time.time() - t0:.1f}s\n"
            with lock:  # one write per line, under the lock, so lines of parallel calls never run together
                counts[model][code == 200] += 1
                sys.stdout.write(line)
                sys.stdout.flush()
            self._send(code, out, ctype)

    return Handler


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--route", action="append", required=True, metavar="MODEL=URL")
    ap.add_argument("--timeout", type=float, default=900.0, help="seconds a server may take to answer one call")
    a = ap.parse_args(argv)
    routes = parse_routes(a.route)
    counts = {m: [0, 0] for m in routes}  # per model: [calls that failed, calls answered 200]
    lock = threading.Lock()
    server = http.server.ThreadingHTTPServer((a.host, a.port), make_handler(routes, a.timeout, counts, lock))
    server.daemon_threads = True

    def stop(*_):
        with lock:
            summary = ", ".join(f"{m}: {ok} answered, {bad} failed" for m, (bad, ok) in counts.items())
        print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} router stops; {summary}", flush=True)
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} router on {a.host}:{a.port}: "
          + ", ".join(f"{m} -> {u}" for m, u in routes.items()), flush=True)
    server.serve_forever()
    server.server_close()


if __name__ == "__main__":
    sys.exit(main())
