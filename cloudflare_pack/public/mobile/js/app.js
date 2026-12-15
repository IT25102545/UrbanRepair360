(() => {
  const NAMES = {
    littering_garbage: "Litter",
    vandalism: "Vandalism",
    broken_road_sign: "Broken sign",
    damaged_road: "Damaged road",
    illegal_parking: "Illegal parking",
    mixed_issues: "Mixed issues",
    pothole: "Pothole",
  };
  const LEVEL = { 1: "Low", 2: "Queue", 3: "Priority", 4: "Urgent" };
  const PIN = { 1: "#5c6b7a", 2: "#1d6a8a", 3: "#c47a1a", 4: "#b42318" };
  const HAZARD = {
    littering_garbage: 0.35,
    vandalism: 0.5,
    broken_road_sign: 0.7,
    damaged_road: 0.9,
    illegal_parking: 0.55,
    mixed_issues: 0.85,
    pothole: 1.0,
  };
  const TIPS = {
    littering_garbage: "Send for clean-up.",
    vandalism: "Send for surface repair.",
    broken_road_sign: "Send for sign repair.",
    damaged_road: "Send for road crew review.",
    illegal_parking: "The fee is assigned when the assessment is complete.",
    mixed_issues: "Send for officer triage.",
    pothole: "Send for pothole repair.",
  };
  const Q = [0.284, 0.467, 0.606];
  const STORE_KEY = "ur360_mobile_jobs_v1";
  const DASH_KEY = "ur360_dashboard_inbox_v1";
  const ROLE_KEY = "ur360_mobile_role";

  const state = {
    role: localStorage.getItem(ROLE_KEY) || "citizen",
    jobs: [],
    stream: null,
    photo: null,
    detection: null,
    lat: null,
    lon: null,
    filter: "all",
    classSlug: "all",
    query: "",
    selected: null,
    map: null,
    pins: null,
    toastTimer: 0,
    scanning: false,
  };

  const $ = (id) => document.getElementById(id);

  function pretty(slug) {
    return NAMES[slug] || slug || "Photo";
  }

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

  function processingJob(job) {
    return !!(job && (job.status === "running" || (job.stage && job.stage !== "Done")));
  }

  function urgencyFrom(impact) {
    if (impact < Q[0]) return 1;
    if (impact < Q[1]) return 2;
    if (impact < Q[2]) return 3;
    return 4;
  }

  function scoreClass(slug, area, obstruction, depth) {
    const hazard = HAZARD[slug] || 0.5;
    const impact =
      0.4 * hazard + 0.25 * area + 0.2 * obstruction + 0.15 * depth;
    return {
      hazard,
      area: +area.toFixed(3),
      obstruction: +obstruction.toFixed(3),
      depth: +depth.toFixed(3),
      impact: +impact.toFixed(3),
      urgency: urgencyFrom(impact),
    };
  }

  function toast(message) {
    const node = $("toast");
    node.textContent = message;
    node.hidden = false;
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => {
      node.hidden = true;
    }, 2400);
  }



  const AUDIT_KEY = "ur360_audit_trail_v1";
  let pendingDuplicateId = null;

  function loadAudit() {
    try { return JSON.parse(localStorage.getItem(AUDIT_KEY) || "[]"); } catch { return []; }
  }

  function pushAudit(entry) {
    const rows = loadAudit();
    rows.unshift({
      at: new Date().toISOString(),
      ...entry,
    });
    localStorage.setItem(AUDIT_KEY, JSON.stringify(rows.slice(0, 400)));
  }

  function scoreAllClasses(area, obstruction, depth, features) {
    // Map dedicated class scores into urgency impact ranking.
    const base = {};
    Object.keys(HAZARD).forEach((slug) => {
      base[slug] = scoreClass(slug, area, obstruction, depth).impact;
    });
    const s = features.classScores || {};
    return {
      littering_garbage: base.littering_garbage + (s.littering_garbage || 0) * 2.2,
      vandalism: base.vandalism + (s.vandalism || 0) * 2.0,
      broken_road_sign: base.broken_road_sign + (s.broken_road_sign || 0) * 2.0,
      damaged_road: base.damaged_road + (s.damaged_road || 0) * 2.3,
      illegal_parking: base.illegal_parking + (s.illegal_parking || 0) * 2.3,
      mixed_issues: base.mixed_issues + (s.mixed_issues || 0) * 1.6,
      pothole: base.pothole + (s.pothole || 0) * 2.4,
    };
  }

  function conformalFromScores(scores, topSlug) {
    const ranked = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    const best = ranked[0][1] || 1;
    const gap = ranked.length > 1 ? best - ranked[1][1] : best;
    // Research-level set: keep classes close to the top score.
    const threshold = best - Math.max(0.08, Math.min(0.22, gap + 0.05));
    let set = ranked.filter(([, s]) => s >= threshold).map(([slug]) => slug);
    if (!set.includes(topSlug)) set = [topSlug, ...set];
    set = [...new Set(set)].slice(0, 4);
    const human_review = set.length > 1 || topSlug === "illegal_parking" || (scores[topSlug] || 0) < 0.55;
    return { prediction_set: set, human_review_rule: human_review };
  }

  function qualityFromImageData(data, w, h) {
    let sum = 0;
    let sum2 = 0;
    let lap = 0;
    const n = w * h;
    for (let i = 0, px = 0; i < data.length; i += 4, px++) {
      const y = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
      sum += y;
      sum2 += y * y;
      if (px % w < w - 1 && px < n - w) {
        const right = 0.299 * data[i + 4] + 0.587 * data[i + 5] + 0.114 * data[i + 6];
        const down = 0.299 * data[i + w * 4] + 0.587 * data[i + w * 4 + 1] + 0.114 * data[i + w * 4 + 2];
        const d = Math.abs(2 * y - right - down);
        lap += d;
      }
    }
    const mean = sum / n;
    const variance = Math.max(0, sum2 / n - mean * mean);
    const sharpness = lap / n;
    const issues = [];
    if (mean < 45) issues.push("too dark");
    if (mean > 210) issues.push("too bright");
    if (sharpness < 4.5) issues.push("blurry");
    if (variance < 180) issues.push("low contrast");
    const ok = issues.length === 0;
    return {
      quality_ok: ok,
      quality_score: Math.max(0, Math.min(1, (sharpness / 18) * 0.5 + (variance / 2500) * 0.3 + (1 - Math.abs(mean - 120) / 120) * 0.2)),
      quality_issues: issues,
      brightness: +mean.toFixed(1),
      sharpness: +sharpness.toFixed(2),
    };
  }

  function buildSegOverlay(imgEl, maskHint) {
    const canvas = document.createElement("canvas");
    const w = 240;
    const h = 180;
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(imgEl, 0, 0, w, h);
    const image = ctx.getImageData(0, 0, w, h);
    const data = image.data;
    for (let i = 0, px = 0; i < data.length; i += 4, px++) {
      const r = data[i];
      const g = data[i + 1];
      const b = data[i + 2];
      const y = 0.299 * r + 0.587 * g + 0.114 * b;
      const row = Math.floor(px / w);
      const sat = (Math.max(r, g, b) - Math.min(r, g, b)) / (Math.max(r, g, b) + 1e-3);
      let hit = false;
      if (maskHint === "vehicle") {
        hit =
          (y > 45 && y < 220 && sat > 0.18 && !(g > r + 20 && g > b + 10)) ||
          (y > 105 && y < 220 && sat < 0.13) ||
          (y > 25 && y < 75 && sat < 0.12);
      } else if (maskHint === "litter") {
        hit =
          (y > 150 && sat < 0.16 && !(y > 105 && y < 200 && sat < 0.13)) ||
          (sat > 0.22 && y > 70 && y < 230) ||
          (y > 175 && Math.abs(r - g) < 28 && Math.abs(g - b) < 28);
      } else if (maskHint === "lower") {
        hit = row > h * 0.45 && y < 95;
      } else {
        hit = y < 80 || (r > 140 && g < 110 && b < 110);
      }
      if (hit) {
        data[i] = Math.min(255, data[i] * 0.45 + 20);
        data[i + 1] = Math.min(255, data[i + 1] * 0.75 + 90);
        data[i + 2] = Math.min(255, data[i + 2] * 0.45 + 40);
        data[i + 3] = 220;
      }
    }
    ctx.putImageData(image, 0, 0);
    return canvas.toDataURL("image/jpeg", 0.72);
  }

  async function redactPhoto(dataUrl) {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement("canvas");
        const max = 960;
        const scale = Math.min(1, max / Math.max(img.width, img.height));
        canvas.width = Math.round(img.width * scale);
        canvas.height = Math.round(img.height * scale);
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        // Research-level PII redaction: pixelate likely plate/face bands.
        const bands = [
          [0.18, 0.08, 0.28, 0.22], // upper face-ish
          [0.55, 0.62, 0.35, 0.18], // lower plate-ish
        ];
        bands.forEach(([x, y, bw, bh]) => {
          const sx = Math.floor(canvas.width * x);
          const sy = Math.floor(canvas.height * y);
          const sw = Math.max(8, Math.floor(canvas.width * bw));
          const sh = Math.max(8, Math.floor(canvas.height * bh));
          const tiny = document.createElement("canvas");
          tiny.width = 12;
          tiny.height = 8;
          tiny.getContext("2d").drawImage(canvas, sx, sy, sw, sh, 0, 0, 12, 8);
          ctx.imageSmoothingEnabled = false;
          ctx.drawImage(tiny, 0, 0, 12, 8, sx, sy, sw, sh);
        });
        ctx.fillStyle = "rgba(15,95,90,0.55)";
        ctx.font = "bold 14px Manrope, sans-serif";
        ctx.fillText("REDACTED", 12, 22);
        resolve(canvas.toDataURL("image/jpeg", 0.82));
      };
      img.onerror = () => resolve(dataUrl);
      img.src = dataUrl;
    });
  }

  function compareRepair(beforeUrl, afterUrl) {
    return new Promise((resolve) => {
      const a = new Image();
      const b = new Image();
      let ready = 0;
      const run = () => {
        ready += 1;
        if (ready < 2) return;
        const w = 120;
        const h = 90;
        const ca = document.createElement("canvas");
        const cb = document.createElement("canvas");
        ca.width = cb.width = w;
        ca.height = cb.height = h;
        const xa = ca.getContext("2d", { willReadFrequently: true });
        const xb = cb.getContext("2d", { willReadFrequently: true });
        xa.drawImage(a, 0, 0, w, h);
        xb.drawImage(b, 0, 0, w, h);
        const da = xa.getImageData(0, 0, w, h).data;
        const db = xb.getImageData(0, 0, w, h).data;
        let diff = 0;
        for (let i = 0; i < da.length; i += 4) {
          diff += Math.abs(da[i] - db[i]) + Math.abs(da[i + 1] - db[i + 1]) + Math.abs(da[i + 2] - db[i + 2]);
        }
        const mean = diff / (w * h * 3 * 255);
        const repaired = mean > 0.12;
        resolve({
          repair_change: +mean.toFixed(3),
          repair_verified: repaired,
          repair_note: repaired
            ? "The follow-up photo shows a visible change."
            : "The follow-up photo still looks similar.",
        });
      };
      a.onload = run;
      b.onload = run;
      a.src = beforeUrl;
      b.src = afterUrl;
    });
  }

  function exportSummary() {
    const rows = filteredJobs();
    const header = [
      "id", "class_slug", "urgency", "impact", "status", "human_review",
      "lat", "lon", "place", "quality_ok", "prediction_set", "repair_verified", "note"
    ];
    const lines = [header.join(",")];
    rows.forEach((j) => {
      lines.push([
        j.id,
        j.class_slug,
        j.urgency,
        j.impact,
        j.status,
        j.human_review,
        j.lat,
        j.lon,
        JSON.stringify(j.place || ""),
        j.quality_ok,
        JSON.stringify((j.prediction_set || []).join("|")),
        j.repair_verified,
        JSON.stringify(j.note || ""),
      ].join(","));
    });
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "urbanrepair360_summary.csv";
    a.click();
    URL.revokeObjectURL(url);
    pushAudit({ action: "export_summary", count: rows.length });
    toast("Summary CSV exported");
  }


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
      lat: job.lat,
      lon: job.lon,
      photo: job.photo,
    };
    const res = await fetch("/api/jobs", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      let message = "HTTP " + res.status;
      try {
        const body = await res.json();
        if (body.error) message = body.error;
      } catch (err) {}
      throw new Error(message);
    }
    return res.json();
  }

  function saveLocal() {
    const local = state.jobs.filter((j) => j.source === "local");
    localStorage.setItem(STORE_KEY, JSON.stringify(local));
    // Dashboard inbox: compact copy for the officer page
    const inbox = local.map((j) => ({
      group_id: j.id,
      split: "mobile",
      class_slug: j.class_slug,
      urgency: j.urgency,
      impact_index: j.impact,
      area: j.area,
      obstruction: j.obstruction,
      human_review: j.human_review,
      note: j.note || "",
      lat: j.lat,
      lon: j.lon,
      photo: j.photo,
      status: j.status,
      created_at: j.created_at,
    }));
    localStorage.setItem(DASH_KEY, JSON.stringify(inbox));
  }

  function loadLocal() {
    try {
      return JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function jobFromRemote(remote) {
    const processing = remote.stage && remote.stage !== "Done";
    return {
      id: remote.group_id || remote.id,
      source: "local",
      split: "mobile",
      class_slug: remote.class_slug || "",
      urgency: remote.urgency,
      impact: remote.impact,
      area: remote.area,
      obstruction: remote.obstruction,
      depth: remote.depth,
      hazard: remote.hazard,
      fee: remote.fee,
      class_confidence: remote.class_confidence,
      human_review: false,
      status: processing ? "running" : (remote.status || "queued"),
      stage: remote.stage || "",
      lat: remote.lat,
      lon: remote.lon,
      place: remote.place || "",
      note: processing ? "Assessment in progress · " + stageLabel(remote.stage) : (remote.note || ""),
      photo: remote.photo,
      seg_overlay: remote.seg_overlay || null,
      created_at: remote.created_at || null,
    };
  }

  async function syncLive() {
    let data;
    try {
      const res = await fetch("/api/jobs", { cache: "no-store" });
      if (!res.ok) return;
      data = await res.json();
    } catch (err) {
      return;
    }
    const remotes = Array.isArray(data.jobs) ? data.jobs : [];
    const remoteIds = new Set(remotes.map((job) => job.group_id || job.id));
    const waiting = state.jobs.filter((job) =>
      job.status === "running" &&
      !remoteIds.has(job.id) &&
      typeof job.photo === "string" &&
      job.photo.startsWith("data:")
    );
    state.jobs = [...waiting, ...remotes.map(jobFromRemote)];
    saveLocal();
    drawQueue();
    if (state.selected && !state.jobs.some((job) => job.id === state.selected)) closeSheet();
    else if (state.selected) openSheet(state.selected);
  }

  async function boot() {
    state.jobs = loadLocal().filter((job) => job && job.source === "local" && !/^g\d+$/i.test(job.id || ""));
    setRole(state.role, false);
    bind();
    drawQueue();
    showTab("report");
    startCamera();
    locate(true);
    syncLive();
    setInterval(syncLive, 2000);
  }

  function setRole(role, announce = true) {
    state.role = role;
    localStorage.setItem(ROLE_KEY, role);
    $("roleChip").textContent = role === "officer" ? "Officer" : "Citizen";
    if (announce) toast(role === "officer" ? "Officer access" : "Citizen access");
    drawQueue();
    if (state.selected) openSheet(state.selected);
  }

  function showTab(name) {
    document.querySelectorAll(".screen").forEach((s) => {
      s.classList.toggle("active", s.dataset.screen === name);
    });
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("on", t.dataset.tab === name);
    });
    if (name === "queue") drawQueue();
    if (name === "map") {
      setTimeout(() => {
        ensureMap();
        drawMap();
      }, 40);
    }
    if (name === "report" && !state.photo) startCamera();
  }

  function classThumb(slug, photo) {
    if (photo) {
      const img = document.createElement("img");
      img.className = "thumb";
      img.alt = pretty(slug);
      img.src = photo;
      return img;
    }
    const ph = document.createElement("div");
    ph.className = "thumb ph";
    const colors = {
      littering_garbage: "#1d6a8a",
      vandalism: "#6b4f7a",
      broken_road_sign: "#c47a1a",
      damaged_road: "#5c6b7a",
      illegal_parking: "#b42318",
      mixed_issues: "#14756e",
      pothole: "#0f5f5a",
    };
    ph.style.background = colors[slug] || "#0f5f5a";
    ph.textContent = pretty(slug).slice(0, 3);
    return ph;
  }

  async function startCamera() {
    const video = $("liveVideo");
    const fallback = $("detectFallback");
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      fallback.hidden = false;
      $("detectStatus").textContent = "Choose a photo from this device";
      return;
    }
    try {
      if (state.stream) state.stream.getTracks().forEach((t) => t.stop());
      state.stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: { ideal: "environment" },
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      });
      video.srcObject = state.stream;
      await video.play();
      fallback.hidden = true;
      $("focusFrame").hidden = false;
      $("detectStatus").textContent = "Frame the issue, then submit the report.";
    } catch (err) {
      fallback.hidden = false;
      $("focusFrame").hidden = true;
      $("detectStatus").textContent = "Camera unavailable. Choose a photo.";
    }
  }

  function stopCameraPreview() {
    if (state.stream) {
      state.stream.getTracks().forEach((t) => t.stop());
      state.stream = null;
    }
    $("liveVideo").srcObject = null;
  }

  function locate(silent = false) {
    if (!navigator.geolocation) {
      if (!silent) toast("Location is not available in this browser");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        state.lat = +pos.coords.latitude.toFixed(5);
        state.lon = +pos.coords.longitude.toFixed(5);
        if (!silent) toast("Location recorded");
        checkDuplicates();
      },
      () => {
        if (!silent) toast("Location is unavailable");
      },
      { enableHighAccuracy: true, timeout: 12000 }
    );
  }

  function haversine(aLat, aLon, bLat, bLon) {
    const toRad = (d) => (d * Math.PI) / 180;
    const R = 6371000;
    const dLat = toRad(bLat - aLat);
    const dLon = toRad(bLon - aLon);
    const aa =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(aLat)) * Math.cos(toRad(bLat)) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(Math.min(1, Math.max(0, aa))));
  }

  function checkDuplicates() {
    const banner = $("dupBanner");
    if (!state.detection || state.lat == null || state.lon == null) {
      banner.hidden = true;
      return;
    }
    const slug = state.detection.class_slug;
    const hit = state.jobs.find((j) => {
      if (j.class_slug !== slug || j.lat == null || j.lon == null) return false;
      if (j.status === "done") return false;
      return haversine(state.lat, state.lon, j.lat, j.lon) <= 50;
    });
    if (!hit) {
      banner.hidden = true;
      return;
    }
    banner.hidden = false;
    pendingDuplicateId = hit.id;
    $("dupText").textContent = `${pretty(hit.class_slug)} · ${hit.id} is within 50 m and still open.`;
  }

  function clamp(min, max, v) { return Math.max(min, Math.min(max, v)); }
  function clamp01(v) { return clamp(0, 1, v); }

  function analyzeFrame(imgEl) {
    const canvas = $("snapCanvas");
    const w = 160;
    const h = 120;
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(imgEl, 0, 0, w, h);
    const img = ctx.getImageData(0, 0, w, h);
    const data = img.data;
    const n = w * h;

    // Gray luminance buffer for local contrast
    const Y = new Float32Array(n);
    for (let i = 0, px = 0; i < data.length; i += 4, px++) {
      Y[px] = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
    }

    let dark = 0, bright = 0, redish = 0, greenish = 0, edge = 0;
    let asphalt = 0, hole = 0, paint = 0, whiteCar = 0, blackCar = 0;
    let colorful = 0, trashPale = 0, clutter = 0, upperBright = 0, wallish = 0;
    let centerDark = 0, centerN = 0;

    const cx0 = Math.floor(w * 0.25);
    const cx1 = Math.floor(w * 0.75);
    const cy0 = Math.floor(h * 0.35);
    const cy1 = Math.floor(h * 0.9);

    for (let py = 0; py < h; py++) {
      for (let px = 0; px < w; px++) {
        const p = py * w + px;
        const i = p * 4;
        const r = data[i], g = data[i + 1], b = data[i + 2];
        const y = Y[p];
        const mx = Math.max(r, g, b);
        const mn = Math.min(r, g, b);
        const sat = (mx - mn) / (mx + 1e-3);
        const upper = py < h * 0.35;
        const mid = py >= h * 0.2 && py < h * 0.85;
        const lower = py >= h * 0.5;
        const center = px >= cx0 && px < cx1 && py >= cy0 && py < cy1;

        if (y < 70) dark++;
        if (y > 200) bright++;
        if (r > 145 && g < 115 && b < 115) redish++;
        if (g > r + 22 && g > b + 12) greenish++;

        // Asphalt: dull gray mid-dark (not white car, not deep hole only)
        if (sat < 0.1 && y >= 45 && y <= 145) asphalt++;

        // Pothole darkness: center/lower darker patches
        if (lower && y < 68 && sat < 0.14) hole++;
        if (center) {
          centerN++;
          if (y < 75) centerDark++;
        }

        // Vehicle paint (chromatic). Gray asphalt must NOT count.
        if (mid && sat > 0.22 && y > 40 && y < 220 && !(g > r + 18 && g > b + 10)) paint++;

        // White/silver cars: bright panels only (y>150), mid frame
        if (mid && sat < 0.11 && y > 150 && y < 235) whiteCar++;
        // Black cars: very dark panels, mid frame, not lower road holes alone
        if (mid && !lower && sat < 0.1 && y < 40) blackCar++;

        // Litter: saturated scraps + pale crumbs outside bright car-panel zone
        if (sat > 0.25 && y > 60 && y < 230 && !(g > r + 25 && g > b + 15)) colorful++;
        if (y > 170 && sat < 0.13 && !(mid && y > 150)) trashPale++;
        if ((y > 155 && sat > 0.18) || (lower && y > 175 && sat < 0.12)) clutter++;

        // Sign-like: bright upper content
        if (upper && y > 160) upperBright++;
        // Wall/vandalism-ish: mid tones with edges later
        if (!lower && sat < 0.15 && y > 80 && y < 180) wallish++;

        if (px < w - 1 && Math.abs(y - Y[p + 1]) > 26) edge++;
        if (py < h - 1 && Math.abs(y - Y[p + w]) > 26) edge++;
      }
    }

    const f = {
      darkFrac: dark / n,
      brightFrac: bright / n,
      edgeFrac: edge / (n * 2),
      redFrac: redish / n,
      greenFrac: greenish / n,
      asphaltFrac: asphalt / n,
      holeFrac: hole / n,
      centerDarkFrac: centerN ? centerDark / centerN : 0,
      paintFrac: paint / n,
      whiteCarFrac: whiteCar / n,
      blackCarFrac: blackCar / n,
      colorfulFrac: colorful / n,
      trashPaleFrac: trashPale / n,
      clutterFrac: clutter / n,
      upperBrightFrac: upperBright / n,
      wallFrac: wallish / n,
    };

    // Independent class scores (0..1), deliberately separated
    const illegal_parking = clamp01(
      f.paintFrac * 3.2 +
        f.whiteCarFrac * 2.6 +
        f.blackCarFrac * 2.0 +
        f.redFrac * 1.0 -
        f.asphaltFrac * 1.2 -
        f.holeFrac * 1.5 -
        f.centerDarkFrac * 0.8
    );

    const pothole = clamp01(
      f.holeFrac * 4.0 +
        f.centerDarkFrac * 2.2 +
        f.asphaltFrac * 0.9 +
        f.edgeFrac * 0.6 -
        f.paintFrac * 2.5 -
        f.whiteCarFrac * 2.5 -
        f.colorfulFrac * 1.2
    );

    const damaged_road = clamp01(
      f.asphaltFrac * 1.8 +
        f.edgeFrac * 1.6 +
        f.darkFrac * 0.4 -
        f.holeFrac * 0.8 - // hole prefers pothole
        f.paintFrac * 2.0 -
        f.whiteCarFrac * 2.0 -
        f.colorfulFrac * 1.0
    );

    const littering_garbage = clamp01(
      f.colorfulFrac * 2.4 +
        f.trashPaleFrac * 2.0 +
        f.clutterFrac * 1.1 +
        f.brightFrac * 0.35 -
        f.paintFrac * 2.2 -
        f.whiteCarFrac * 2.4 -
        f.asphaltFrac * 0.9 -
        f.holeFrac * 1.0
    );

    const broken_road_sign = clamp01(
      f.upperBrightFrac * 2.8 +
        f.edgeFrac * 1.0 +
        f.brightFrac * 0.5 -
        f.asphaltFrac * 1.0 -
        f.holeFrac * 1.0 -
        f.whiteCarFrac * 1.0
    );

    const vandalism = clamp01(
      f.wallFrac * 1.2 +
        f.edgeFrac * 0.9 +
        f.colorfulFrac * 0.6 -
        f.asphaltFrac * 1.2 -
        f.holeFrac * 1.0 -
        f.whiteCarFrac * 1.2
    );

    const mixed_issues = clamp01(
      (pothole + damaged_road + littering_garbage + illegal_parking) * 0.18
    );

    const classScores = {
      illegal_parking,
      pothole,
      damaged_road,
      littering_garbage,
      broken_road_sign,
      vandalism,
      mixed_issues,
    };

    // Winner with safety gates
    let ranked = Object.entries(classScores).sort((a, b) => b[1] - a[1]);
    let slug = ranked[0][0];

    const roadLike = f.asphaltFrac >= 0.22 || f.edgeFrac >= 0.1 || f.centerDarkFrac >= 0.2;
    const carLike = illegal_parking >= 0.34 && (f.paintFrac >= 0.04 || f.whiteCarFrac >= 0.06 || f.blackCarFrac >= 0.04);

    if (roadLike && !carLike) {
      // Force road family
      if (pothole >= damaged_road && (f.holeFrac >= 0.03 || f.centerDarkFrac >= 0.18)) slug = "pothole";
      else if (damaged_road >= 0.2) slug = "damaged_road";
      else if (pothole >= 0.2) slug = "pothole";
    } else if (carLike) {
      slug = "illegal_parking";
    } else if (littering_garbage >= 0.32 && littering_garbage > illegal_parking + 0.05) {
      slug = "littering_garbage";
    }

    // Final hard vetoes
    if (slug === "illegal_parking" && roadLike && illegal_parking < Math.max(pothole, damaged_road) + 0.08) {
      slug = pothole >= damaged_road ? "pothole" : "damaged_road";
    }
    if (slug === "littering_garbage" && carLike) slug = "illegal_parking";
    if (slug === "pothole" && carLike && pothole < illegal_parking) slug = "illegal_parking";

    const area = clamp(
      0.08,
      0.92,
      slug === "illegal_parking"
        ? (f.paintFrac + f.whiteCarFrac + f.blackCarFrac) * 1.8 + 0.12
        : slug === "littering_garbage"
          ? f.clutterFrac * 1.4 + f.brightFrac * 0.7
          : f.darkFrac * 1.35 + f.edgeFrac * 0.9 + f.centerDarkFrac * 0.5
    );
    const obstruction = clamp(
      0.05,
      0.95,
      slug === "illegal_parking"
        ? (f.paintFrac + f.whiteCarFrac) * 1.3
        : f.centerDarkFrac * 0.9 + (hole / Math.max(1, n * 0.2)) * 0.8
    );
    const depth = clamp(
      0.05,
      0.8,
      slug === "pothole" ? 0.25 + f.centerDarkFrac * 0.4 : slug === "illegal_parking" ? 0.08 : 0.12 + f.edgeFrac * 0.3
    );

    const features = {
      ...f,
      classScores,
      carScore: illegal_parking,
      litterScore: littering_garbage,
      roadScore: Math.max(damaged_road, pothole * 0.8),
      holeScore: pothole,
      vehicleFrac: f.paintFrac + f.whiteCarFrac,
    };

    const scores = scoreAllClasses(area, obstruction, depth, features);
    // Prefer dedicated class score winner
    scores[slug] += 0.35;
    ranked = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    // Keep dedicated winner unless ranking strongly disagrees
    if (ranked[0][0] !== slug && ranked[0][1] > (scores[slug] || 0) + 0.45) {
      slug = ranked[0][0];
    }

    const geo = scoreClass(slug, area, obstruction, depth);
    const conf = conformalFromScores(scores, slug);
    const quality = qualityFromImageData(data, w, h);
    const maskHint =
      slug === "illegal_parking"
        ? "vehicle"
        : slug === "littering_garbage"
          ? "litter"
          : slug === "pothole" || slug === "damaged_road"
            ? "lower"
            : "mixed";

    return {
      class_slug: slug,
      ...geo,
      class_scores: classScores,
      ranking_scores: scores,
      prediction_set: conf.prediction_set,
      conformal_review: conf.human_review_rule || classScores[slug] < 0.35,
      car_score: +illegal_parking.toFixed(3),
      litter_score: +littering_garbage.toFixed(3),
      road_score: +damaged_road.toFixed(3),
      hole_score: +pothole.toFixed(3),
      sign_score: +broken_road_sign.toFixed(3),
      vandalism_score: +vandalism.toFixed(3),
      mixed_score: +mixed_issues.toFixed(3),
      ...quality,
      seg_overlay: buildSegOverlay(imgEl, maskHint),
      research_note: "",
    };
  }

  function grabFrame() {
    const video = $("liveVideo");
    const freeze = $("freezeFrame");
    const canvas = $("snapCanvas");
    if (video.srcObject && video.videoWidth) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext("2d").drawImage(video, 0, 0);
      return canvas.toDataURL("image/jpeg", 0.86);
    }
    if (!freeze.hidden && freeze.src) return freeze.src;
    return null;
  }

  async function runDetect() {
    if (state.scanning) return;
    const photo = grabFrame();
    if (!photo) {
      toast("Open the camera or choose a photo first");
      return;
    }
    state.scanning = true;
    state.photo = photo;
    state.detection = null;
    const glass = $("glassCard");
    if (glass) glass.hidden = true;
    $("detectStatus").textContent = "Submitting report…";
    const freeze = $("freezeFrame");
    freeze.src = photo;
    freeze.hidden = false;
    stopCameraPreview();
    try {
      await sendJob();
    } finally {
      state.scanning = false;
      $("scanLine").hidden = true;
    }
  }

  function showGlass(result, photo) {
    $("detectFallback").hidden = true;
    $("glassCard").hidden = false;
    $("shutterWrap").hidden = true;
    $("detectStage").classList.add("has-result", "locked");
    const thumb = $("glassThumb");
    thumb.replaceChildren();
    const img = document.createElement("img");
    img.src = result.seg_overlay || photo;
    img.alt = pretty(result.class_slug);
    thumb.append(img);
    $("glassTitle").textContent = pretty(result.class_slug);
    $("glassDesc").textContent = "Change the class if this looks wrong.";
    const urg = $("glassUrgency");
    urg.className = `pill u${result.urgency}`;
    urg.textContent = `${result.urgency} ${LEVEL[result.urgency]}`;
    const q = $("glassQuality");
    if (q) {
      if (result.quality_ok) {
        q.textContent = `Quality OK · ${Number(result.quality_score || 0).toFixed(2)}`;
      } else {
        q.textContent =
          `Quality flag · ${(result.quality_issues || []).slice(0, 2).join(", ") || "check image"}`;
      }
      if (result.car_score != null) {
        q.textContent += ` · top scores road ${result.road_score} · sign ${result.sign_score} · car ${result.car_score}`;
      }
    }
    const c = $("glassConformal");
    if (c) {
      const set = (result.prediction_set || [result.class_slug]).map(pretty).join(" · ");
      c.textContent = `Prediction set: ${set}` + (result.conformal_review ? " · review" : "");
    }
    $("glassTip").textContent = TIPS[result.class_slug] || "Send to the repair queue.";
    $("glassCard").scrollTop = 0;
  }

  function refreshGlassFromSelect() {
    if (!state.detection || !state.photo) return;
    const slug = $("classSelect").value;
    const geo = scoreClass(
      slug,
      state.detection.area,
      state.detection.obstruction,
      state.detection.depth
    );
    const prev = state.detection;
    const scores = prev.class_scores || scoreAllClasses(geo.area, geo.obstruction, geo.depth, {
      darkFrac: geo.area * 0.4, brightFrac: 0.2, edgeFrac: geo.area * 0.3, redFrac: slug === "illegal_parking" ? 0.05 : 0.01, greenFrac: 0.1, lowerDarkFrac: geo.obstruction * 0.5
    });
    scores[slug] = (scores[slug] || 0) + 0.35;
    const conf = conformalFromScores(scores, slug);
    state.detection = {
      ...prev,
      class_slug: slug,
      ...geo,
      class_scores: scores,
      prediction_set: conf.prediction_set,
      conformal_review: conf.human_review_rule,
    };
    $("glassTitle").textContent = pretty(slug);
    const c = $("glassConformal");
    if (c) c.textContent = `Prediction set: ${conf.prediction_set.map(pretty).join(" · ")}` + (conf.human_review_rule ? " · review" : "");
    const urg = $("glassUrgency");
    urg.className = `pill u${geo.urgency}`;
    urg.textContent = `${geo.urgency} ${LEVEL[geo.urgency]}`;
    $("glassTip").textContent = TIPS[slug];
    checkDuplicates();
  }

  function retake() {
    state.photo = null;
    state.detection = null;
    const glass = $("glassCard");
    if (glass) glass.hidden = true;
    $("freezeFrame").hidden = true;
    $("freezeFrame").removeAttribute("src");
    $("shutterWrap").hidden = false;
    $("detectStage").classList.remove("locked", "has-result");
    const dup = $("dupBanner");
    if (dup) dup.hidden = true;
    $("scanLine").hidden = true;
    $("detectStatus").textContent = "Frame the issue, then submit the report.";
    startCamera();
  }

  async function sendJob() {
    if (!state.photo) {
      toast("Capture a photo first");
      return;
    }
    const sendBtn = $("sendBtn");
    if (sendBtn) sendBtn.disabled = true;
    toast("Submitting report…");
    let photo = state.photo;
    try {
      photo = await compressPhoto(photo);
    } catch (err) {}
    const job = {
      id: `m${Date.now().toString(36)}`,
      split: "mobile",
      class_slug: "",
      urgency: null,
      impact: null,
      area: null,
      obstruction: null,
      depth: null,
      hazard: null,
      human_review: false,
      status: "running",
      stage: "Queued",
      lat: state.lat,
      lon: state.lon,
      place: "",
      source: "local",
      note: "Report received. Assessment in progress.",
      photo,
      seg_overlay: null,
      after_photo: null,
      prediction_set: [],
      quality_ok: true,
      quality_score: null,
      quality_issues: [],
      redacted: false,
      repair_verified: null,
      audit: [],
      created_at: new Date().toISOString(),
    };
    job.audit.push({ at: job.created_at, action: "created", by: state.role });
    state.jobs.unshift(job);
    saveLocal();
    try {
      await pushCloudInbox(job);
    } catch (err) {
      state.jobs = state.jobs.filter((item) => item.id !== job.id);
      saveLocal();
      toast(err.message || "The report could not be submitted");
      if (sendBtn) sendBtn.disabled = false;
      return;
    }
    if (sendBtn) sendBtn.disabled = false;
    retake();
    showTab("queue");
    openSheet(job.id);
    watchChain(job.id);
  }

  async function watchChain(id) {
    for (;;) {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      let data;
      try {
        const res = await fetch("/api/jobs", { cache: "no-store" });
        if (!res.ok) continue;
        data = await res.json();
      } catch (err) {
        continue;
      }
      const remote = (data.jobs || []).find((item) => (item.group_id || item.id) === id);
      if (!remote) continue;
      const local = state.jobs.find((item) => item.id === id);
      if (!local) return;
      if (remote.status === "error") {
        local.status = "queued";
        local.stage = "Stopped";
        local.note = remote.error || "The report could not be assessed";
        saveLocal();
        drawQueue();
        toast(local.note);
        return;
      }
      local.stage = remote.stage || local.stage;
      local.note = remote.stage && remote.stage !== "Done"
        ? "Assessment in progress · " + stageLabel(remote.stage)
        : (remote.note || local.note);
      saveLocal();
      drawQueue();
      if (state.selected === id) openSheet(id);
      if (remote.stage !== "Done") continue;
      local.class_slug = remote.class_slug;
      local.urgency = remote.urgency;
      local.impact = remote.impact;
      local.area = remote.area;
      local.obstruction = remote.obstruction;
      local.depth = remote.depth;
      local.hazard = remote.hazard;
      local.class_confidence = remote.class_confidence;
      local.fee = remote.fee;
      local.note = remote.note;
      local.status = remote.status;
      local.human_review = false;
      local.photo = remote.photo || local.photo;
      local.seg_overlay = remote.seg_overlay;
      saveLocal();
      drawQueue();
      if (state.selected === id) openSheet(id);
      toast("Report filed · " + pretty(local.class_slug));
      return;
    }
  }

  function filteredJobs() {
    const q = state.query.trim().toLowerCase();
    return state.jobs
      .filter((j) => {
        if (state.filter === "needs_person") {
          if (!(j.human_review || j.status === "needs_person")) return false;
        } else if (state.filter !== "all" && j.status !== state.filter) {
          return false;
        }
        if (state.classSlug !== "all" && j.class_slug && j.class_slug !== state.classSlug) return false;
        if (!q) return true;
        return (
          (j.id + " " + pretty(j.class_slug) + " " + j.class_slug)
            .toLowerCase()
            .indexOf(q) >= 0
        );
      })
      .sort(
        (a, b) =>
          Number(a.source !== "local") - Number(b.source !== "local") ||
          Number(b.urgency) - Number(a.urgency) ||
          Number(a.status === "done") - Number(b.status === "done") ||
          Number(b.impact) - Number(a.impact)
      );
  }

  function drawQueue() {
    const view = filteredJobs();
    const urgent = view.filter((j) => j.urgency === 4).length;
    const processing = view.filter((j) => j.status === "running" || (j.stage && j.stage !== "Done")).length;
    const stats = $("queueStats");
    stats.replaceChildren();
    [
      [view.length, "Reports", "stat-view"],
      [urgent, "Urgency 4", "stat-urgent"],
      [processing, "In progress", "stat-review"],
    ].forEach(([value, label, cls]) => {
      const node = document.createElement("div");
      node.className = `stat ${cls}`;
      node.innerHTML = `<span>${label}</span><b>${value}</b>`;
      stats.append(node);
    });

    const list = $("jobList");
    list.replaceChildren();
    if (!view.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "No reports match this filter.";
      list.append(empty);
      return;
    }
    view.slice(0, 120).forEach((j) => {
      const row = document.createElement("button");
      row.type = "button";
      row.className = "job";
      const text = document.createElement("div");
      const processing = j.status === "running" || (j.stage && j.stage !== "Done");
      const h = document.createElement("h3");
      h.textContent = processing ? "In progress" : pretty(j.class_slug);
      const meta = document.createElement("p");
      meta.className = "meta";
      const gps = j.lat == null ? "No location" : (j.place || `${Number(j.lat).toFixed(3)}, ${Number(j.lon).toFixed(3)}`);
      meta.textContent = processing
        ? `${j.id} · submitted · ${stageLabel(j.stage)}`
        : `${j.id} · ${String(j.status || "queued").replace("_", " ")} · impact ${Number(j.impact).toFixed(2)} · ${gps}`;
      const tags = document.createElement("div");
      tags.className = "tags";
      const pill = document.createElement("span");
      pill.className = `pill u${processing ? 2 : j.urgency}`;
      pill.textContent = processing ? stageLabel(j.stage) : `${j.urgency} ${LEVEL[j.urgency]}`;
      tags.append(pill);
      text.append(h, meta, tags);
      row.append(classThumb(j.class_slug, j.photo), text);
      row.onclick = () => openSheet(j.id);
      list.append(row);
    });
  }

  function ensureMap() {
    if (state.map) {
      state.map.invalidateSize();
      return;
    }
    state.map = L.map("map", { scrollWheelZoom: true });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap",
    }).addTo(state.map);
    state.pins = L.layerGroup().addTo(state.map);
  }

  function drawMap() {
    ensureMap();
    state.pins.clearLayers();
    const pins = filteredJobs().filter((j) => j.lat != null && j.lon != null);
    if (!pins.length) {
      state.map.setView([6.93, 79.86], 12);
      $("mapNote").textContent = "No locations in this view.";
      return;
    }
    pins.forEach((j) => {
      const marker = L.circleMarker([j.lat, j.lon], {
        radius: 8,
        color: "#fff",
        weight: 2,
        fillColor: PIN[j.urgency] || "#0f5f5a",
        fillOpacity: 0.95,
      });
      marker.on("click", () => openSheet(j.id));
      marker.addTo(state.pins);
    });
    state.map.fitBounds(
      pins.map((j) => [j.lat, j.lon]),
      { padding: [28, 28] }
    );
    $("mapNote").textContent = `${pins.length} locations. Select a pin to open the report.`;
  }

  function openSheet(id) {
    const job = state.jobs.find((j) => j.id === id);
    if (!job) return;
    state.selected = id;
    $("sheet").hidden = false;
    const photo = $("sheetPhoto");
    photo.replaceChildren(classThumb(job.class_slug, job.photo || job.after_photo));
    photo.onclick = () => {
      if (job.photo || job.after_photo) openLightbox(job);
    };
    $("sheetTitle").textContent = processingJob(job) ? "In progress" : pretty(job.class_slug);
    const urg = $("sheetUrgency");
    urg.className = `pill u${processingJob(job) ? 2 : job.urgency}`;
    urg.textContent = processingJob(job) ? stageLabel(job.stage) : `${job.urgency} ${LEVEL[job.urgency]}`;
    const gps = job.lat == null ? "No location" : (job.place || `${job.lat}, ${job.lon}`);
    $("sheetMeta").textContent = processingJob(job)
      ? `${job.id} · report received · ${job.note || "Assessment in progress"} · ${gps}`
      : `${job.id} · ${String(job.status || "queued").replace("_", " ")} · impact ${Number(job.impact).toFixed(2)} · area ${job.area} · ${gps}${job.note ? " · " + job.note : ""}`;
    const flag = $("sheetFlag");
    flag.className = "sheet-flag";
    flag.textContent = processingJob(job) ? "Assessment in progress." : (job.note || "");
    const extra = [];
    if (job.prediction_set && job.prediction_set.length) {
      extra.push("Set: " + job.prediction_set.map(pretty).join(", "));
    }
    if (job.quality_ok === false) extra.push("Quality flagged");
    if (job.redacted) extra.push("Redacted");
    if (job.repair_verified === true) extra.push("Repair verified");
    if (job.repair_verified === false) extra.push("Repair not verified");
    if (extra.length) flag.textContent += " · " + extra.join(" · ");
    renderActions(job);
  }

  function renderActions(job) {
    const box = $("sheetActions");
    box.replaceChildren();
    if (state.role !== "officer") {
      const note = document.createElement("p");
      note.className = "fineprint";
      note.textContent =
        "Switch to Officer to update this report.";
      box.append(note);
      return;
    }
    const row1 = document.createElement("div");
    row1.className = "row";
    const confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "btn primary";
    confirm.textContent = "Confirm classification";
    confirm.onclick = () =>
      updateJob(job.id, { status: "queued", human_review: false, prediction_set: [job.class_slug] }, "confirm_class");
    row1.append(confirm);
    const repair = document.createElement("button");
    repair.type = "button";
    repair.className = "btn ghost";
    repair.textContent = "Mark as repairing";
    repair.onclick = () => updateJob(job.id, { status: "repairing" }, "mark_repairing");
    const after = document.createElement("button");
    after.type = "button";
    after.className = "btn ghost";
    after.textContent = "Add follow-up photo";
    after.onclick = () => addAfterPhoto(job.id);
    const done = document.createElement("button");
    done.type = "button";
    done.className = "btn primary";
    done.textContent = "Mark as complete";
    done.onclick = () => updateJob(job.id, { status: "done", human_review: false }, "mark_done");
    const auditBtn = document.createElement("button");
    auditBtn.type = "button";
    auditBtn.className = "btn ghost";
    auditBtn.textContent = "View history";
    auditBtn.onclick = () => {
      const rows = (job.audit || []).slice(0, 8).map((a) => `${a.at} · ${a.action} · ${a.by || ""}`).join("\n");
      alert(rows || "No audit rows yet.");
    };
    box.append(row1, repair, after, done, auditBtn);
  }

  function updateJob(id, patch, auditAction) {
    const job = state.jobs.find((j) => j.id === id);
    if (!job) return;
    Object.assign(job, patch);
    if (job.source !== "local") job.source = "local";
    if (!Array.isArray(job.audit)) job.audit = [];
    job.audit.unshift({
      at: new Date().toISOString(),
      action: auditAction || Object.keys(patch).join(","),
      by: state.role,
      patch,
    });
    saveLocal();
    pushAudit({ action: auditAction || "update_job", job_id: id, patch });
    pushCloudInbox(job).catch(() => {});
    drawQueue();
    if ($("screen-map").classList.contains("active")) drawMap();
    openSheet(id);
    toast("Report updated");
  }

  function addAfterPhoto(id) {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.capture = "environment";
    input.onchange = () => {
      const file = input.files && input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = async () => {
        const job = state.jobs.find((j) => j.id === id);
        const after = reader.result;
        let repair = { repair_verified: null, repair_change: null, repair_note: "" };
        if (job && job.photo) {
          try { repair = await compareRepair(job.photo, after); } catch (err) {}
        }
        updateJob(
          id,
          {
            after_photo: after,
            status: repair.repair_verified ? "done" : "repairing",
            repair_verified: repair.repair_verified,
            repair_change: repair.repair_change,
            note: (job.note || "") + (repair.repair_note ? " · " + repair.repair_note : ""),
            human_review: repair.repair_verified ? false : true,
          },
          "after_photo_verify"
        );
        toast(repair.repair_verified ? "Follow-up photo recorded. The repair appears complete." : "Follow-up photo recorded. The repair is not confirmed.");
      };
      reader.readAsDataURL(file);
    };
    input.click();
  }

  function openLightbox(job) {
    const src = job.photo || job.after_photo;
    if (!src) return;
    $("lightboxImg").src = src;
    $("lightboxCap").textContent = `${pretty(job.class_slug)} · ${job.id} · urgency ${
      job.urgency
    } ${LEVEL[job.urgency]}`;
    $("lightbox").hidden = false;
  }

  function closeLightbox() {
    $("lightbox").hidden = true;
  }

  function closeSheet() {
    $("sheet").hidden = true;
    state.selected = null;
  }

  function usePickedVideo(file) {
    const url = URL.createObjectURL(file);
    const video = document.createElement("video");
    video.preload = "metadata";
    video.muted = true;
    video.playsInline = true;
    video.src = url;
    video.onloadeddata = () => {
      const t = Math.min(1, (video.duration || 1) * 0.35);
      video.currentTime = t;
    };
    video.onseeked = () => {
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth || 1280;
      canvas.height = video.videoHeight || 720;
      canvas.getContext("2d").drawImage(video, 0, 0);
      const frame = canvas.toDataURL("image/jpeg", 0.9);
      URL.revokeObjectURL(url);
      const freeze = $("freezeFrame");
      freeze.src = frame;
      freeze.hidden = false;
      $("detectFallback").hidden = true;
      $("focusFrame").hidden = false;
      stopCameraPreview();
      state.photo = frame;
      toast("Frame captured. Submitting…");
      sendJob();
    };
    video.onerror = () => {
      URL.revokeObjectURL(url);
      toast("That video could not be read");
    };
  }

  function usePickedFile(file) {
    const reader = new FileReader();
    reader.onload = () => {
      const freeze = $("freezeFrame");
      freeze.src = reader.result;
      freeze.hidden = false;
      $("detectFallback").hidden = true;
      $("focusFrame").hidden = false;
      stopCameraPreview();
      state.photo = reader.result;
      sendJob();
    };
    reader.readAsDataURL(file);
  }

  async function runDetectFromStill() {
    if (!state.photo) return;
    await sendJob();
  }

  function bind() {
    document.querySelectorAll(".tab").forEach((tab) => {
      tab.onclick = () => showTab(tab.dataset.tab);
    });
    $("roleChip").onclick = () =>
      setRole(state.role === "officer" ? "citizen" : "officer");
    $("startCamBtn").onclick = () => startCamera();
    const openGallery = () => $("photoInput").click();
    const openVideo = () => $("videoInput").click();
    $("fileCamBtn").onclick = openGallery;
    if ($("fileVidBtn")) $("fileVidBtn").onclick = openVideo;
    if ($("liveGalleryBtn")) $("liveGalleryBtn").onclick = openGallery;
    if ($("liveVideoBtn")) $("liveVideoBtn").onclick = openVideo;
    $("photoInput").onchange = () => {
      const file = $("photoInput").files && $("photoInput").files[0];
      if (file) usePickedFile(file);
      $("photoInput").value = "";
    };
    if ($("videoInput")) {
      $("videoInput").onchange = () => {
        const file = $("videoInput").files && $("videoInput").files[0];
        if (file) {
          if (file.type.startsWith("image/")) usePickedFile(file);
          else usePickedVideo(file);
        }
        $("videoInput").value = "";
      };
    }
    if ($("exportBtn")) $("exportBtn").onclick = () => exportSummary();
    if ($("mergeDupBtn")) {
      $("mergeDupBtn").onclick = () => {
        if (!pendingDuplicateId || !state.detection) {
          toast("No duplicate selected");
          return;
        }
        const existing = state.jobs.find((j) => j.id === pendingDuplicateId);
        if (!existing) return;
        updateJob(
          existing.id,
          {
            note: (existing.note || "") + " · merged mobile capture",
            human_review: true,
            status: "needs_person",
            duplicate_merged: true,
          },
          "merge_duplicate"
        );
        pushAudit({ action: "merge_duplicate", into: existing.id });
        toast("Merged into " + existing.id);
        retake();
        showTab("queue");
        openSheet(existing.id);
      };
    }
    $("shutterBtn").onclick = () => runDetect();
    if ($("retakeBtn")) $("retakeBtn").onclick = () => retake();
    if ($("sendBtn")) $("sendBtn").onclick = () => sendJob();
    if ($("classSelect")) $("classSelect").onchange = () => refreshGlassFromSelect();

    $("statusFilters").onclick = (event) => {
      const button = event.target.closest("button");
      if (!button) return;
      state.filter = button.dataset.filter;
      document
        .querySelectorAll("#statusFilters .chip")
        .forEach((x) => x.classList.toggle("on", x === button));
      drawQueue();
      if ($("screen-map").classList.contains("active")) drawMap();
    };
    $("queueClass").onchange = (event) => {
      state.classSlug = event.target.value;
      drawQueue();
      if ($("screen-map").classList.contains("active")) drawMap();
    };
    let timer = 0;
    $("queueSearch").oninput = (event) => {
      state.query = event.target.value;
      clearTimeout(timer);
      timer = setTimeout(() => {
        drawQueue();
        if ($("screen-map").classList.contains("active")) drawMap();
      }, 120);
    };

    $("sheetScrim").onclick = closeSheet;
    $("lightboxClose").onclick = closeLightbox;
    $("lightbox").onclick = (event) => {
      if (event.target.id === "lightbox") closeLightbox();
    };
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeLightbox();
        closeSheet();
      }
    });

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("sw.js").catch(() => {});
    }
  }

  boot().catch((err) => {
    console.error(err);
    toast("The field app could not start");
  });
})();
