"""Patch Cloudflare mobile + dashboard with research-level workflow options (21-30)."""
from __future__ import annotations

from pathlib import Path

MOBILE_HTML = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\mobile\index.html")
MOBILE_JS = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\mobile\js\app.js")
MOBILE_CSS = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\mobile\css\app.css")
DASH_HTML = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\dashboard\index.html")
DASH_JS = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\dashboard\dashboard.js")


def patch_mobile_html(text: str) -> str:
    old_fb = """            <button type="button" class="btn ghost" id="fileCamBtn">Pick a photo</button>
            <input id="photoInput" type="file" accept="image/*" capture="environment" hidden/>
          </div>"""
    new_fb = """            <button type="button" class="btn ghost" id="fileCamBtn">Pick a photo</button>
            <button type="button" class="btn ghost" id="fileVidBtn">Pick a short video</button>
            <input id="photoInput" type="file" accept="image/*" capture="environment" hidden/>
            <input id="videoInput" type="file" accept="video/*" hidden/>
          </div>"""
    if old_fb not in text:
        raise SystemExit("mobile fallback block missing")
    text = text.replace(old_fb, new_fb)

    old_glass = """              <p id="glassDesc">Change the class if this looks wrong.</p>
              <div class="glass-level">
                <span>Urgency</span>
                <strong class="pill" id="glassUrgency">2 Queue</strong>
              </div>
              <p class="glass-tip" id="glassTip">Send to the repair queue.</p>
              <div class="dup-banner glass-dup" id="dupBanner" hidden>
                <strong>Possible duplicate</strong>
                <p id="dupText"></p>
              </div>
              <div class="glass-actions">
                <button type="button" class="btn ghost" id="retakeBtn">Retake</button>
                <button type="button" class="btn primary" id="sendBtn">Send to dashboard</button>
              </div>"""
    new_glass = """              <p id="glassDesc">Change the class if this looks wrong.</p>
              <div class="glass-level">
                <span>Urgency</span>
                <strong class="pill" id="glassUrgency">2 Queue</strong>
              </div>
              <p class="glass-meta" id="glassQuality">Quality check…</p>
              <p class="glass-meta" id="glassConformal">Prediction set…</p>
              <p class="glass-tip" id="glassTip">Send to the repair queue.</p>
              <label class="redact-row"><input type="checkbox" id="redactToggle"/> Redact personal identifiers (research blur)</label>
              <div class="dup-banner glass-dup" id="dupBanner" hidden>
                <strong>Possible duplicate</strong>
                <p id="dupText"></p>
                <button type="button" class="btn ghost" id="mergeDupBtn">Merge into existing</button>
              </div>
              <div class="glass-actions">
                <button type="button" class="btn ghost" id="retakeBtn">Retake</button>
                <button type="button" class="btn primary" id="sendBtn">Send to dashboard</button>
              </div>"""
    if old_glass not in text:
        raise SystemExit("mobile glass block missing")
    text = text.replace(old_glass, new_glass)

    old_tools = """          <div class="queue-link-row">
            <a class="dash-link" href="/dashboard/" target="_blank" rel="noopener">Open officer dashboard</a>
          </div>"""
    new_tools = """          <div class="queue-link-row">
            <a class="dash-link" href="/dashboard/" target="_blank" rel="noopener">Open officer dashboard</a>
            <button type="button" class="dash-link export-btn" id="exportBtn">Export summary</button>
          </div>"""
    if old_tools not in text:
        raise SystemExit("queue link row missing")
    text = text.replace(old_tools, new_tools)
    return text


MOBILE_HELPERS = r'''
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
    const scores = {};
    Object.keys(HAZARD).forEach((slug) => {
      const geo = scoreClass(slug, area, obstruction, depth);
      let bonus = 0;
      if (slug === "illegal_parking") bonus += features.redFrac * 4;
      if (slug === "pothole") bonus += features.darkFrac * 1.4 + features.lowerDarkFrac;
      if (slug === "broken_road_sign") bonus += features.edgeFrac * 1.2 + features.brightFrac;
      if (slug === "littering_garbage") bonus += features.brightFrac * 0.8 - features.greenFrac;
      if (slug === "vandalism") bonus += features.edgeFrac - features.darkFrac * 0.5;
      if (slug === "mixed_issues") bonus += features.darkFrac * 0.6 + features.edgeFrac * 0.6;
      if (slug === "damaged_road") bonus += 0.15;
      scores[slug] = geo.impact + bonus;
    });
    return scores;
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
      const y = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
      const row = Math.floor(px / w);
      const hit =
        (maskHint === "lower" && row > h * 0.45 && y < 95) ||
        (maskHint !== "lower" && (y < 80 || (data[i] > 140 && data[i + 1] < 110)));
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
        ctx.fillText("REDACTED (research)", 12, 22);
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
            ? "Research check: after photo looks different enough to suggest a repair change."
            : "Research check: after photo still looks similar — needs a person.",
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

'''


def patch_mobile_js(text: str) -> str:
    if "AUDIT_KEY" in text:
        print("mobile js already patched")
        return text

    # inject helpers before saveLocal / after compress helpers
    anchor = "  async function compressPhoto"
    if anchor not in text:
        # helpers may already exist from earlier patch
        anchor = "  function saveLocal()"
        text = text.replace(anchor, MOBILE_HELPERS + "\n  function saveLocal()", 1)
    else:
        text = text.replace(anchor, MOBILE_HELPERS + "\n  async function compressPhoto", 1)

    # replace analyzeFrame
    start = text.find("  function analyzeFrame(imgEl) {")
    end = text.find("  function grabFrame() {")
    if start < 0 or end < 0:
        raise SystemExit("analyzeFrame block missing")
    new_analyze = r'''  function analyzeFrame(imgEl) {
    const canvas = $("snapCanvas");
    const w = 160;
    const h = 120;
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(imgEl, 0, 0, w, h);
    const data = ctx.getImageData(0, 0, w, h).data;

    let dark = 0;
    let bright = 0;
    let redish = 0;
    let greenish = 0;
    let edge = 0;
    let lowerDark = 0;
    const lowerStart = Math.floor(h * 0.55) * w;
    for (let i = 0, px = 0; i < data.length; i += 4, px++) {
      const r = data[i];
      const g = data[i + 1];
      const b = data[i + 2];
      const y = 0.299 * r + 0.587 * g + 0.114 * b;
      if (y < 70) dark++;
      if (y > 200) bright++;
      if (r > 140 && g < 110 && b < 110) redish++;
      if (g > r + 20 && g > b + 10) greenish++;
      if (px >= lowerStart && y < 80) lowerDark++;
      if (px % w < w - 1) {
        const nr = data[i + 4];
        const ng = data[i + 5];
        const nb = data[i + 6];
        const ny = 0.299 * nr + 0.587 * ng + 0.114 * nb;
        if (Math.abs(y - ny) > 28) edge++;
      }
    }
    const n = w * h;
    const features = {
      darkFrac: dark / n,
      brightFrac: bright / n,
      edgeFrac: edge / n,
      redFrac: redish / n,
      greenFrac: greenish / n,
      lowerDarkFrac: lowerDark / (n * 0.45),
    };

    let slug = "damaged_road";
    if (features.redFrac > 0.04) slug = "illegal_parking";
    else if (features.darkFrac > 0.22 && features.lowerDarkFrac > 0.18 && features.edgeFrac > 0.08) slug = "pothole";
    else if (features.edgeFrac > 0.16 && features.brightFrac > 0.12) slug = "broken_road_sign";
    else if (features.greenFrac < 0.08 && features.brightFrac > 0.25 && features.edgeFrac < 0.1) slug = "littering_garbage";
    else if (features.edgeFrac > 0.12 && features.darkFrac < 0.15) slug = "vandalism";
    else if (features.darkFrac > 0.18 && features.edgeFrac > 0.12) slug = "mixed_issues";

    const area = Math.min(0.92, Math.max(0.08, features.darkFrac * 1.6 + features.edgeFrac));
    const obstruction = Math.min(0.95, Math.max(0.05, features.lowerDarkFrac * 1.3));
    const depth = Math.min(0.8, Math.max(0.05, Math.abs(features.darkFrac - features.brightFrac) + features.edgeFrac * 0.5));
    const scores = scoreAllClasses(area, obstruction, depth, features);
    const ranked = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    slug = ranked[0][0];
    const geo = scoreClass(slug, area, obstruction, depth);
    const conf = conformalFromScores(scores, slug);
    const quality = qualityFromImageData(data, w, h);
    const maskHint = slug === "pothole" || slug === "damaged_road" ? "lower" : "mixed";
    const seg_overlay = buildSegOverlay(imgEl, maskHint);
    return {
      class_slug: slug,
      ...geo,
      class_scores: scores,
      prediction_set: conf.prediction_set,
      conformal_review: conf.human_review_rule,
      ...quality,
      seg_overlay,
      research_note: "On-device research demo (not the trained Colab models).",
    };
  }

'''
    text = text[:start] + new_analyze + text[end:]

    # checkDuplicates store pending
    text = text.replace(
        """    banner.hidden = false;
    $("dupText").textContent = `${pretty(hit.class_slug)} · ${hit.id} is within 50 m and still open.`;
  }""",
        """    banner.hidden = false;
    pendingDuplicateId = hit.id;
    $("dupText").textContent = `${pretty(hit.class_slug)} · ${hit.id} is within 50 m and still open.`;
  }""",
    )

    # showGlass update
    old_show = """  function showGlass(result, photo) {
    $("detectFallback").hidden = true;
    $("glassCard").hidden = false;
    $("shutterWrap").hidden = true;
    const thumb = $("glassThumb");
    thumb.replaceChildren();
    const img = document.createElement("img");
    img.src = photo;
    img.alt = pretty(result.class_slug);
    thumb.append(img);
    $("glassTitle").textContent = pretty(result.class_slug);
    $("glassDesc").textContent = "Change the class if this looks wrong.";
    const urg = $("glassUrgency");
    urg.className = `pill u${result.urgency}`;
    urg.textContent = `${result.urgency} ${LEVEL[result.urgency]}`;
    $("glassTip").textContent = TIPS[result.class_slug] || "Send to the repair queue.";
  }"""
    new_show = """  function showGlass(result, photo) {
    $("detectFallback").hidden = true;
    $("glassCard").hidden = false;
    $("shutterWrap").hidden = true;
    const thumb = $("glassThumb");
    thumb.replaceChildren();
    const img = document.createElement("img");
    img.src = result.seg_overlay || photo;
    img.alt = pretty(result.class_slug);
    thumb.append(img);
    $("glassTitle").textContent = pretty(result.class_slug);
    $("glassDesc").textContent = "Research detect + segment overlay. Change the class if wrong.";
    const urg = $("glassUrgency");
    urg.className = `pill u${result.urgency}`;
    urg.textContent = `${result.urgency} ${LEVEL[result.urgency]}`;
    const q = $("glassQuality");
    if (q) {
      q.textContent = result.quality_ok
        ? `Quality OK · score ${result.quality_score.toFixed(2)}`
        : `Quality flag · ${(result.quality_issues || []).join(", ") || "check image"}`;
    }
    const c = $("glassConformal");
    if (c) {
      const set = (result.prediction_set || [result.class_slug]).map(pretty).join(" · ");
      c.textContent = `Prediction set: ${set}` + (result.conformal_review ? " · review" : "");
    }
    $("glassTip").textContent = TIPS[result.class_slug] || "Send to the repair queue.";
  }"""
    if old_show not in text:
        raise SystemExit("showGlass missing")
    text = text.replace(old_show, new_show)

    # refreshGlassFromSelect keep extra fields
    text = text.replace(
        """    state.detection = { class_slug: slug, ...geo };
    $("glassTitle").textContent = pretty(slug);""",
        """    const prev = state.detection;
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
    if (c) c.textContent = `Prediction set: ${conf.prediction_set.map(pretty).join(" · ")}` + (conf.human_review_rule ? " · review" : "");""",
    )

    # sendJob enrich
    old_send_mid = """    const d = state.detection;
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
    }"""
    new_send_mid = """    const d = state.detection;
    if (d.quality_ok === false) {
      const go = confirm("Image quality looks weak (" + (d.quality_issues || []).join(", ") + "). Send anyway?");
      if (!go) return;
    }
    const review =
      d.urgency >= 4 ||
      d.class_slug === "illegal_parking" ||
      !!d.conformal_review ||
      (d.prediction_set || []).length > 1;
    $("sendBtn").disabled = true;
    toast("Preparing research report…");
    let photo = state.photo;
    try {
      if ($("redactToggle") && $("redactToggle").checked) {
        photo = await redactPhoto(photo);
      }
      photo = await compressPhoto(photo);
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
      place: "",
      source: "local",
      note: "From mobile report (research demo)",
      photo,
      seg_overlay: d.seg_overlay || null,
      after_photo: null,
      prediction_set: d.prediction_set || [d.class_slug],
      quality_ok: d.quality_ok !== false,
      quality_score: d.quality_score || null,
      quality_issues: d.quality_issues || [],
      redacted: !!( $("redactToggle") && $("redactToggle").checked ),
      repair_verified: null,
      audit: [],
      created_at: new Date().toISOString(),
    };
    job.audit.push({ at: job.created_at, action: "created", by: state.role });
    state.jobs.unshift(job);
    saveLocal();
    pushAudit({ action: "create_job", job_id: job.id, class_slug: job.class_slug, urgency: job.urgency });
    try {
      await pushCloudInbox(job);
      toast(review ? "Sent to dashboard · needs a person" : "Sent to live dashboard");
    } catch (err) {
      toast("Saved on this phone · open dashboard on same device, or deploy API");
    }"""
    if old_send_mid not in text:
        raise SystemExit("sendJob mid block missing")
    text = text.replace(old_send_mid, new_send_mid)

    # updateJob with audit
    text = text.replace(
        """  function updateJob(id, patch) {
    const job = state.jobs.find((j) => j.id === id);
    if (!job) return;
    Object.assign(job, patch);
    if (job.source !== "local") job.source = "local";
    saveLocal();
    drawQueue();
    if ($("screen-map").classList.contains("active")) drawMap();
    openSheet(id);
    toast("Job updated");
  }""",
        """  function updateJob(id, patch, auditAction) {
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
    toast("Job updated");
  }""",
    )

    # addAfterPhoto with repair verify
    text = text.replace(
        """      reader.onload = () => {
        updateJob(id, { after_photo: reader.result, status: "repairing" });
        toast("After photo saved");
      };""",
        """      reader.onload = async () => {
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
        toast(repair.repair_verified ? "After photo · repair likely" : "After photo · needs a person");
      };""",
    )

    # openSheet richer flag
    text = text.replace(
        """    if (job.human_review || job.status === "needs_person") {
      flag.className = "sheet-flag hot";
      flag.textContent = "Needs a person before any fine or hard action.";
    } else {
      flag.className = "sheet-flag";
      flag.textContent = "Clear for the normal queue.";
    }
    renderActions(job);
  }""",
        """    if (job.human_review || job.status === "needs_person") {
      flag.className = "sheet-flag hot";
      flag.textContent = "Needs a person before any fine or hard action.";
    } else {
      flag.className = "sheet-flag";
      flag.textContent = "Clear for the normal queue.";
    }
    const extra = [];
    if (job.prediction_set && job.prediction_set.length) {
      extra.push("Set: " + job.prediction_set.map(pretty).join(", "));
    }
    if (job.quality_ok === false) extra.push("Quality flagged");
    if (job.redacted) extra.push("Redacted");
    if (job.repair_verified === true) extra.push("Repair verified (research)");
    if (job.repair_verified === false) extra.push("Repair not verified");
    if (extra.length) flag.textContent += " · " + extra.join(" · ");
    renderActions(job);
  }""",
    )

    # officer actions: class correction + merge already via dup
    text = text.replace(
        """    confirm.onclick = () => updateJob(job.id, { status: "queued", human_review: false });""",
        """    confirm.onclick = () =>
      updateJob(job.id, { status: "queued", human_review: false, prediction_set: [job.class_slug] }, "confirm_class");""",
    )
    text = text.replace(
        """    hold.onclick = () =>
      updateJob(job.id, { status: "needs_person", human_review: true });""",
        """    hold.onclick = () =>
      updateJob(job.id, { status: "needs_person", human_review: true }, "keep_for_person");""",
    )
    text = text.replace(
        """    repair.onclick = () => updateJob(job.id, { status: "repairing" });""",
        """    repair.onclick = () => updateJob(job.id, { status: "repairing" }, "mark_repairing");""",
    )
    text = text.replace(
        """    done.onclick = () => updateJob(job.id, { status: "done", human_review: false });
    box.append(row1, repair, after, done);
  }""",
        """    done.onclick = () => updateJob(job.id, { status: "done", human_review: false }, "mark_done");
    const auditBtn = document.createElement("button");
    auditBtn.type = "button";
    auditBtn.className = "btn ghost";
    auditBtn.textContent = "Show audit trail";
    auditBtn.onclick = () => {
      const rows = (job.audit || []).slice(0, 8).map((a) => `${a.at} · ${a.action} · ${a.by || ""}`).join("\\n");
      alert(rows || "No audit rows yet.");
    };
    box.append(row1, repair, after, done, auditBtn);
  }""",
    )

    # bind new controls
    text = text.replace(
        """    $("fileCamBtn").onclick = () => $("photoInput").click();
    $("photoInput").onchange = () => {
      const file = $("photoInput").files && $("photoInput").files[0];
      if (file) usePickedFile(file);
    };""",
        """    $("fileCamBtn").onclick = () => $("photoInput").click();
    if ($("fileVidBtn")) $("fileVidBtn").onclick = () => $("videoInput").click();
    $("photoInput").onchange = () => {
      const file = $("photoInput").files && $("photoInput").files[0];
      if (file) usePickedFile(file);
    };
    if ($("videoInput")) {
      $("videoInput").onchange = () => {
        const file = $("videoInput").files && $("videoInput").files[0];
        if (file) usePickedVideo(file);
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
    }""",
    )

    # add usePickedVideo before usePickedFile
    if "function usePickedVideo" not in text:
        text = text.replace(
            "  function usePickedFile(file) {",
            r'''  function usePickedVideo(file) {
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
      toast("Frame taken from short video");
      runDetectFromStill();
    };
    video.onerror = () => {
      URL.revokeObjectURL(url);
      toast("Could not read that video");
    };
  }

  function usePickedFile(file) {''',
        )

    # enrich pushCloudInbox payload fields already spread via job object - update pushCloudInbox
    text = text.replace(
        """    const payload = {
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
    };""",
        """    const payload = {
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
      place: job.place || "",
      photo: job.photo,
      seg_overlay: job.seg_overlay || null,
      after_photo: job.after_photo || null,
      prediction_set: job.prediction_set || [],
      quality_ok: job.quality_ok,
      quality_score: job.quality_score,
      quality_issues: job.quality_issues || [],
      redacted: !!job.redacted,
      repair_verified: job.repair_verified,
      repair_change: job.repair_change,
      audit: job.audit || [],
      status: job.status,
      created_at: job.created_at,
    };""",
    )
    return text


def patch_mobile_css(text: str) -> str:
    if ".glass-meta" in text:
        return text
    text += """
.glass-meta {
  margin: 4px 0 0;
  color: rgba(246, 241, 232, 0.82);
  font-size: 12px;
  line-height: 1.35;
}
.redact-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin: 8px 0 0;
  color: rgba(246, 241, 232, 0.9);
  font-size: 12px;
  font-weight: 600;
}
.export-btn {
  border: 0;
  cursor: pointer;
  background: transparent;
}
.dup-banner .btn {
  margin-top: 8px;
}
"""
    return text


def patch_dash_html(text: str) -> str:
    if 'id="exportDashBtn"' in text:
        return text
    text = text.replace(
        """  <a href="/mobile/">Open mobile report</a>
  <a href="/">Pack home</a>
</div>""",
        """  <a href="/mobile/">Open mobile report</a>
  <a href="/">Pack home</a>
  <button type="button" id="exportDashBtn" class="pill" style="border:0;cursor:pointer">Export summary CSV</button>
</div>""",
    )
    return text


def patch_dash_js(text: str) -> str:
    if "function exportDashSummary" in text:
        print("dashboard already has export")
    else:
        text = text.replace(
            "function showDetail(j) {",
            r'''function exportDashSummary() {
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

function showDetail(j) {'''
        )

    # expand normalize
    text = text.replace(
        """    photo: usablePhoto(j.photo),
    place: j.place || "",
    status: j.status || "queued",
    created_at: j.created_at || null,
    live: !!live
  };
}""",
        """    photo: usablePhoto(j.photo || j.seg_overlay),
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
    status: j.status || "queued",
    created_at: j.created_at || null,
    live: !!live
  };
}""",
    )

    # richer showDetail - replace the body after finding select a job block ending
    old_detail_tail = """  const copy = document.createElement("div");
  const h = document.createElement("h3");
  h.textContent = j.group_id + " · " + pretty(j.class_slug);
  const p = document.createElement("p");
  const gps = locationLabel(j);
  p.textContent =
    "Urgency " + j.urgency + " " + LEVEL[j.urgency] +
    " · impact " + Number(j.impact_index).toFixed(2) +
    " · area " + j.area + " · " + gps +
    (j.note ? " · " + j.note : "") +
    (j.live ? " · Live mobile report" : "");
  copy.append(h, p);
  box.append(photoNode(j, ""), copy);
  if (j.lat != null && !j.place) {
    resolvePlace(j).then(() => {
      if (selected === j.group_id) showDetail(j);
      const rowMeta = document.querySelector('.job[data-id="' + j.group_id + '"] .meta');
      if (rowMeta) {
        rowMeta.textContent =
          j.group_id + " · " + j.split + " · impact " + Number(j.impact_index).toFixed(2) + " · " + locationLabel(j);
      }
    });
  }
}"""
    new_detail_tail = """  const copy = document.createElement("div");
  const h = document.createElement("h3");
  h.textContent = j.group_id + " · " + pretty(j.class_slug);
  const p = document.createElement("p");
  const gps = locationLabel(j);
  const bits = [
    "Urgency " + j.urgency + " " + LEVEL[j.urgency],
    "impact " + Number(j.impact_index).toFixed(2),
    "area " + j.area,
    gps
  ];
  if (j.prediction_set && j.prediction_set.length) bits.push("set: " + j.prediction_set.map(pretty).join(", "));
  if (j.quality_ok === false) bits.push("quality flagged");
  if (j.redacted) bits.push("redacted");
  if (j.repair_verified === true) bits.push("repair verified");
  if (j.repair_verified === false) bits.push("repair not verified");
  if (j.note) bits.push(j.note);
  if (j.live) bits.push("Live mobile report");
  p.textContent = bits.join(" · ");
  copy.append(h, p);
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
  box.append(photoNode({ photo: j.seg_overlay || j.photo, class_slug: j.class_slug, group_id: j.group_id }, ""), copy);
  if (j.lat != null && !j.place) {
    resolvePlace(j).then(() => {
      if (selected === j.group_id) showDetail(j);
      const rowMeta = document.querySelector('.job[data-id="' + j.group_id + '"] .meta');
      if (rowMeta) {
        rowMeta.textContent =
          j.group_id + " · " + j.split + " · impact " + Number(j.impact_index).toFixed(2) + " · " + locationLabel(j);
      }
    });
  }
}"""
    if old_detail_tail not in text:
        raise SystemExit("dashboard showDetail tail missing")
    text = text.replace(old_detail_tail, new_detail_tail)

    if "exportDashBtn" not in text or "exportDashSummary()" not in text.split("boot()")[-1]:
        text = text.replace(
            "boot();",
            """const exportBtn = document.getElementById("exportDashBtn");
if (exportBtn) exportBtn.addEventListener("click", exportDashSummary);

boot();""",
        )
    return text


def main():
    MOBILE_HTML.write_text(patch_mobile_html(MOBILE_HTML.read_text(encoding="utf-8")), encoding="utf-8")
    MOBILE_JS.write_text(patch_mobile_js(MOBILE_JS.read_text(encoding="utf-8")), encoding="utf-8")
    MOBILE_CSS.write_text(patch_mobile_css(MOBILE_CSS.read_text(encoding="utf-8")), encoding="utf-8")
    DASH_HTML.write_text(patch_dash_html(DASH_HTML.read_text(encoding="utf-8")), encoding="utf-8")
    DASH_JS.write_text(patch_dash_js(DASH_JS.read_text(encoding="utf-8")), encoding="utf-8")
    print("patched mobile + dashboard research options")


if __name__ == "__main__":
    main()
