"""Build a Cloudflare-ready UrbanRepair360 pack (mobile + light dashboard + shared inbox API)."""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(r"d:\PROJECTS\AIML NEW")
SRC_MOBILE = ROOT / "mobile"
OUT = ROOT / "cloudflare_pack"
PUBLIC = OUT / "public"
ZIP_OUT = Path(r"c:\Users\User\Downloads\UrbanRepair360_Cloudflare.zip")

# Keep the static seed small: map/demo jobs without photos.
SEED_CAP = 120


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>UrbanRepair360 · Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Syne:wght@600;700;800&display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
  :root {
    --ink:#14181d; --muted:#5d6872; --line:rgba(20,24,29,.08); --bg:#e7edf1;
    --panel:#fff; --teal:#0f5f5a; --teal-2:#14756e; --mist:#e8f4f2; --gold:#c4a15a;
    --shadow:0 16px 40px rgba(20,24,29,.08);
    --u1:#5c6b7a; --u2:#1d6a8a; --u3:#c47a1a; --u4:#b42318;
  }
  *{box-sizing:border-box}
  html,body{height:100%;margin:0;color:var(--ink);font-family:Manrope,sans-serif;
    background:radial-gradient(900px 320px at 0% 0%,rgba(15,95,90,.16),transparent 55%),
      radial-gradient(700px 280px at 100% 0%,rgba(196,161,90,.18),transparent 50%),var(--bg)}
  button,input,select{font:inherit}
  .top{display:flex;flex-direction:column;gap:10px;padding:22px 28px 8px}
  .brand{display:flex;gap:14px;align-items:center}
  .mark{width:46px;height:46px;border-radius:14px;background:linear-gradient(160deg,#146c66,#0c3f3c);
    box-shadow:0 8px 18px rgba(15,95,90,.28);display:grid;place-items:center;flex:none}
  .mark svg{width:26px;height:26px}
  .eyebrow{margin:0 0 2px;letter-spacing:.16em;text-transform:uppercase;font-size:11px;font-weight:700;color:var(--teal)}
  h1{margin:0;font-family:Syne,sans-serif;font-weight:800;font-size:34px;letter-spacing:-.04em;line-height:1}
  .lede{margin:0;max-width:520px;color:var(--muted);font-size:14px;line-height:1.45}
  .sync{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:0 28px 8px}
  .sync .pill{border-radius:999px;padding:6px 10px;font-size:12px;font-weight:700;background:var(--mist);color:var(--teal)}
  .sync .pill.warn{background:#fdecec;color:var(--u4)}
  .sync a{color:var(--teal);font-weight:700;font-size:13px}
  .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:0 28px}
  .stat{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:14px 16px 12px;box-shadow:var(--shadow)}
  .stat b{display:block;font-size:28px;letter-spacing:-.04em;line-height:1.1}
  .stat span{color:var(--muted);font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase}
  main{display:grid;grid-template-columns:1.1fr .9fr;gap:16px;padding:16px 28px 28px}
  .panel{background:var(--panel);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);overflow:hidden}
  .mapbox{height:420px;position:relative}
  #map{height:100%;width:100%}
  .mapnote{position:absolute;left:12px;bottom:12px;z-index:500;background:rgba(255,255,255,.92);
    border:1px solid var(--line);border-radius:12px;padding:8px 10px;font-size:12px;font-weight:600;color:var(--muted)}
  #detail{display:grid;grid-template-columns:140px 1fr;gap:14px;padding:14px;border-top:1px solid var(--line);min-height:110px}
  #detail img,#detail .ph{width:140px;height:96px;object-fit:cover;border-radius:14px;background:#e4eaee}
  #detail h3{margin:0 0 4px;font-size:16px}
  #detail p{margin:0;color:var(--muted);font-size:13px;line-height:1.45}
  .filters{display:flex;flex-wrap:wrap;gap:8px;padding:14px 14px 0}
  .filters button{border:1px solid var(--line);background:#f7f9fa;border-radius:999px;padding:8px 12px;font-size:12px;font-weight:700;cursor:pointer}
  .filters button.on{background:var(--teal);border-color:var(--teal);color:#fff}
  .classpick{padding:10px 14px 0;display:flex;gap:8px;align-items:center}
  .classpick span{font-size:12px;font-weight:700;color:var(--muted)}
  .classpick select{border:1px solid var(--line);border-radius:12px;padding:8px 10px;background:#f7f9fa}
  .tools{display:flex;gap:8px;align-items:center;padding:12px 14px}
  .tools input{flex:1;border:1px solid var(--line);background:#f7f9fa;border-radius:12px;padding:10px 12px;outline:none}
  .list{max-height:calc(100vh - 250px);overflow:auto}
  .job{width:100%;display:grid;grid-template-columns:104px minmax(0,1fr);gap:14px;padding:12px 16px;border:0;border-top:1px solid var(--line);background:#fff;text-align:left;cursor:pointer;align-items:center}
  .job:hover{background:#f7fbfb}.job.selected{background:var(--mist);box-shadow:inset 3px 0 0 var(--teal-2)}
  .job img,.job .ph{width:96px;height:72px;object-fit:cover;border-radius:12px;background:#e4eaee}
  .title-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  .job h3{margin:0 0 3px;font-size:14px}
  .meta{margin:0;color:var(--muted);font-size:12px;line-height:1.4}
  .pill{border-radius:999px;padding:4px 8px;font-size:11px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;color:#fff}
  .u1{background:var(--u1)}.u2{background:var(--u2)}.u3{background:var(--u3)}.u4{background:var(--u4)}
  .flag{font-size:11px;font-weight:700;color:var(--u4)}.flag.ok{color:var(--teal)}
  .empty{padding:28px 16px;color:var(--muted)}.foot{padding:0 16px 14px;color:var(--muted);font-size:12px;line-height:1.45}
  .lightbox{position:fixed;inset:0;background:rgba(10,14,18,.88);display:grid;place-items:center;z-index:9999;padding:24px}
  .lightbox[hidden]{display:none!important}
  .lightbox figure{margin:0;max-width:min(920px,100%);text-align:center}
  .lightbox img{max-width:100%;max-height:78vh;border-radius:16px}
  .lightbox figcaption{margin-top:12px;color:#f6f1e8;font-weight:600}
  .lightbox-close{position:absolute;top:16px;right:16px;border:0;background:#f6f1e8;border-radius:999px;padding:8px 14px;font-weight:800;cursor:pointer}
  @media (max-width:960px){
    main{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}.list{max-height:420px}
  }
</style>
</head>
<body>
<div class="top">
  <div class="brand">
    <div class="mark" aria-hidden="true">
      <svg viewBox="0 0 32 32" fill="none"><path d="M6 22h20M8 16h16M12 10h8" stroke="#f6efe2" stroke-width="1.8" stroke-linecap="round"/><circle cx="16" cy="16" r="2.2" fill="#e7c98a"/></svg>
    </div>
    <div>
      <p class="eyebrow">Group 23 · Officer view</p>
      <h1>UrbanRepair360</h1>
    </div>
  </div>
  <p class="lede">Live repair queue. Mobile reports land here through the shared inbox. Seed jobs have no baked-in photos so this page stays small enough for Cloudflare.</p>
</div>
<div class="sync">
  <span class="pill" id="syncPill">Connecting…</span>
  <a href="/mobile/">Open mobile report</a>
  <a href="/">Pack home</a>
</div>
<div class="stats" id="stats"></div>
<main>
  <section class="panel">
    <div class="mapbox">
      <div id="map"></div>
      <div class="mapnote" id="mapnote">Loading map…</div>
    </div>
    <div id="detail"></div>
  </section>
  <section class="panel">
    <div class="filters" id="filters">
      <button type="button" class="on" data-split="all">All</button>
      <button type="button" data-split="mobile">Mobile</button>
      <button type="button" data-split="test">Test</button>
      <button type="button" data-split="validation">Validation</button>
      <button type="button" id="reviewOnly">Needs a person</button>
    </div>
    <label class="classpick">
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
<script src="dashboard.js"></script>
</body>
</html>
"""

DASHBOARD_JS = r"""const NAMES = {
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

let SEED_JOBS = [];
let LIVE_JOBS = [];
let JOBS = [];
let split = "all";
let classSlug = "all";
let reviewOnly = false;
let query = "";
let selected = null;
let streetMap = null;
let pinLayer = null;
let fitNext = true;

function pretty(slug) { return NAMES[slug] || slug; }

function rebuild() {
  const seen = new Set();
  JOBS = [];
  LIVE_JOBS.forEach((j) => {
    const id = j.group_id || j.id;
    if (!id || seen.has(id)) return;
    seen.add(id);
    JOBS.push(normalize(j, true));
  });
  SEED_JOBS.forEach((j) => {
    const id = j.group_id || j.id;
    if (!id || seen.has(id)) return;
    seen.add(id);
    JOBS.push(normalize(j, false));
  });
}

function normalize(j, live) {
  return {
    group_id: j.group_id || j.id,
    split: j.split || (live ? "mobile" : "seed"),
    class_slug: j.class_slug,
    urgency: Number(j.urgency) || 1,
    impact_index: Number(j.impact_index != null ? j.impact_index : j.impact) || 0,
    area: Number(j.area) || 0,
    obstruction: Number(j.obstruction) || 0,
    human_review: !!j.human_review || j.status === "needs_person",
    note: j.note || "",
    lat: j.lat == null || j.lat === "" ? null : Number(j.lat),
    lon: j.lon == null || j.lon === "" ? null : Number(j.lon),
    photo: j.photo || null,
    status: j.status || "queued",
    created_at: j.created_at || null,
    live: !!live
  };
}

function current() {
  const q = query.trim().toLowerCase();
  return JOBS.filter((j) => {
    if (split === "mobile" && j.split !== "mobile" && !j.live) return false;
    if (split !== "all" && split !== "mobile" && j.split !== split) return false;
    if (classSlug !== "all" && j.class_slug !== classSlug) return false;
    if (reviewOnly && !j.human_review) return false;
    if (!q) return true;
    return (j.group_id + " " + pretty(j.class_slug) + " " + j.class_slug).toLowerCase().indexOf(q) >= 0;
  }).sort((a, b) =>
    Number(!!b.live) - Number(!!a.live) ||
    b.urgency - a.urgency ||
    b.impact_index - a.impact_index
  );
}

function setSync(ok, text) {
  const pill = document.getElementById("syncPill");
  pill.textContent = text;
  pill.className = "pill" + (ok ? "" : " warn");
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
  document.getElementById("lightboxImg").src = j.photo;
  document.getElementById("lightboxCap").textContent =
    pretty(j.class_slug) + " · " + j.group_id + " · urgency " + j.urgency + " " + LEVEL[j.urgency];
  document.getElementById("lightbox").hidden = false;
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
    p.textContent = "Mobile captures with photos appear at the top when the shared inbox is live.";
    copy.append(h, p);
    box.append(ph, copy);
    return;
  }
  const copy = document.createElement("div");
  const h = document.createElement("h3");
  h.textContent = j.group_id + " · " + pretty(j.class_slug);
  const p = document.createElement("p");
  const gps = j.lat == null ? "No GPS" : j.lat + ", " + j.lon;
  p.textContent =
    "Urgency " + j.urgency + " " + LEVEL[j.urgency] +
    " · impact " + Number(j.impact_index).toFixed(2) +
    " · area " + j.area + " · " + gps +
    (j.note ? " · " + j.note : "") +
    (j.live ? " · Live mobile report" : "");
  copy.append(h, p);
  box.append(photoNode(j, ""), copy);
}

function selectJob(id, fromPin) {
  selected = id;
  const j = JOBS.find((x) => x.group_id === id);
  showDetail(j);
  document.querySelectorAll(".job").forEach((row) => {
    row.classList.toggle("selected", row.dataset.id === id);
  });
  const row = document.querySelector('.job[data-id="' + id + '"]');
  if (fromPin && row) row.scrollIntoView({ block: "nearest" });
  if (j && j.lat != null && streetMap) streetMap.panTo([j.lat, j.lon], { animate: true });
}

function draw() {
  const view = current();
  const pins = view.filter((j) => j.lat != null && j.lon != null);
  const urgent = view.filter((j) => j.urgency === 4).length;
  const review = view.filter((j) => j.human_review).length;
  document.getElementById("stats").replaceChildren(
    stat(view.length, "Jobs in view"),
    stat(urgent, "Urgency 4"),
    stat(review, "Needs a person"),
    stat(LIVE_JOBS.length, "Live mobile")
  );
  if (!streetMap) {
    streetMap = L.map("map", { scrollWheelZoom: true });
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
    pins.forEach((j) => {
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
    if (fitNext) streetMap.fitBounds(pins.map((j) => [j.lat, j.lon]), { padding: [24, 24] });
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
  view.slice(0, 200).forEach((j) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "job" + (j.group_id === selected ? " selected" : "");
    row.dataset.id = j.group_id;
    const text = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title-row";
    const h = document.createElement("h3");
    h.textContent = pretty(j.class_slug) + (j.live ? " · Live" : "");
    const pill = document.createElement("span");
    pill.className = "pill u" + j.urgency;
    pill.textContent = j.urgency + " " + LEVEL[j.urgency];
    const flag = document.createElement("span");
    flag.className = "flag" + (j.human_review ? "" : " ok");
    flag.textContent = j.human_review ? "Needs a person" : "Clear";
    title.append(h, pill, flag);
    const meta = document.createElement("p");
    meta.className = "meta";
    const gps = j.lat == null ? "No GPS" : "On the map";
    meta.textContent = j.group_id + " · " + j.split + " · impact " + Number(j.impact_index).toFixed(2) + " · " + gps;
    text.append(title, meta);
    row.append(photoNode(j, ""), text);
    row.onclick = () => selectJob(j.group_id, false);
    list.append(row);
  });
  document.getElementById("foot").textContent =
    view.length + " jobs shown. Live mobile photos sync through /api/jobs.";
  if (selected && !view.some((j) => j.group_id === selected)) showDetail(null);
}

async function pullInbox() {
  try {
    const res = await fetch("/api/jobs", { cache: "no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    LIVE_JOBS = Array.isArray(data.jobs) ? data.jobs : [];
    rebuild();
    setSync(true, "Live inbox · " + LIVE_JOBS.length + " mobile reports");
    draw();
  } catch (err) {
    // Same-browser fallback when API is offline
    try {
      const inbox = JSON.parse(localStorage.getItem("ur360_dashboard_inbox_v1") || "[]");
      LIVE_JOBS = inbox;
      rebuild();
      setSync(false, "Local only · deploy API for phone↔laptop sync");
      draw();
    } catch (e) {
      setSync(false, "Inbox offline");
    }
  }
}

async function boot() {
  try {
    const res = await fetch("seed.json", { cache: "no-store" });
    SEED_JOBS = await res.json();
  } catch (err) {
    SEED_JOBS = [];
  }
  rebuild();
  draw();
  showDetail(null);
  await pullInbox();
  setInterval(pullInbox, 4000);
}

document.getElementById("filters").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.id === "reviewOnly") {
    reviewOnly = !reviewOnly;
    button.classList.toggle("on", reviewOnly);
  } else {
    split = button.dataset.split;
    document.querySelectorAll("#filters button[data-split]").forEach((x) => x.classList.toggle("on", x === button));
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

boot();
"""

API_JS = r"""const STORE_URL = "https://urbanrepair360.internal/jobs-inbox-v1";
const MAX_JOBS = 80;
const MAX_PHOTO_CHARS = 180000; // ~135KB

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "access-control-allow-origin": "*",
      "access-control-allow-methods": "GET,POST,DELETE,OPTIONS",
      "access-control-allow-headers": "content-type",
    },
  });
}

async function readJobs(env) {
  if (env.JOBS_KV) {
    const raw = await env.JOBS_KV.get("inbox");
    if (!raw) return [];
    try {
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }
  const cached = await caches.default.match(STORE_URL);
  if (!cached) return [];
  try {
    const parsed = await cached.json();
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

async function writeJobs(env, jobs) {
  const body = JSON.stringify(jobs);
  if (env.JOBS_KV) {
    await env.JOBS_KV.put("inbox", body);
    return;
  }
  await caches.default.put(
    STORE_URL,
    new Response(body, {
      headers: {
        "content-type": "application/json",
        "cache-control": "max-age=86400",
      },
    })
  );
}

function cleanJob(input) {
  if (!input || typeof input !== "object") return null;
  const id = String(input.group_id || input.id || "").trim();
  if (!id) return null;
  let photo = input.photo || null;
  if (typeof photo === "string" && photo.length > MAX_PHOTO_CHARS) {
    photo = null;
  }
  return {
    group_id: id,
    id,
    split: "mobile",
    class_slug: String(input.class_slug || "mixed_issues"),
    urgency: Math.min(4, Math.max(1, Number(input.urgency) || 1)),
    impact_index: Number(input.impact_index != null ? input.impact_index : input.impact) || 0,
    area: Number(input.area) || 0,
    obstruction: Number(input.obstruction) || 0,
    human_review: !!input.human_review,
    note: String(input.note || "From mobile report").slice(0, 240),
    lat: input.lat == null || input.lat === "" ? null : Number(input.lat),
    lon: input.lon == null || input.lon === "" ? null : Number(input.lon),
    photo,
    status: String(input.status || "queued"),
    created_at: input.created_at || new Date().toISOString(),
  };
}

export async function onRequestOptions() {
  return json({ ok: true });
}

export async function onRequestGet(context) {
  const jobs = await readJobs(context.env);
  return json({ jobs, count: jobs.length, store: context.env.JOBS_KV ? "kv" : "cache" });
}

export async function onRequestPost(context) {
  let body;
  try {
    body = await context.request.json();
  } catch {
    return json({ ok: false, error: "Invalid JSON" }, 400);
  }
  const job = cleanJob(body);
  if (!job) return json({ ok: false, error: "Missing group_id" }, 400);
  const jobs = await readJobs(context.env);
  const next = [job, ...jobs.filter((j) => (j.group_id || j.id) !== job.group_id)].slice(0, MAX_JOBS);
  await writeJobs(context.env, next);
  return json({ ok: true, job, count: next.length });
}

export async function onRequestDelete(context) {
  await writeJobs(context.env, []);
  return json({ ok: true, jobs: [], count: 0 });
}
"""

LANDING_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>UrbanRepair360</title>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;700;800&family=Syne:wght@700;800&display=swap" rel="stylesheet"/>
<style>
  :root{--ink:#14181d;--muted:#5d6872;--teal:#0f5f5a;--gold:#c4a15a;--bg:#e7edf1}
  *{box-sizing:border-box}body{margin:0;min-height:100dvh;font-family:Manrope,sans-serif;color:var(--ink);
    background:radial-gradient(800px 300px at 10% 0,rgba(15,95,90,.18),transparent 55%),
      radial-gradient(700px 280px at 100% 0,rgba(196,161,90,.16),transparent 50%),var(--bg);
    display:grid;place-items:center;padding:28px}
  .card{width:min(520px,100%);background:#fff;border:1px solid rgba(20,24,29,.08);border-radius:24px;
    box-shadow:0 18px 40px rgba(20,24,29,.08);padding:28px}
  .eyebrow{margin:0 0 6px;color:var(--teal);font-size:11px;font-weight:800;letter-spacing:.16em;text-transform:uppercase}
  h1{margin:0 0 10px;font-family:Syne,sans-serif;font-size:40px;letter-spacing:-.04em}
  p{margin:0 0 18px;color:var(--muted);line-height:1.5}
  .links{display:grid;gap:10px}
  a{display:block;text-decoration:none;color:#fff;background:var(--teal);border-radius:14px;padding:14px 16px;font-weight:800;text-align:center}
  a.secondary{background:#fff;color:var(--teal);border:1px solid rgba(15,95,90,.25)}
  .fine{margin-top:16px;font-size:12px;color:var(--muted)}
</style>
</head>
<body>
  <div class="card">
    <p class="eyebrow">Group 23</p>
    <h1>UrbanRepair360</h1>
    <p>Capture a street issue on your phone, send it to the shared inbox, and review it on the officer dashboard.</p>
    <div class="links">
      <a href="/mobile/">Open mobile capture</a>
      <a class="secondary" href="/dashboard/">Open officer dashboard</a>
    </div>
    <p class="fine">Phone and laptop must use this same Cloudflare link so reports sync through <code>/api/jobs</code>.</p>
  </div>
</body>
</html>
"""

README = r"""# UrbanRepair360 · Cloudflare pack

Light static site + shared inbox API.

## Links after deploy
- Home: `https://YOUR_PROJECT.pages.dev/`
- Mobile: `https://YOUR_PROJECT.pages.dev/mobile/`
- Dashboard: `https://YOUR_PROJECT.pages.dev/dashboard/`

## Why this pack is small
The full research dashboard embeds thousands of base64 photos (~31 MB) and can fail Cloudflare's per-file limit.
This pack keeps seed jobs without photos. Only new mobile captures carry a compressed photo.

## Deploy (share link)

```bash
cd cloudflare_pack
npx --yes wrangler login
npx --yes wrangler pages project create urbanrepair360
npx --yes wrangler pages deploy public --project-name urbanrepair360
```

Optional durable inbox (recommended for class demos):

```bash
npx --yes wrangler kv namespace create UR360_JOBS
```

Put the returned id into `wrangler.toml`, then redeploy:

```bash
npx --yes wrangler pages deploy public --project-name urbanrepair360
```

## Local preview

```bash
cd cloudflare_pack
python local_server.py
```

Then open:
- http://127.0.0.1:8788/
- http://127.0.0.1:8788/mobile/
- http://127.0.0.1:8788/dashboard/

## How sync works
1. Mobile compresses the photo and POSTs to `/api/jobs`
2. Dashboard polls `/api/jobs` every 4 seconds
3. Same Cloudflare URL on phone and laptop = shared queue

Without the API (static-only drag-and-drop), sync falls back to same-browser localStorage only.
"""

LOCAL_SERVER = r'''"""Local preview server with the same /api/jobs inbox used on Cloudflare."""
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
        if urlparse(self.path).path != "/api/jobs":
            return self.send_error(404)
        with LOCK:
            save_jobs([])
        return self._json({"ok": True, "jobs": [], "count": 0})

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("UrbanRepair360 local pack")
    print("  http://127.0.0.1:%s/" % PORT)
    print("  http://127.0.0.1:%s/mobile/" % PORT)
    print("  http://127.0.0.1:%s/dashboard/" % PORT)
    server.serve_forever()
'''

WRANGLER = """name = \"urbanrepair360\"
compatibility_date = \"2024-11-12\"
pages_build_output_dir = \"public\"

# Optional durable inbox. Create with:
#   npx wrangler kv namespace create UR360_JOBS
# then paste the id below and redeploy.
# [[kv_namespaces]]
# binding = \"JOBS_KV\"
# id = \"REPLACE_WITH_KV_NAMESPACE_ID\"
"""


def patch_mobile_app(src: str) -> str:
    """Inject compress + cloud inbox POST into the existing mobile app."""
    if "async function compressPhoto" in src:
        return src

    helpers = r'''
  async function compressPhoto(dataUrl, maxSide = 720, quality = 0.72) {
    if (!dataUrl || typeof dataUrl !== "string") return dataUrl;
    if (!dataUrl.startsWith("data:image")) return dataUrl;
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        canvas.getContext("2d").drawImage(img, 0, 0, w, h);
        try {
          resolve(canvas.toDataURL("image/jpeg", quality));
        } catch (err) {
          resolve(dataUrl);
        }
      };
      img.onerror = () => resolve(dataUrl);
      img.src = dataUrl;
    });
  }

  async function pushCloudInbox(job) {
    const payload = {
      group_id: job.id,
      id: job.id,
      split: "mobile",
      class_slug: job.class_slug,
      urgency: job.urgency,
      impact_index: job.impact,
      impact: job.impact,
      area: job.area,
      obstruction: job.obstruction,
      human_review: job.human_review,
      note: job.note || "",
      lat: job.lat,
      lon: job.lon,
      photo: job.photo,
      status: job.status,
      created_at: job.created_at,
    };
    const res = await fetch("/api/jobs", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    return res.json();
  }

'''
    # Insert helpers before saveLocal
    src = src.replace("  function saveLocal() {", helpers + "  function saveLocal() {")

    old_send = """  function sendJob() {
    if (!state.photo || !state.detection) {
      toast("Detect first");
      return;
    }
    const d = state.detection;
    const review = d.urgency >= 4 || d.class_slug === "illegal_parking";
    const job = {
      id: `m${Date.now().toString(36)}`,
      split: "mobile",
      class_slug: d.class_slug,
      urgency: d.urgency,
      impact: d.impact,
      area: d.area,
      obstruction: d.obstruction,
      depth: d.depth,
      hazard: d.hazard,
      human_review: review,
      status: review ? "needs_person" : "queued",
      lat: state.lat,
      lon: state.lon,
      source: "local",
      note: "From mobile report",
      photo: state.photo,
      after_photo: null,
      created_at: new Date().toISOString(),
    };
    state.jobs.unshift(job);
    saveLocal();
    toast(review ? "Sent to dashboard · needs a person" : "Sent to dashboard queue");
    retake();
    showTab("queue");
    openSheet(job.id);
  }"""

    new_send = """  async function sendJob() {
    if (!state.photo || !state.detection) {
      toast("Detect first");
      return;
    }
    const d = state.detection;
    const review = d.urgency >= 4 || d.class_slug === "illegal_parking";
    $("sendBtn").disabled = true;
    toast("Compressing and sending…");
    let photo = state.photo;
    try {
      photo = await compressPhoto(state.photo);
    } catch (err) {}
    const job = {
      id: `m${Date.now().toString(36)}`,
      split: "mobile",
      class_slug: d.class_slug,
      urgency: d.urgency,
      impact: d.impact,
      area: d.area,
      obstruction: d.obstruction,
      depth: d.depth,
      hazard: d.hazard,
      human_review: review,
      status: review ? "needs_person" : "queued",
      lat: state.lat,
      lon: state.lon,
      source: "local",
      note: "From mobile report",
      photo,
      after_photo: null,
      created_at: new Date().toISOString(),
    };
    state.jobs.unshift(job);
    saveLocal();
    try {
      await pushCloudInbox(job);
      toast(review ? "Sent to dashboard · needs a person" : "Sent to live dashboard");
    } catch (err) {
      toast("Saved on this phone · open dashboard on same device, or deploy API");
    }
    $("sendBtn").disabled = false;
    retake();
    showTab("queue");
    openSheet(job.id);
  }"""

    if old_send not in src:
        raise SystemExit("sendJob() block not found for patching")
    src = src.replace(old_send, new_send)
    return src


def write_seed(jobs: list) -> list:
    # Prefer higher urgency first; drop photos if any appear.
    ranked = sorted(
        jobs,
        key=lambda j: (-int(j.get("urgency") or 0), -float(j.get("impact") or 0)),
    )[:SEED_CAP]
    out = []
    for j in ranked:
        item = {
            "group_id": j.get("id") or j.get("group_id"),
            "id": j.get("id") or j.get("group_id"),
            "split": j.get("split") or "seed",
            "class_slug": j.get("class_slug"),
            "urgency": int(j.get("urgency") or 1),
            "impact": float(j.get("impact") or 0),
            "impact_index": float(j.get("impact") or 0),
            "area": float(j.get("area") or 0),
            "obstruction": float(j.get("obstruction") or 0),
            "human_review": bool(j.get("human_review")),
            "note": j.get("note") or "",
            "lat": j.get("lat"),
            "lon": j.get("lon"),
            "status": j.get("status") or "queued",
            "photo": None,
        }
        out.append(item)
    return out


def zip_pack():
    if ZIP_OUT.exists():
        ZIP_OUT.unlink()
    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in OUT.rglob("*"):
            if path.is_file():
                if path.name == ".local_inbox.json":
                    continue
                zf.write(path, path.relative_to(OUT.parent).as_posix())
    return ZIP_OUT


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    PUBLIC.mkdir(parents=True)

    # Landing + API + config
    (PUBLIC / "index.html").write_text(LANDING_HTML, encoding="utf-8")
    (OUT / "functions" / "api").mkdir(parents=True)
    (OUT / "functions" / "api" / "jobs.js").write_text(API_JS, encoding="utf-8")
    (OUT / "wrangler.toml").write_text(WRANGLER, encoding="utf-8")
    (OUT / "README.md").write_text(README, encoding="utf-8")
    (OUT / "local_server.py").write_text(LOCAL_SERVER, encoding="utf-8")
    (OUT / "package.json").write_text(
        json.dumps(
            {
                "name": "urbanrepair360-cloudflare",
                "private": True,
                "scripts": {
                    "deploy": "wrangler pages deploy public --project-name urbanrepair360",
                    "preview": "python local_server.py",
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # Mobile copy
    mobile_out = PUBLIC / "mobile"
    shutil.copytree(SRC_MOBILE, mobile_out)
    app_path = mobile_out / "js" / "app.js"
    app_path.write_text(patch_mobile_app(app_path.read_text(encoding="utf-8")), encoding="utf-8")

    html = (mobile_out / "index.html").read_text(encoding="utf-8")
    html = html.replace(
        'href="/artifacts/metrics/dashboard_samarakoon/index.html"',
        'href="/dashboard/"',
    )
    (mobile_out / "index.html").write_text(html, encoding="utf-8")

    # Slim seed for mobile queue (same cap, no photos)
    full_jobs = json.loads((SRC_MOBILE / "data" / "jobs.json").read_text(encoding="utf-8"))
    seed = write_seed(full_jobs)
    (mobile_out / "data" / "jobs.json").write_text(
        json.dumps(seed, separators=(",", ":")), encoding="utf-8"
    )

    # Dashboard
    dash = PUBLIC / "dashboard"
    dash.mkdir(parents=True)
    (dash / "index.html").write_text(DASHBOARD_HTML, encoding="utf-8")
    (dash / "dashboard.js").write_text(DASHBOARD_JS, encoding="utf-8")
    (dash / "seed.json").write_text(json.dumps(seed, separators=(",", ":")), encoding="utf-8")

    # _routes ignore not needed; Pages serves public + functions
    sizes = []
    for path in PUBLIC.rglob("*"):
        if path.is_file():
            sizes.append((path.stat().st_size, path.relative_to(PUBLIC).as_posix()))
    sizes.sort(reverse=True)
    total = sum(s for s, _ in sizes)
    print("pack", OUT)
    print("files", len(sizes), "total_mb", round(total / 1e6, 2))
    for size, rel in sizes[:8]:
        print(f"  {size/1e6:.2f} MB  {rel}")
    zpath = zip_pack()
    print("zip", zpath, round(zpath.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
