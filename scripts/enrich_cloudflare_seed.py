"""Enrich Cloudflare pack seed with small thumbs + GPS place names."""
from __future__ import annotations

import csv
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(r"d:\PROJECTS\AIML NEW")
PACK = ROOT / "cloudflare_pack" / "public"
MANIFEST = ROOT / "artifacts" / "splits" / "split_manifest.csv"
SRC_JOBS = ROOT / "mobile" / "data" / "jobs.json"
THUMBS = PACK / "dashboard" / "thumbs"
SEED_CAP = 120
UA = "UrbanRepair360/1.0 (student project; contact: group23)"


def load_manifest():
    by = {}
    with MANIFEST.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            by[row["group_id"]] = row
    return by


def thumb_data_url_and_file(image_path: Path, out_path: Path, max_side=160, quality=72):
    with Image.open(image_path) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        im.save(out_path, format="JPEG", quality=quality, optimize=True)
    return "/dashboard/thumbs/" + out_path.name


def parse_gps(row):
    if not row:
        return None, None
    try:
        lat = float(row.get("gps_lat") or "")
        lon = float(row.get("gps_lon") or "")
    except ValueError:
        return None, None
    if abs(lat) > 90 or abs(lon) > 180:
        return None, None
    return lat, lon


def place_from_nominatim(lat: float, lon: float, cache: dict) -> str:
    key = (round(lat, 3), round(lon, 3))
    if key in cache:
        return cache[key]
    url = (
        "https://nominatim.openstreetmap.org/reverse?"
        + urllib.parse.urlencode(
            {
                "format": "jsonv2",
                "lat": f"{lat:.6f}",
                "lon": f"{lon:.6f}",
                "zoom": 14,
                "addressdetails": 1,
            }
        )
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        addr = data.get("address") or {}
        parts = []
        for field in (
            "neighbourhood",
            "suburb",
            "quarter",
            "city_district",
            "town",
            "village",
            "city",
            "municipality",
            "county",
        ):
            val = addr.get(field)
            if val and val not in parts:
                parts.append(val)
            if len(parts) >= 2:
                break
        state = addr.get("state")
        country = addr.get("country_code", "").upper()
        if state and state not in parts:
            parts.append(state)
        label = ", ".join(parts[:3]) if parts else (data.get("name") or data.get("display_name", "").split(",")[0])
        if country and country not in label:
            label = f"{label} ({country})" if label else country
        label = label or f"{lat:.3f}, {lon:.3f}"
    except Exception:
        label = f"{lat:.3f}, {lon:.3f}"
    cache[key] = label
    time.sleep(1.05)
    return label


def main():
    manifest = load_manifest()
    jobs = json.loads(SRC_JOBS.read_text(encoding="utf-8"))
    ranked = sorted(
        jobs,
        key=lambda j: (-int(j.get("urgency") or 0), -float(j.get("impact") or 0)),
    )
    # Prefer GPS jobs on the map, then fill with high-urgency jobs.
    with_gps = []
    without_gps = []
    for j in ranked:
        row = manifest.get(j.get("id") or j.get("group_id"))
        lat = j.get("lat")
        lon = j.get("lon")
        if lat is None and row:
            lat, lon = parse_gps(row)
        if lat is not None and lon is not None:
            j = dict(j)
            j["lat"] = float(lat)
            j["lon"] = float(lon)
            with_gps.append(j)
        else:
            without_gps.append(j)
    chosen = []
    seen = set()
    for j in with_gps + without_gps:
        gid = j.get("id") or j.get("group_id")
        if gid in seen:
            continue
        seen.add(gid)
        chosen.append(j)
        if len(chosen) >= SEED_CAP:
            break
    ranked = chosen

    if THUMBS.exists():
        for old in THUMBS.glob("*.jpg"):
            old.unlink()
    THUMBS.mkdir(parents=True, exist_ok=True)

    place_cache = {}
    seed = []
    with_photo = 0
    with_place = 0

    for j in ranked:
        gid = j.get("id") or j.get("group_id")
        row = manifest.get(gid)
        lat = j.get("lat")
        lon = j.get("lon")
        if lat is None and row:
            lat, lon = parse_gps(row)
        place = ""
        if lat is not None and lon is not None:
            place = place_from_nominatim(float(lat), float(lon), place_cache)
            with_place += 1

        photo = None
        if row:
            image = ROOT / row["processed_path"]
            if image.exists():
                photo = thumb_data_url_and_file(image, THUMBS / f"{gid}.jpg")
                with_photo += 1

        seed.append(
            {
                "group_id": gid,
                "id": gid,
                "split": j.get("split") or (row or {}).get("split") or "seed",
                "class_slug": j.get("class_slug"),
                "urgency": int(j.get("urgency") or 1),
                "impact": float(j.get("impact") or 0),
                "impact_index": float(j.get("impact") or 0),
                "area": float(j.get("area") or 0),
                "obstruction": float(j.get("obstruction") or 0),
                "human_review": bool(j.get("human_review")),
                "note": j.get("note") or "",
                "lat": None if lat is None else float(lat),
                "lon": None if lon is None else float(lon),
                "place": place,
                "status": j.get("status") or "queued",
                "photo": photo,
            }
        )

    payload = json.dumps(seed, separators=(",", ":"))
    (PACK / "dashboard" / "seed.json").write_text(payload, encoding="utf-8")
    (PACK / "mobile" / "data" / "jobs.json").write_text(payload, encoding="utf-8")
    thumb_bytes = sum(p.stat().st_size for p in THUMBS.glob("*.jpg"))
    print("seed", len(seed), "photos", with_photo, "places", with_place)
    print("unique places", len(place_cache))
    print("thumbs_mb", round(thumb_bytes / 1e6, 2))
    print("seed_kb", round(len(payload) / 1000, 1))
    for key, label in list(place_cache.items())[:5]:
        print(" place", key, "->", label)


if __name__ == "__main__":
    main()
