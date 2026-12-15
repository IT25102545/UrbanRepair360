"""Local preview server with the same /api/jobs inbox used on Cloudflare."""
from __future__ import annotations

import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent / "public"
STORE = Path(__file__).resolve().parent / ".local_inbox.json"
PORT = 8788
LOCK = threading.Lock()
MAX_JOBS = 80


def load_jobs():
    if not STORE.exists():
        return []
    try:
        data = json.loads(STORE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_jobs(jobs):
    STORE.write_text(json.dumps(jobs), encoding="utf-8")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        if urlparse(self.path).path == "/api/jobs":
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,DELETE,OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "content-type")
            self.end_headers()
            return
        self.send_error(404)

    def do_GET(self):
        if urlparse(self.path).path == "/api/jobs":
            with LOCK:
                jobs = load_jobs()
            return self._json({"jobs": jobs, "count": len(jobs), "store": "local"})
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/jobs":
            return self.send_error(404)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            item = json.loads(raw.decode("utf-8"))
        except Exception:
            return self._json({"ok": False, "error": "Invalid JSON"}, 400)
        job_id = str(item.get("group_id") or item.get("id") or "").strip()
        if not job_id:
            return self._json({"ok": False, "error": "Missing group_id"}, 400)
        item["group_id"] = job_id
        item["id"] = job_id
        item["split"] = "mobile"
        with LOCK:
            jobs = [item] + [j for j in load_jobs() if (j.get("group_id") or j.get("id")) != job_id]
            jobs = jobs[:MAX_JOBS]
            save_jobs(jobs)
        return self._json({"ok": True, "job": item, "count": len(jobs)})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/jobs":
            return self.send_error(404)
        from urllib.parse import parse_qs
        qs = parse_qs(parsed.query or "")
        job_id = (qs.get("id") or [""])[0].strip()
        with LOCK:
            if not job_id:
                save_jobs([])
                return self._json({"ok": True, "jobs": [], "count": 0, "cleared": True})
            jobs = [j for j in load_jobs() if (j.get("group_id") or j.get("id")) != job_id]
            save_jobs(jobs)
        return self._json({"ok": True, "deleted": job_id, "count": len(jobs), "jobs": jobs})

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("UrbanRepair360 local pack")
    print("  http://127.0.0.1:%s/" % PORT)
    print("  http://127.0.0.1:%s/mobile/" % PORT)
    print("  http://127.0.0.1:%s/dashboard/" % PORT)
    server.serve_forever()
