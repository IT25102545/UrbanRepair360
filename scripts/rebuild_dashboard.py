"""Rebuild the UrbanRepair360 dashboard around the saved job list."""
from __future__ import annotations

import base64
import csv
import json
from pathlib import Path

SRC = Path(r"C:\Users\User\Downloads\index.html")
OUTS = [
    SRC,
    Path(r"d:\PROJECTS\AIML NEW\artifacts\metrics\dashboard_samarakoon\index.html"),
]
NB = Path(r"d:\PROJECTS\AIML NEW\notebooks\members\14_samarakoon_dashboard.ipynb")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>UrbanRepair360</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Syne:wght@600;700;800&display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
  :root {
    --ink: #14181d;
    --muted: #5d6872;
    --line: rgba(20, 24, 29, 0.08);
    --bg: #e7edf1;
    --panel: #ffffff;
    --teal: #0f5f5a;
    --teal-2: #14756e;
    --mist: #e8f4f2;
    --gold: #c4a15a;
    --shadow: 0 16px 40px rgba(20, 24, 29, 0.08);
    --u1: #5c6b7a;
    --u2: #1d6a8a;
    --u3: #c47a1a;
    --u4: #b42318;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body {
    margin: 0;
    color: var(--ink);
    background:
      radial-gradient(900px 320px at 0% 0%, rgba(15, 95, 90, 0.16), transparent 55%),
      radial-gradient(700px 280px at 100% 0%, rgba(196, 161, 90, 0.18), transparent 50%),
      var(--bg);
    font-family: Manrope, sans-serif;
  }
  button, input { font-family: inherit; }
  .top {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
    padding: 22px 28px 8px;
  }
  .brand { display: flex; gap: 14px; align-items: center; }
  .mark {
    width: 46px; height: 46px; flex: none;
    border-radius: 14px;
    background: linear-gradient(160deg, #146c66, #0c3f3c);
    box-shadow: 0 8px 18px rgba(15, 95, 90, 0.28);
    display: grid; place-items: center;
  }
  .mark svg { width: 26px; height: 26px; }
  .eyebrow {
    margin: 0 0 2px;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    font-size: 11px;
    font-weight: 700;
    color: var(--teal);
  }
  h1 {
    margin: 0;
    font-family: Syne, sans-serif;
    font-weight: 800;
    font-size: 34px;
    letter-spacing: -0.04em;
    line-height: 1;
  }
  .lede {
    margin: 0;
    max-width: 420px;
    color: var(--muted);
    font-size: 14px;
    line-height: 1.45;
    text-align: left;
  }
  .stats {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    padding: 0 28px;
  }
  .stat {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 14px 16px 12px;
    box-shadow: var(--shadow);
  }
  .stat b {
    display: block;
    font-size: 28px;
    letter-spacing: -0.04em;
    line-height: 1.1;
  }
  .stat span {
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }
  .layout {
    display: grid;
    grid-template-columns: minmax(340px, 440px) minmax(0, 1fr);
    gap: 16px;
    padding: 16px 28px 28px;
    align-items: start;
  }
  .panel {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 20px;
    box-shadow: var(--shadow);
    overflow: hidden;
  }
  .map-wrap { position: sticky; top: 16px; }
  .panel-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
    padding: 14px 16px 10px;
  }
  .panel-head h2 {
    margin: 0;
    font-size: 15px;
    font-weight: 750;
    letter-spacing: -0.02em;
  }
  .panel-head p { margin: 0; color: var(--muted); font-size: 12px; }
  #map { height: 520px; background: #d5e0e4; }
  .legend {
    display: flex; gap: 10px; flex-wrap: wrap;
    padding: 8px 16px 0;
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
  }
  .legend i {
    display: inline-block; width: 8px; height: 8px; border-radius: 99px; margin-right: 5px;
  }
  .detail {
    display: grid;
    grid-template-columns: 86px 1fr;
    gap: 12px;
    margin: 12px;
    padding: 10px;
    border-radius: 14px;
    background: #f6f8f9;
    min-height: 92px;
    align-items: center;
  }
  .detail img, .detail .ph {
    width: 86px; height: 68px; object-fit: cover; border-radius: 10px; background: #dde3e7;
  }
  .detail h3 { margin: 0 0 4px; font-size: 14px; }
  .detail p { margin: 0; color: var(--muted); font-size: 12px; line-height: 1.45; }
  .queue-head {
    display: flex; justify-content: space-between; gap: 12px; align-items: center;
    padding: 14px 14px 0;
  }
  .filters { display: flex; gap: 6px; flex-wrap: wrap; }
  .filters button, .review-toggle {
    border: 1px solid var(--line);
    background: #f4f7f8;
    color: var(--ink);
    border-radius: 999px;
    padding: 7px 12px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
  }
  .filters button.on, .review-toggle.on {
    background: var(--ink);
    color: #f7f4ee;
    border-color: var(--ink);
  }
  .class-pick {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px 14px 0;
  }
  .class-pick span {
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted);
  }
  .class-pick select {
    appearance: none;
    border: 1px solid var(--line);
    background-color: #f4f7f8;
    color: var(--ink);
    border-radius: 999px;
    padding: 8px 34px 8px 14px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    background-image: linear-gradient(45deg, transparent 50%, #14181d 50%), linear-gradient(135deg, #14181d 50%, transparent 50%);
    background-position: calc(100% - 16px) 54%, calc(100% - 11px) 54%;
    background-size: 5px 5px, 5px 5px;
    background-repeat: no-repeat;
  }
  .class-pick select:focus { outline: 2px solid #9ecfc9; outline-offset: 2px; }
  .job img, .detail img { cursor: zoom-in; }
  .lightbox {
    position: fixed;
    inset: 0;
    z-index: 80;
    background: rgba(10, 14, 18, 0.86);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 28px 20px 36px;
  }
  .lightbox[hidden] { display: none; }
  .lightbox figure { margin: 0; max-width: min(960px, 94vw); }
  .lightbox img {
    display: block;
    width: min(720px, 92vw);
    height: auto;
    max-height: 80vh;
    border-radius: 16px;
    background: #101418;
    box-shadow: 0 24px 80px rgba(0, 0, 0, 0.45);
    object-fit: contain;
  }
  .lightbox figcaption {
    margin-top: 12px;
    color: #f6f1e8;
    text-align: center;
    font-size: 14px;
    font-weight: 600;
  }
  .lightbox-close {
    position: absolute;
    top: 16px;
    right: 16px;
    border: 0;
    background: #f6f1e8;
    color: #14181d;
    border-radius: 999px;
    padding: 8px 14px;
    font-weight: 800;
    cursor: pointer;
  }
  .tools {
    display: flex; gap: 8px; align-items: center;
    padding: 12px 14px;
  }
  .tools input {
    flex: 1;
    border: 1px solid var(--line);
    background: #f7f9fa;
    border-radius: 12px;
    padding: 10px 12px;
    font-size: 14px;
    outline: none;
  }
  .tools input:focus { border-color: #9ecfc9; background: #fff; }
  .sortnote { color: var(--muted); font-size: 12px; font-weight: 600; white-space: nowrap; }
  .list { max-height: calc(100vh - 250px); overflow: auto; }
  .job {
    width: 100%;
    display: grid;
    grid-template-columns: 104px minmax(0, 1fr);
    gap: 14px;
    padding: 12px 16px;
    border: 0;
    border-top: 1px solid var(--line);
    background: #fff;
    text-align: left;
    cursor: pointer;
    align-items: center;
  }
  .title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .job:hover { background: #f7fbfb; }
  .job.selected { background: var(--mist); box-shadow: inset 3px 0 0 var(--teal-2); }
  .job img, .job .ph {
    width: 96px; height: 72px; object-fit: cover; border-radius: 12px; background: #e4eaee;
  }
  .job h3 { margin: 0 0 3px; font-size: 14px; letter-spacing: -0.02em; }
  .meta { margin: 0; color: var(--muted); font-size: 12px; line-height: 1.4; }
  .pill {
    border-radius: 999px;
    padding: 4px 8px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #fff;
  }
  .u1 { background: var(--u1); }
  .u2 { background: var(--u2); }
  .u3 { background: var(--u3); }
  .u4 { background: var(--u4); }
  .flag {
    font-size: 11px;
    font-weight: 700;
    color: var(--u4);
  }
  .flag.ok { color: var(--teal); }
  .empty { padding: 28px 16px; color: var(--muted); }
  .foot {
    padding: 0 16px 14px;
    color: var(--muted);
    font-size: 12px;
    line-height: 1.45;
  }
  .leaflet-control-attribution { font-size: 10px; }
  @media (max-width: 900px) {
    .top { padding: 18px 16px 8px; }
    .lede { max-width: none; }
    h1 { font-size: 30px; }
    .stats { grid-template-columns: 1fr 1fr; padding: 0 16px; }
    .layout { grid-template-columns: 1fr; padding: 14px 16px 24px; }
    .map-wrap { position: static; }
    #map { height: 300px; }
    .list { max-height: 68vh; }
    .sortnote { display: none; }
  }
</style>
</head>
<body>
<header class="top">
  <div class="brand">
    <div class="mark" aria-hidden="true">
      <svg viewBox="0 0 32 32" fill="none">
        <path d="M6 22h20M8 16h16M12 10h8" stroke="#f6efe2" stroke-width="1.8" stroke-linecap="round"/>
        <circle cx="16" cy="16" r="2.2" fill="#e7c98a"/>
      </svg>
    </div>
    <div>
      <p class="eyebrow">Group 23 · Repair queue</p>
      <h1>UrbanRepair360</h1>
    </div>
  </div>
  <p class="lede">Street photos, class labels, and urgency for the repair queue. Illegal parking needs a person. No automatic fine.</p>
</header>
<section class="stats" id="stats"></section>
<main class="layout">
  <section class="panel map-wrap">
    <div class="panel-head">
      <h2>Street map</h2>
      <p id="mapnote"></p>
    </div>
    <div id="map"></div>
    <div class="legend">
      <span><i style="background:#5c6b7a"></i>1 Low</span>
      <span><i style="background:#1d6a8a"></i>2 Queue</span>
      <span><i style="background:#c47a1a"></i>3 Priority</span>
      <span><i style="background:#b42318"></i>4 Urgent</span>
    </div>
    <div class="detail" id="detail">
      <div class="ph"></div>
      <div>
        <h3>Select a job</h3>
        <p>Click a row or a map pin.</p>
      </div>
    </div>
  </section>
  <section class="panel">
    <div class="queue-head">
      <div class="filters" id="filters">
        <button type="button" data-split="all" class="on">All</button>
        <button type="button" data-split="mobile">Mobile</button>
        <button type="button" data-split="test">Test</button>
        <button type="button" data-split="val">Validation</button>
        <button type="button" data-split="train">Train</button>
        <button type="button" id="reviewOnly" class="review-toggle">Needs a person</button>
      </div>
    </div>
    <label class="class-pick">
      <span>Class</span>
      <select id="classes">
        <option value="all">All classes</option>
        <option value="littering_garbage">Litter</option>
        <option value="vandalism">Vandalism</option>
        <option value="broken_road_sign">Broken sign</option>
        <option value="damaged_road">Damaged road</option>
        <option value="illegal_parking">Illegal parking</option>
        <option value="mixed_issues">Mixed issues</option>
        <option value="pothole">Pothole</option>
      </select>
    </label>
    <div class="tools">
      <input id="q" type="search" placeholder="Search class or job id" autocomplete="off"/>
      <span class="sortnote">Highest urgency first</span>
    </div>
    <div class="list" id="rows"></div>
    <p class="foot" id="foot"></p>
  </section>
</main>
<div id="lightbox" class="lightbox" hidden>
  <button type="button" class="lightbox-close" id="lightboxClose">Close</button>
  <figure>
    <img id="lightboxImg" alt=""/>
    <figcaption id="lightboxCap"></figcaption>
  </figure>
</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const SEED_JOBS = __PAYLOAD__;
let JOBS = SEED_JOBS.slice();
(function mergeMobileInbox() {
  try {
    const inbox = JSON.parse(localStorage.getItem("ur360_dashboard_inbox_v1") || "[]");
    const seen = new Set(JOBS.map(j => j.group_id));
    inbox.slice().reverse().forEach(item => {
      if (!item || !item.group_id || seen.has(item.group_id)) return;
      seen.add(item.group_id);
      JOBS.unshift({
        group_id: item.group_id,
        split: item.split || "mobile",
        class_slug: item.class_slug,
        urgency: Number(item.urgency) || 1,
        impact_index: Number(item.impact_index) || 0,
        area: Number(item.area) || 0,
        obstruction: Number(item.obstruction) || 0,
        human_review: !!item.human_review,
        note: item.note || "From mobile report",
        prediction_set: "",
        lat: item.lat == null ? null : Number(item.lat),
        lon: item.lon == null ? null : Number(item.lon),
        photo: item.photo || null
      });
    });
  } catch (err) {}
})();
const NAMES = {
  littering_garbage: "Litter",
  vandalism: "Vandalism",
  broken_road_sign: "Broken sign",
  damaged_road: "Damaged road",
  illegal_parking: "Illegal parking",
  mixed_issues: "Mixed issues",
  pothole: "Pothole"
};
const LEVEL = {1: "Low", 2: "Queue", 3: "Priority", 4: "Urgent"};
const PIN = {1: "#5c6b7a", 2: "#1d6a8a", 3: "#c47a1a", 4: "#b42318"};
let split = "all";
let classSlug = "all";
let reviewOnly = false;
let query = "";
let selected = null;
let streetMap = null;
let pinLayer = null;
let fitNext = true;

function pretty(slug) { return NAMES[slug] || slug; }
function current() {
  const q = query.trim().toLowerCase();
  return JOBS.filter(j => {
    if (split !== "all" && j.split !== split) return false;
    if (classSlug !== "all" && j.class_slug !== classSlug) return false;
    if (reviewOnly && !j.human_review) return false;
    if (!q) return true;
    return (j.group_id + " " + pretty(j.class_slug) + " " + j.class_slug).toLowerCase().indexOf(q) >= 0;
  }).sort((a, b) => (b.urgency - a.urgency) || (b.impact_index - a.impact_index));
}
function stat(value, label) {
  const node = document.createElement("div");
  node.className = "stat";
  const b = document.createElement("b");
  b.textContent = String(value);
  const s = document.createElement("span");
  s.textContent = label;
  node.append(b, s);
  return node;
}
function photoNode(j, cls) {
  if (!j.photo) {
    const ph = document.createElement("div");
    ph.className = cls || "ph";
    return ph;
  }
  const img = document.createElement("img");
  img.className = cls || "";
  img.alt = j.group_id;
  img.src = j.photo;
  img.addEventListener("click", (event) => {
    event.stopPropagation();
    event.preventDefault();
    selectJob(j.group_id, false);
    openLightbox(j);
  });
  return img;
}
function openLightbox(j) {
  if (!j || !j.photo) return;
  const box = document.getElementById("lightbox");
  const img = document.getElementById("lightboxImg");
  img.src = j.photo;
  img.alt = pretty(j.class_slug) + " " + j.group_id;
  document.getElementById("lightboxCap").textContent = pretty(j.class_slug) + " · " + j.group_id + " · urgency " + j.urgency + " " + LEVEL[j.urgency];
  box.hidden = false;
}
function closeLightbox() {
  document.getElementById("lightbox").hidden = true;
}
function showDetail(j) {
  const box = document.getElementById("detail");
  box.replaceChildren();
  if (!j) {
    const ph = document.createElement("div");
    ph.className = "ph";
    const copy = document.createElement("div");
    const h = document.createElement("h3");
    h.textContent = "Select a job";
    const p = document.createElement("p");
    p.textContent = "Click a row or a map pin.";
    copy.append(h, p);
    box.append(ph, copy);
    return;
  }
  const copy = document.createElement("div");
  const h = document.createElement("h3");
  h.textContent = j.group_id + " · " + pretty(j.class_slug);
  const p = document.createElement("p");
  const gps = (j.lat == null) ? "No GPS in the file name" : (j.lat + ", " + j.lon);
  p.textContent = "Urgency " + j.urgency + " " + LEVEL[j.urgency] + " · impact " + Number(j.impact_index).toFixed(2) + " · area " + j.area + " · " + gps + (j.note ? " · " + j.note : "");
  copy.append(h, p);
  box.append(photoNode(j, ""), copy);
}
function selectJob(id, fromPin) {
  selected = id;
  const j = JOBS.find(x => x.group_id === id);
  showDetail(j);
  document.querySelectorAll(".job").forEach(row => {
    row.classList.toggle("selected", row.dataset.id === id);
  });
  const row = document.querySelector('.job[data-id="' + id + '"]');
  if (fromPin && row) row.scrollIntoView({block: "nearest"});
  if (j && j.lat != null && streetMap) {
    streetMap.panTo([j.lat, j.lon], {animate: true});
  }
}
function draw() {
  const view = current();
  const pins = view.filter(j => j.lat != null && j.lon != null);
  const urgent = view.filter(j => j.urgency === 4).length;
  const review = view.filter(j => j.human_review).length;
  const stats = document.getElementById("stats");
  stats.replaceChildren(
    stat(view.length, "Jobs in view"),
    stat(urgent, "Urgency 4"),
    stat(review, "Needs a person"),
    stat(pins.length, "Map pins")
  );
  if (!streetMap) {
    streetMap = L.map("map", {scrollWheelZoom: true});
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap"
    }).addTo(streetMap);
    pinLayer = L.layerGroup().addTo(streetMap);
  }
  pinLayer.clearLayers();
  const note = document.getElementById("mapnote");
  if (!pins.length) {
    streetMap.setView([6.93, 79.86], 11);
    note.textContent = "No pins in this view";
  } else {
    pins.forEach(j => {
      const marker = L.circleMarker([j.lat, j.lon], {
        radius: j.group_id === selected ? 10 : 7,
        color: "#ffffff",
        weight: 2,
        fillColor: PIN[j.urgency] || "#0f5f5a",
        fillOpacity: 0.95
      });
      marker.on("click", () => selectJob(j.group_id, true));
      marker.addTo(pinLayer);
    });
    if (fitNext) streetMap.fitBounds(pins.map(j => [j.lat, j.lon]), {padding: [24, 24]});
    note.textContent = pins.length + " pins";
  }
  fitNext = false;
  setTimeout(() => streetMap.invalidateSize(), 80);
  const list = document.getElementById("rows");
  list.replaceChildren();
  if (!view.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "No jobs match this view.";
    list.append(empty);
  }
  view.forEach(j => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "job" + (j.group_id === selected ? " selected" : "");
    row.dataset.id = j.group_id;
    const text = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title-row";
    const h = document.createElement("h3");
    h.textContent = pretty(j.class_slug);
    const pill = document.createElement("span");
    pill.className = "pill u" + j.urgency;
    pill.textContent = j.urgency + " " + LEVEL[j.urgency];
    const flag = document.createElement("span");
    flag.className = "flag" + (j.human_review ? "" : " ok");
    flag.textContent = j.human_review ? "Needs a person" : "Clear";
    title.append(h, pill, flag);
    const meta = document.createElement("p");
    meta.className = "meta";
    const gps = (j.lat == null) ? "No GPS" : "On the map";
    meta.textContent = j.group_id + " · " + j.split + " · impact " + Number(j.impact_index).toFixed(2) + " · " + gps;
    text.append(title, meta);
    row.append(photoNode(j, ""), text);
    row.onclick = () => selectJob(j.group_id, false);
    list.append(row);
  });
  document.getElementById("foot").textContent = view.length + " jobs shown. Map pins appear only where GPS exists.";
  if (selected && !view.some(j => j.group_id === selected)) showDetail(null);
}
document.getElementById("filters").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.id === "reviewOnly") {
    reviewOnly = !reviewOnly;
    button.classList.toggle("on", reviewOnly);
  } else {
    split = button.dataset.split;
    document.querySelectorAll("#filters button[data-split]").forEach(x => x.classList.toggle("on", x === button));
  }
  fitNext = true;
  draw();
});
document.getElementById("classes").addEventListener("change", (event) => {
  classSlug = event.target.value;
  fitNext = true;
  draw();
});
document.getElementById("lightboxClose").addEventListener("click", closeLightbox);
document.getElementById("lightbox").addEventListener("click", (event) => {
  if (event.target.id === "lightbox") closeLightbox();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeLightbox();
});
let timer = 0;
document.getElementById("q").addEventListener("input", (event) => {
  query = event.target.value;
  clearTimeout(timer);
  timer = setTimeout(draw, 120);
});
draw();
</script>
</body>
</html>
"""


def extract_jobs(text: str):
    for marker in ("const SEED_JOBS = ", "const JOBS = "):
        start = text.find(marker)
        if start >= 0:
            jobs, _ = json.JSONDecoder().raw_decode(text, start + len(marker))
            return jobs
    raise SystemExit("JOBS payload not found")


def upgrade_photos(jobs):
    """Swap the small queue thumbnail for the saved letterbox photo."""
    root = Path(r"d:\PROJECTS\AIML NEW")
    path = root / "artifacts" / "splits" / "split_manifest.csv"
    by_group = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            by_group.setdefault(row["group_id"], row["processed_path"])
    upgraded = 0
    for job in jobs:
        rel = by_group.get(job["group_id"])
        if not rel:
            continue
        image = root / rel
        if not image.exists():
            continue
        encoded = base64.b64encode(image.read_bytes()).decode("ascii")
        job["photo"] = "data:image/jpeg;base64," + encoded
        upgraded += 1
    print("larger photos", upgraded)


def write_pages(jobs):
    payload = json.dumps(jobs, separators=(",", ":")).replace("<", "\\u003c")
    html = TEMPLATE.replace("__PAYLOAD__", payload)
    for path in OUTS:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
        print(path, path.stat().st_size)


def patch_notebook():
    nb = json.loads(NB.read_text(encoding="utf-8"))
    patched = 0
    for cell in nb["cells"]:
        src = "".join(cell.get("source", []))
        if "const SEED_JOBS = __PAYLOAD__;" not in src and "const JOBS = __PAYLOAD__;" not in src and "<title>UrbanRepair360</title>" not in src:
            continue
        start = src.find("<!DOCTYPE html>")
        end = src.find("</html>")
        if start < 0 or end < 0:
            continue
        src = src.replace("im.thumbnail((220, 220))", "im.thumbnail((640, 640))")
        src = src[:start] + TEMPLATE + src[end + len("</html>") :]
        lines = src.splitlines(keepends=True)
        cell["source"] = lines
        patched += 1
    if patched != 1:
        raise SystemExit(f"expected 1 notebook cell, patched {patched}")
    NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print("notebook patched", NB)


def main():
    jobs = extract_jobs(SRC.read_text(encoding="utf-8"))
    print("jobs", len(jobs), "photos", sum(1 for j in jobs if j.get("photo")))
    upgrade_photos(jobs)
    write_pages(jobs)
    patch_notebook()


if __name__ == "__main__":
    main()
