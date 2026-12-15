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

function pretty(slug) { return NAMES[slug] || slug || "Photo"; }

const STAGES = ["Queued", "Starting", "ConvNeXt", "DINOv2", "SigLIP", "ViT", "SAM 3", "Depth", "Done"];

function stageLabel(stage) {
  const labels = {
    Queued: "Received",
    Starting: "Preparing",
    ConvNeXt: "Classifying",
    DINOv2: "Classifying",
    SigLIP: "Classifying",
    ViT: "Confirming class",
    "SAM 3": "Locating damage",
    Depth: "Assessing impact",
    Done: "Complete",
    Stopped: "Stopped"
  };
  return labels[stage] || "Assessing";
}

function isProcessing(j) {
  if (!j) return false;
  if (j.status === "running") return true;
  return !!(j.stage && j.stage !== "Done");
}

function progressNode(stage) {
  const idx = Math.max(0, STAGES.indexOf(stage || "Queued"));
  const pct = Math.max(8, Math.round((idx / (STAGES.length - 1)) * 100));
  const wrap = document.createElement("div");
  wrap.className = "progress";
  wrap.title = stageLabel(stage);
  const bar = document.createElement("span");
  bar.style.width = pct + "%";
  wrap.append(bar);
  return wrap;
}

function jobStatus(j) {
  if (isProcessing(j)) return "running";
  const raw = String((j && j.status) || "").toLowerCase();
  if (raw === "queued" || raw === "repairing" || raw === "done") return raw;
  return "queued";
}

function statusInfo(status) {
  const map = {
    queued: { label: "Queued", cls: "queued" },
    running: { label: "Processing", cls: "queued" },
    repairing: { label: "Repairing", cls: "repairing" },
    done: { label: "Done", cls: "done" }
  };
  return map[status] || map.queued;
}

function statusChip(status) {
  const info = statusInfo(status);
  const node = document.createElement("span");
  node.className = "status-chip " + info.cls;
  node.textContent = info.label;
  return node;
}

let skipPullUntil = 0;

const OVERRIDE_KEY = "ur360_dashboard_overrides_v1";
const DELETED_KEY = "ur360_dashboard_deleted_v1";

function loadOverrides() {
  try { return JSON.parse(localStorage.getItem(OVERRIDE_KEY) || "{}"); }
  catch (err) { return {}; }
}

function loadDeleted() {
  try {
    const raw = JSON.parse(localStorage.getItem(DELETED_KEY) || "[]");
    return Array.isArray(raw) ? raw : [];
  } catch (err) {
    return [];
  }
}

function saveDeleted(ids) {
  localStorage.setItem(DELETED_KEY, JSON.stringify(ids.slice(0, 500)));
}

function markDeletedLocal(id) {
  const ids = loadDeleted().filter((x) => x !== id);
  ids.unshift(id);
  saveDeleted(ids);
  const overrides = loadOverrides();
  if (overrides[id]) {
    delete overrides[id];
    localStorage.setItem(OVERRIDE_KEY, JSON.stringify(overrides));
  }
}

async function deleteDashJob(job, confirmed) {
  if (!job) return;
  const id = job.group_id || job.id;
  if (!confirmed) {
    const label = pretty(job.class_slug) + " · " + id;
    if (!confirm("Delete this case?\n\n" + label + "\n\nThis removes it from the officer queue.")) return;
  }

  markDeletedLocal(id);
  LIVE_JOBS = LIVE_JOBS.filter((j) => (j.group_id || j.id) !== id);
  skipPullUntil = Date.now() + 4000;

  try {
    const res = await fetch("/api/jobs?id=" + encodeURIComponent(id), { method: "DELETE" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    setSync(true, "Deleted · " + id);
  } catch (err) {
    setSync(false, "Removed here. The server did not confirm.");
  }

  if (selected === id) selected = null;
  rebuild();
  draw();
  showDetail(null);
}

function applyOverrides() {
  const overrides = loadOverrides();
  JOBS.forEach((j) => {
    const patch = overrides[j.group_id];
    if (!patch) return;
    Object.assign(j, patch);
  });
}

async function updateDashJob(job, patch, action) {
  if (!job) return;
  const id = job.group_id;
  if (!Array.isArray(job.audit)) job.audit = [];
  const nextPatch = { ...patch };
  if (nextPatch.status === "needs_person") nextPatch.human_review = true;
  if (nextPatch.status === "queued" || nextPatch.status === "repairing" || nextPatch.status === "done") {
    if (nextPatch.human_review == null) nextPatch.human_review = false;
  }
  Object.assign(job, nextPatch);
  job.status = jobStatus(job);
  job.audit = [{
    at: new Date().toISOString(),
    action: action || "dashboard_update",
    by: "officer",
    patch: nextPatch
  }, ...job.audit].slice(0, 20);

  const overrides = loadOverrides();
  overrides[id] = {
    status: job.status,
    human_review: !!job.human_review,
    note: job.note,
    repair_verified: job.repair_verified,
    audit: job.audit
  };
  localStorage.setItem(OVERRIDE_KEY, JSON.stringify(overrides));

  const payload = {
    group_id: id,
    id,
    split: job.split || "mobile",
    class_slug: job.class_slug,
    urgency: job.urgency,
    impact_index: job.impact_index,
    impact: job.impact_index,
    area: job.area,
    obstruction: job.obstruction,
    human_review: !!job.human_review,
    note: job.note || "",
    lat: job.lat,
    lon: job.lon,
    place: job.place || "",
    photo: job.photo,
    seg_overlay: job.seg_overlay,
    after_photo: job.after_photo,
    prediction_set: job.prediction_set || [],
    quality_ok: job.quality_ok,
    quality_score: job.quality_score,
    quality_issues: job.quality_issues || [],
    redacted: !!job.redacted,
    repair_verified: job.repair_verified,
    repair_change: job.repair_change,
    audit: job.audit,
    status: job.status,
    created_at: job.created_at || new Date().toISOString()
  };

  const liveIdx = LIVE_JOBS.findIndex((x) => (x.group_id || x.id) === id);
  if (liveIdx >= 0) LIVE_JOBS[liveIdx] = { ...LIVE_JOBS[liveIdx], ...payload };
  else LIVE_JOBS.unshift(payload);

  skipPullUntil = Date.now() + 3000;

  try {
    const res = await fetch("/api/jobs", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    setSync(true, "Status saved · " + id + " → " + statusInfo(job.status).label);
  } catch (err) {
    setSync(false, "Status saved on this browser · API offline");
  }
  rebuild();
  draw();
  const fresh = JOBS.find((x) => x.group_id === id) || job;
  selected = id;
  showDetail(fresh);
}


function rebuild() {
  const deleted = new Set(loadDeleted());
  const seen = new Set();
  JOBS = [];
  LIVE_JOBS.forEach((j) => {
    const id = j.group_id || j.id;
    if (!id || seen.has(id) || deleted.has(id)) return;
    seen.add(id);
    JOBS.push(normalize(j, true));
  });
  SEED_JOBS.forEach((j) => {
    const id = j.group_id || j.id;
    if (!id || seen.has(id) || deleted.has(id)) return;
    seen.add(id);
    JOBS.push(normalize(j, false));
  });
  applyOverrides();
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
    human_review: false,
    note: j.note || "",
    lat: j.lat == null || j.lat === "" ? null : Number(j.lat),
    lon: j.lon == null || j.lon === "" ? null : Number(j.lon),
    class_confidence: j.class_confidence == null || j.class_confidence === "" ? null : Number(j.class_confidence),
    unsure_flag: !!j.unsure_flag,
    photo: usablePhoto(j.photo || j.seg_overlay),
    seg_overlay: usablePhoto(j.seg_overlay),
    after_photo: usablePhoto(j.after_photo),
    place: j.place || "",
    prediction_set: Array.isArray(j.prediction_set) ? j.prediction_set : [],
    quality_ok: j.quality_ok,
    quality_score: j.quality_score,
    quality_issues: j.quality_issues || [],
    redacted: !!j.redacted,
    repair_verified: j.repair_verified,
    repair_change: j.repair_change,
    audit: Array.isArray(j.audit) ? j.audit : [],
    status: j.stage && j.stage !== "Done" ? "running" : (j.status || "queued"),
    stage: j.stage || "",
    fee: j.fee == null || j.fee === "" ? null : Number(j.fee),
    created_at: j.created_at || null,
    live: !!live
  };
}

function current() {
  const q = query.trim().toLowerCase();
  return JOBS.filter((j) => {
    if (classSlug !== "all" && j.stage === "Done" && j.class_slug !== classSlug) return false;
    if (!q) return true;
    return (j.group_id + " " + pretty(j.class_slug) + " " + j.class_slug).toLowerCase().indexOf(q) >= 0;
  }).sort((a, b) =>
    Number(isProcessing(b)) - Number(isProcessing(a)) ||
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

function usablePhoto(photo) {
  if (!photo || typeof photo !== "string") return null;
  const ok =
    photo.startsWith("data:image/") ||
    /^https?:\/\//i.test(photo) ||
    photo.startsWith("thumbs/") ||
    photo.startsWith("photos/") ||
    photo.startsWith("/dashboard/thumbs/") ||
    photo.startsWith("/dashboard/photos/") ||
    photo.startsWith("./") ||
    photo.startsWith("/");
  if (!ok) return null;
  if (photo.startsWith("data:image/") && photo.length < 800) return null;
  return photo;
}

function locationLabel(j) {
  if (j.place) return j.place;
  if (j.lat == null || j.lon == null) return "No location";
  return Number(j.lat).toFixed(3) + ", " + Number(j.lon).toFixed(3);
}

const placeCache = new Map();
async function resolvePlace(j) {
  if (!j || j.place || j.lat == null || j.lon == null) return;
  const key = Number(j.lat).toFixed(3) + "," + Number(j.lon).toFixed(3);
  if (placeCache.has(key)) {
    j.place = placeCache.get(key);
    return;
  }
  try {
    const url =
      "https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=" +
      encodeURIComponent(j.lat) +
      "&lon=" +
      encodeURIComponent(j.lon) +
      "&zoom=14&addressdetails=1";
    const res = await fetch(url, { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error("geocode");
    const data = await res.json();
    const addr = data.address || {};
    const parts = [];
    ["neighbourhood", "suburb", "quarter", "city_district", "town", "village", "city", "municipality", "county"].forEach((field) => {
      if (addr[field] && !parts.includes(addr[field]) && parts.length < 2) parts.push(addr[field]);
    });
    if (addr.state && !parts.includes(addr.state)) parts.push(addr.state);
    let label = parts.slice(0, 3).join(", ");
    if (!label) label = (data.name || data.display_name || "").split(",")[0] || key;
    if (addr.country_code) label += " (" + String(addr.country_code).toUpperCase() + ")";
    j.place = label;
    placeCache.set(key, label);
  } catch (err) {
    j.place = key;
    placeCache.set(key, key);
  }
}

function placeholder(cls) {
  const ph = document.createElement("div");
  ph.className = cls || "ph";
  return ph;
}

function photoNode(j, cls) {
  const src = usablePhoto(j.photo);
  if (!src) return placeholder(cls);
  const img = document.createElement("img");
  img.className = cls || "";
  img.alt = pretty(j.class_slug);
  img.src = src;
  img.addEventListener("error", () => {
    img.replaceWith(placeholder(cls));
  });
  img.addEventListener("click", (event) => {
    event.stopPropagation();
    event.preventDefault();
    selectJob(j.group_id, false);
    openLightbox(j);
  });
  return img;
}

function openLightbox(j) {
  const src = usablePhoto(j && j.photo);
  if (!src) return;
  document.getElementById("lightboxImg").src = src;
  document.getElementById("lightboxCap").textContent =
    pretty(j.class_slug) + " · " + j.group_id + " · urgency " + j.urgency + " " + LEVEL[j.urgency];
  document.getElementById("lightbox").hidden = false;
}

function closeLightbox() {
  document.getElementById("lightbox").hidden = true;
}

function exportDashSummary() {
  const rows = current();
  const header = ["id","class","urgency","impact","split","human_review","lat","lon","place","prediction_set","quality_ok","repair_verified","note"];
  const lines = [header.join(",")];
  rows.forEach((j) => {
    lines.push([
      j.group_id,
      j.class_slug,
      j.urgency,
      Number(j.impact_index).toFixed(3),
      j.split,
      j.human_review,
      j.lat,
      j.lon,
      JSON.stringify(j.place || ""),
      JSON.stringify((j.prediction_set || []).join("|")),
      j.quality_ok,
      j.repair_verified,
      JSON.stringify(j.note || "")
    ].join(","));
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "urbanrepair360_dashboard_summary.csv";
  a.click();
  URL.revokeObjectURL(url);
}

function showDetail(j) {
  const box = document.getElementById("detail");
  box.replaceChildren();
  if (!j) {
    const ph = document.createElement("div");
    ph.className = "ph";
    const copy = document.createElement("div");
    const h = document.createElement("h3");
    h.textContent = "Select a report";
    const p = document.createElement("p");
    p.textContent = "Select a report to view its photo, class, and urgency.";
    copy.append(h, p);
    box.append(ph, copy);
    return;
  }
  const copy = document.createElement("div");
  const h = document.createElement("h3");
  const processing = isProcessing(j);
  h.textContent = processing ? "In progress · " + j.group_id : j.group_id + " · " + pretty(j.class_slug);
  const p = document.createElement("p");
  const gps = locationLabel(j);
  const bits = processing
    ? ["Report received", "Assessment in progress · " + stageLabel(j.stage), gps]
    : [
      "Urgency " + j.urgency + " " + LEVEL[j.urgency],
      "impact " + Number(j.impact_index).toFixed(2),
      "area " + Number(j.area).toFixed(3),
      gps
    ];
  if (j.class_confidence != null && Number.isFinite(j.class_confidence)) {
    bits.push("confidence " + Number(j.class_confidence).toFixed(2));
  }
  if (j.fee != null && j.fee !== "") bits.push("fee Rs. " + j.fee);
  if (j.prediction_set && j.prediction_set.length) bits.push("set: " + j.prediction_set.map(pretty).join(", "));
  if (j.unsure_flag) bits.push("low confidence");
  if (j.quality_ok === false) bits.push("quality flagged");
  if (j.redacted) bits.push("redacted");
  if (j.repair_verified === true) bits.push("repair verified");
  if (j.repair_verified === false) bits.push("repair not verified");
  if (j.note) bits.push(j.note);
  if (j.live) bits.push("Field report");
  p.textContent = bits.join(" · ");
  copy.append(h, p);
  if (processing) copy.append(progressNode(j.stage));
  if (j.after_photo) {
    const pair = document.createElement("div");
    pair.style.display = "grid";
    pair.style.gridTemplateColumns = "1fr 1fr";
    pair.style.gap = "8px";
    pair.style.marginTop = "8px";
    const before = photoNode(j, "");
    const after = photoNode({ photo: j.after_photo, class_slug: j.class_slug, group_id: j.group_id }, "");
    pair.append(before, after);
    copy.append(pair);
    const cap = document.createElement("p");
    cap.textContent = "Before · After";
    copy.append(cap);
  }
  if (j.audit && j.audit.length) {
    const audit = document.createElement("p");
    audit.style.marginTop = "8px";
    audit.textContent = "Audit: " + j.audit.slice(0, 3).map((a) => a.action).join(" → ");
    copy.append(audit);
  }
  const currentStatus = jobStatus(j);
  if (!processing) {
  const statusRow = document.createElement("div");
  statusRow.className = "status-row";
  const statusLabel = document.createElement("span");
  statusLabel.className = "label";
  statusLabel.textContent = "Current status";
  statusRow.append(statusLabel, statusChip(currentStatus));
  copy.append(statusRow);

  const actions = document.createElement("div");
  actions.className = "dash-actions";
  const mk = (label, status, patch, action) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.status = status;
    btn.textContent = label;
    if (status === currentStatus) btn.classList.add("on");
    btn.onclick = async () => {
      actions.querySelectorAll("button").forEach((b) => { b.disabled = true; });
      await updateDashJob(j, patch, action);
    };
    return btn;
  };
  actions.append(
    mk("Return to queue", "queued", { status: "queued", human_review: false }, "confirm_queue"),
    mk("Mark as repairing", "repairing", { status: "repairing", human_review: false }, "repairing"),
    mk("Mark as complete", "done", { status: "done", human_review: false, repair_verified: true }, "mark_done")
  );
  copy.append(actions);
  }

  const danger = document.createElement("div");
  danger.className = "dash-actions danger-row";
  const delBtn = document.createElement("button");
  delBtn.type = "button";
  delBtn.className = "danger";
  delBtn.textContent = "Delete report";
  delBtn.onclick = async () => {
    const id = j.group_id || j.id;
    const label = pretty(j.class_slug) + " · " + id;
    if (!confirm("Delete this report?\n\n" + label + "\n\nThis removes it from the queue and the field app.")) return;
    delBtn.disabled = true;
    await deleteDashJob(j, true);
  };
  danger.append(delBtn);
  copy.append(danger);

  box.append(photoNode({ photo: j.seg_overlay || j.photo, class_slug: j.class_slug, group_id: j.group_id }, ""), copy);
  if (j.lat != null && !j.place) {
    resolvePlace(j).then(() => {
      if (selected === j.group_id) showDetail(j);
      const rowMeta = document.querySelector('.job[data-id="' + j.group_id + '"] .meta');
      if (rowMeta) {
        rowMeta.textContent = isProcessing(j)
          ? j.group_id + " · report received"
          : j.group_id + " · impact " + Number(j.impact_index).toFixed(2) + " · " + locationLabel(j);
      }
    });
  }
}

function focusMapOnJob(j) {
  if (!streetMap || !j) return;
  const lat = j.lat == null || j.lat === "" ? NaN : Number(j.lat);
  const lon = j.lon == null || j.lon === "" ? NaN : Number(j.lon);
  const note = document.getElementById("mapnote");
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
    if (note) note.textContent = "No location for this report";
    return;
  }
  const go = () => {
    streetMap.invalidateSize();
    const zoom = Math.max(15, Math.min(17, streetMap.getZoom() || 15));
    if (typeof streetMap.flyTo === "function") {
      streetMap.flyTo([lat, lon], zoom, { animate: true, duration: 0.75 });
    } else {
      streetMap.setView([lat, lon], zoom, { animate: true });
    }
    if (note) {
      note.textContent =
        "Focused · " + (j.place || lat.toFixed(4) + ", " + lon.toFixed(4));
    }
  };
  // Detail panel height changes after click; wait for layout then move the map.
  requestAnimationFrame(() => {
    setTimeout(go, 60);
  });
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
  // Always move map when a list case is clicked; also when pin is clicked after filters.
  focusMapOnJob(j);
  // Rebuild pins so selected marker is larger, without resetting the whole map bounds.
  redrawPinsOnly();
}

function redrawPinsOnly() {
  if (!streetMap || !pinLayer) return;
  const view = current();
  const pins = view.filter((j) => j.lat != null && j.lon != null && Number.isFinite(Number(j.lat)) && Number.isFinite(Number(j.lon)));
  pinLayer.clearLayers();
  pins.forEach((j) => {
    const marker = L.circleMarker([Number(j.lat), Number(j.lon)], {
      radius: j.group_id === selected ? 11 : 7,
      color: j.group_id === selected ? "#0f5f5a" : "#ffffff",
      weight: j.group_id === selected ? 3 : 2,
      fillColor: PIN[j.urgency] || "#0f5f5a",
      fillOpacity: 0.95
    });
    marker.on("click", () => selectJob(j.group_id, true));
    marker.addTo(pinLayer);
  });
}

function draw() {
  const view = current();
  const pins = view.filter((j) => j.lat != null && j.lon != null && Number.isFinite(Number(j.lat)) && Number.isFinite(Number(j.lon)));
  const urgent = view.filter((j) => j.urgency === 4).length;
  const processingCount = view.filter(isProcessing).length;
  document.getElementById("stats").replaceChildren(
    stat(view.length, "Reports"),
    stat(processingCount, "In progress"),
    stat(urgent, "Urgency 4"),
    stat(view.filter((j) => jobStatus(j) === "queued").length, "Queued")
  );
  if (typeof L === "undefined") {
    const note = document.getElementById("mapnote");
    if (note) note.textContent = "Map unavailable. The report list is still available.";
  } else {
    if (!streetMap) {
      streetMap = L.map("map", { scrollWheelZoom: true });
      L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", {
        maxZoom: 19,
        attribution: "Tiles &copy; Esri"
      }).addTo(streetMap);
      pinLayer = L.layerGroup().addTo(streetMap);
    }
    pinLayer.clearLayers();
    const note = document.getElementById("mapnote");
    if (!pins.length) {
      streetMap.setView([6.93, 79.86], 11);
      note.textContent = "No locations in this view";
    } else {
      pins.forEach((j) => {
        const marker = L.circleMarker([Number(j.lat), Number(j.lon)], {
          radius: j.group_id === selected ? 11 : 7,
          color: j.group_id === selected ? "#0f5f5a" : "#ffffff",
          weight: j.group_id === selected ? 3 : 2,
          fillColor: PIN[j.urgency] || "#0f5f5a",
          fillOpacity: 0.95
        });
        marker.on("click", () => selectJob(j.group_id, true));
        marker.addTo(pinLayer);
      });
      if (fitNext) {
        streetMap.fitBounds(pins.map((j) => [Number(j.lat), Number(j.lon)]), { padding: [24, 24] });
      }
      if (!selected) note.textContent = pins.length + " locations";
      else note.textContent = pins.length + " locations · report selected";
    }
    fitNext = false;
    setTimeout(() => streetMap.invalidateSize(), 80);
  }

  const list = document.getElementById("rows");
  list.replaceChildren();
  if (!view.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "No reports yet.";
    list.append(empty);
  }
  view.forEach((j) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "job" + (j.group_id === selected ? " selected" : "");
    row.dataset.id = j.group_id;
    const text = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title-row";
    const processing = isProcessing(j);
    const h = document.createElement("h3");
    h.textContent = processing ? "In progress" : pretty(j.class_slug);
    const pill = document.createElement("span");
    pill.className = "pill " + (processing ? "u2" : "u" + j.urgency);
    pill.textContent = processing ? stageLabel(j.stage) : (j.urgency + " " + LEVEL[j.urgency]);
    title.append(h, pill);
    if (!processing) title.append(statusChip(jobStatus(j)));
    const meta = document.createElement("p");
    meta.className = "meta";
    const gps = locationLabel(j);
    meta.textContent = processing
      ? j.group_id + " · report received"
      : j.group_id + " · impact " + Number(j.impact_index).toFixed(2)
        + (j.fee != null && j.fee !== "" ? " · fee Rs. " + j.fee : "")
        + " · " + gps;
    text.append(title, meta);
    if (processing) text.append(progressNode(j.stage));
    row.append(photoNode(j, ""), text);
    row.onclick = () => selectJob(j.group_id, false);
    list.append(row);
  });
  document.getElementById("foot").textContent =
    view.length + (view.length === 1 ? " report" : " reports");
  if (selected && !view.some((j) => j.group_id === selected)) showDetail(null);
}

async function pullInbox() {
  if (Date.now() < skipPullUntil) return;
  try {
    const res = await fetch("/api/jobs", { cache: "no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    LIVE_JOBS = Array.isArray(data.jobs) ? data.jobs : [];
    rebuild();
    const processing = LIVE_JOBS.filter((j) => j.stage !== "Done").length;
    setSync(true, LIVE_JOBS.length + " reports · " + processing + " in progress");
    draw();
    if (selected) {
      const fresh = JOBS.find((x) => x.group_id === selected);
      if (fresh) showDetail(fresh);
    }
  } catch (err) {
    // Same-browser fallback when API is offline
    try {
      const inbox = JSON.parse(localStorage.getItem("ur360_dashboard_inbox_v1") || "[]");
      LIVE_JOBS = inbox;
      rebuild();
      setSync(false, "Report list is offline");
      draw();
    } catch (e) {
      setSync(false, "Report list is offline");
    }
  }
}

async function boot() {
  SEED_JOBS = [];
  rebuild();
  draw();
  showDetail(null);
  setSync(true, "Awaiting reports");
  pullInbox();
  setInterval(pullInbox, 2000);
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

const exportBtn = document.getElementById("exportDashBtn");
if (exportBtn) exportBtn.addEventListener("click", exportDashSummary);

boot();
