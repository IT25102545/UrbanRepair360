"""Local phone page and dashboard. A new photo runs the chain and appears on the dashboard."""

from __future__ import annotations

import base64
import json
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from chain import run_case

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / "cloudflare_pack" / "public"
FILES = HERE / "files"
FILES.mkdir(exist_ok=True)
STORE = HERE / "jobs.json"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".webmanifest": "application/manifest+json",
    ".ico": "image/x-icon",
}
PORT = 8790
LOCK = threading.Lock()
QUEUE = threading.Lock()


def load_jobs() -> list:
    if not STORE.exists():
        return []
    try:
        data = json.loads(STORE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_jobs(jobs: list) -> None:
    STORE.write_text(json.dumps(jobs), encoding="utf-8")


def update_job(job_id: str, **fields) -> None:
    with LOCK:
        jobs = load_jobs()
        for job in jobs:
            if job["id"] == job_id:
                job.update(fields)
                break
        save_jobs(jobs)


def work(job_id: str, image_path: Path) -> None:
    with QUEUE:
        try:
            update_job(job_id, status="running", stage="Starting")

            def on_stage(name: str) -> None:
                update_job(job_id, status="running", stage=name)

            result = run_case(image_path, on_stage)
            fee = int(result["fee"])
            note = "Fee Rs. " + str(fee)
            if result.get("sam_note"):
                note += ". " + result["sam_note"]
            update_job(
                job_id,
                status="queued",
                stage="Done",
                class_slug=result["final_class"],
                urgency=result["urgency"],
                impact=result["impact"],
                impact_index=result["impact"],
                area=result["area"],
                obstruction=result["obstruction"],
                depth=result["depth_contrast"],
                hazard=result["hazard"],
                class_confidence=result["class_confidence"],
                fee=fee,
                auto_fine=result["auto_fine"],
                human_review=False,
                needs_person=False,
                quality_ok=True,
                split="mobile",
                photo="/live-files/" + image_path.name,
                seg_overlay="/live-files/" + result["mask"] if result.get("mask") else None,
                note=note,
            )
        except Exception as exc:
            update_job(job_id, status="error", stage="Stopped", error=str(exc), trace=traceback.format_exc()[-2000:])


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, status: int, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status=200) -> None:
        self._send(json.dumps(payload).encode("utf-8"), status, "application/json; charset=utf-8")

    def _file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self._json({"ok": False, "error": "Not found"}, 404)
            return
        kind = TYPES.get(path.suffix.lower(), "application/octet-stream")
        self._send(path.read_bytes(), 200, kind)

    def _public(self, url_path: str) -> None:
        relative = url_path.lstrip("/") or "index.html"
        target = (PUBLIC / relative).resolve()
        if PUBLIC.resolve() not in target.parents and target != PUBLIC.resolve():
            return self._json({"ok": False, "error": "Not found"}, 404)
        if target.is_dir():
            target = target / "index.html"
        self._file(target)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,DELETE,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type")
        self.end_headers()

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/jobs":
            return self._json({"ok": False, "error": "Not found"}, 404)
        job_id = (parse_qs(parsed.query).get("id") or [""])[0].strip()
        if not job_id:
            return self._json({"ok": False, "error": "Missing id"}, 400)
        with LOCK:
            jobs = load_jobs()
            kept = [
                job for job in jobs
                if job.get("id") != job_id and job.get("group_id") != job_id
            ]
            save_jobs(kept)
        for name in (job_id + ".jpg", job_id + "_mask.png"):
            path = FILES / name
            if path.is_file():
                path.unlink()
        self._json({"ok": True, "id": job_id})

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/mobile/")
            self.end_headers()
            return
        if path == "/api/jobs":
            with LOCK:
                jobs = load_jobs()
            return self._json({"jobs": jobs})
        if path.startswith("/live-files/"):
            return self._file(FILES / Path(path).name)
        self._public(path)

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/jobs":
            return self._json({"ok": False, "error": "Not found"}, 404)
        length = int(self.headers.get("Content-Length", "0"))
        if length > 48_000_000:
            print("POST rejected: photo body is too large")
            return self._json({"ok": False, "error": "Photo is too large"}, 400)
        try:
            item = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as exc:
            print("POST rejected: invalid JSON (%s)" % exc)
            return self._json({"ok": False, "error": "Invalid JSON"}, 400)
        raw = str(item.get("image") or item.get("photo") or "")
        if "," in raw:
            raw = raw.split(",", 1)[1]
        raw = "".join(raw.split())
        try:
            blob = base64.b64decode(raw, validate=False)
        except Exception as exc:
            print("POST rejected: photo could not be read (%s)" % exc)
            return self._json({"ok": False, "error": "Photo could not be read"}, 400)
        if not blob:
            print("POST rejected: empty photo")
            return self._json({"ok": False, "error": "Choose a photo first"}, 400)
        if not (HERE / "weights" / "READY").exists():
            return self._json({"ok": False, "error": "The model files are still downloading. Wait, then send the photo again."}, 503)
        with LOCK:
            jobs = load_jobs()
            job_id = str(item.get("group_id") or item.get("id") or "").strip() or f"live{len(jobs) + 1:03d}"
            image_path = FILES / f"{job_id}.jpg"
            image_path.write_bytes(blob)
            job = {
                "id": job_id,
                "group_id": job_id,
                "status": "running",
                "stage": "Queued",
                "split": "mobile",
                "photo": f"/live-files/{job_id}.jpg",
                "lat": item.get("lat"),
                "lon": item.get("lon"),
                "needs_person": False,
                "human_review": False,
                "note": "Report received. Assessment in progress.",
            }
            jobs.insert(0, job)
            save_jobs(jobs)
        threading.Thread(target=work, args=(job_id, image_path), daemon=True).start()
        self._json({"ok": True, "job": job})

    def log_message(self, fmt, *args) -> None:
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("Phone     http://127.0.0.1:%s/mobile/" % PORT)
    print("Dashboard http://127.0.0.1:%s/dashboard/" % PORT)
    server.serve_forever()
