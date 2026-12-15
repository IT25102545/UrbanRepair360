"""Improve dashboard status badges, active action highlight, and status updates."""
from pathlib import Path

DASH_JS = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\dashboard\dashboard.js")
DASH_HTML = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\dashboard\index.html")


def patch_css(html: str) -> str:
    old = """  .dash-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
  .dash-actions button{border:1px solid var(--line);background:#f7f9fa;border-radius:12px;padding:8px 12px;font-size:12px;font-weight:700;cursor:pointer;color:var(--ink)}
  .dash-actions button.primary{background:var(--teal);border-color:var(--teal);color:#fff}
  .dash-actions button:disabled{opacity:.55;cursor:wait}
  .status-line{margin-top:8px;font-size:12px;font-weight:700;color:var(--teal)}
  .flag{font-size:11px;font-weight:700;color:var(--u4)}.flag.ok{color:var(--teal)}"""
    # flag line may be elsewhere - do smaller replacements
    html = html.replace(
        """  .dash-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
  .dash-actions button{border:1px solid var(--line);background:#f7f9fa;border-radius:12px;padding:8px 12px;font-size:12px;font-weight:700;cursor:pointer;color:var(--ink)}
  .dash-actions button.primary{background:var(--teal);border-color:var(--teal);color:#fff}
  .dash-actions button:disabled{opacity:.55;cursor:wait}
  .status-line{margin-top:8px;font-size:12px;font-weight:700;color:var(--teal)}""",
        """  .dash-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
  .dash-actions button{border:1px solid var(--line);background:#f7f9fa;border-radius:12px;padding:8px 12px;font-size:12px;font-weight:700;cursor:pointer;color:var(--ink)}
  .dash-actions button.on{color:#fff;box-shadow:0 0 0 2px rgba(15,95,90,.18)}
  .dash-actions button.on[data-status="queued"]{background:#14756e;border-color:#14756e}
  .dash-actions button.on[data-status="needs_person"]{background:#b42318;border-color:#b42318}
  .dash-actions button.on[data-status="repairing"]{background:#c47a1a;border-color:#c47a1a}
  .dash-actions button.on[data-status="done"]{background:#1d6a8a;border-color:#1d6a8a}
  .dash-actions button:disabled{opacity:.55;cursor:wait}
  .status-chip{display:inline-flex;align-items:center;border-radius:999px;padding:5px 10px;font-size:11px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;color:#fff}
  .status-chip.queued{background:#14756e}
  .status-chip.needs_person{background:#b42318}
  .status-chip.repairing{background:#c47a1a}
  .status-chip.done{background:#1d6a8a}
  .status-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
  .status-row .label{font-size:12px;font-weight:700;color:var(--muted)}""",
    )
    return html


def patch_js(text: str) -> str:
    if "function statusInfo" not in text:
        text = text.replace(
            "function pretty(slug) { return NAMES[slug] || slug; }\n",
            """function pretty(slug) { return NAMES[slug] || slug; }

function jobStatus(j) {
  const raw = String((j && j.status) || "").toLowerCase();
  if (raw === "needs_person" || raw === "queued" || raw === "repairing" || raw === "done") return raw;
  if (j && j.human_review) return "needs_person";
  return "queued";
}

function statusInfo(status) {
  const map = {
    queued: { label: "Queued", cls: "queued" },
    needs_person: { label: "Needs a person", cls: "needs_person" },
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
""",
            1,
        )

    # harden updateDashJob
    old_update = """async function updateDashJob(job, patch, action) {
  if (!job) return;
  if (!Array.isArray(job.audit)) job.audit = [];
  Object.assign(job, patch);
  job.audit = [{
    at: new Date().toISOString(),
    action: action || "dashboard_update",
    by: "officer",
    patch
  }, ...job.audit].slice(0, 20);

  const overrides = loadOverrides();
  overrides[job.group_id] = {
    ...(overrides[job.group_id] || {}),
    status: job.status,
    human_review: job.human_review,
    note: job.note,
    repair_verified: job.repair_verified,
    audit: job.audit
  };
  localStorage.setItem(OVERRIDE_KEY, JSON.stringify(overrides));

  const payload = {
    group_id: job.group_id,
    id: job.group_id,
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
    status: job.status || "queued",
    created_at: job.created_at || new Date().toISOString()
  };

  try {
    const res = await fetch("/api/jobs", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    setSync(true, "Status saved · " + job.group_id + " → " + job.status);
  } catch (err) {
    setSync(false, "Status saved on this browser · API offline");
  }
  draw();
  showDetail(job);
}"""

    new_update = """async function updateDashJob(job, patch, action) {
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
}"""

    if old_update not in text:
        raise SystemExit("updateDashJob block missing")
    text = text.replace(old_update, new_update)

    # normalize status
    text = text.replace(
        'status: j.status || "queued",',
        'status: (j.status || (j.human_review ? "needs_person" : "queued")),',
        1,
    )

    # replace showDetail status+actions section
    old_actions = """  const statusLine = document.createElement("p");
  statusLine.className = "status-line";
  statusLine.textContent = "Status: " + String(j.status || "queued").replace("_", " ");
  copy.append(statusLine);

  const actions = document.createElement("div");
  actions.className = "dash-actions";
  const mk = (label, patch, action, primary) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = label;
    if (primary) btn.className = "primary";
    btn.onclick = async () => {
      actions.querySelectorAll("button").forEach((b) => { b.disabled = true; });
      await updateDashJob(j, patch, action);
    };
    return btn;
  };
  actions.append(
    mk("Confirm / Queue", { status: "queued", human_review: false }, "confirm_queue", true),
    mk("Needs a person", { status: "needs_person", human_review: true }, "needs_person", false),
    mk("Repairing", { status: "repairing", human_review: false }, "repairing", false),
    mk("Mark done", { status: "done", human_review: false, repair_verified: true }, "mark_done", true)
  );
  copy.append(actions);"""

    new_actions = """  const currentStatus = jobStatus(j);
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
    mk("Confirm / Queue", "queued", { status: "queued", human_review: false }, "confirm_queue"),
    mk("Needs a person", "needs_person", { status: "needs_person", human_review: true }, "needs_person"),
    mk("Repairing", "repairing", { status: "repairing", human_review: false }, "repairing"),
    mk("Mark done", "done", { status: "done", human_review: false, repair_verified: true }, "mark_done")
  );
  copy.append(actions);"""

    if old_actions not in text:
        raise SystemExit("actions block missing")
    text = text.replace(old_actions, new_actions)

    # list row: replace Clear/Needs flag with status chip
    old_list = """    const flag = document.createElement("span");
    flag.className = "flag" + (j.human_review ? "" : " ok");
    flag.textContent = j.human_review ? "Needs a person" : "Clear";
    title.append(h, pill, flag);
    const meta = document.createElement("p");
    meta.className = "meta";
    const gps = locationLabel(j);
    meta.textContent = j.group_id + " · " + j.split + " · " + (j.status || "queued") + " · impact " + Number(j.impact_index).toFixed(2) + " · " + gps;"""

    new_list = """    const st = statusChip(jobStatus(j));
    title.append(h, pill, st);
    const meta = document.createElement("p");
    meta.className = "meta";
    const gps = locationLabel(j);
    meta.textContent = j.group_id + " · " + j.split + " · impact " + Number(j.impact_index).toFixed(2) + " · " + gps;"""

    if old_list not in text:
        raise SystemExit("list flag block missing")
    text = text.replace(old_list, new_list)

    # pullInbox skip + refresh detail
    old_pull = """async function pullInbox() {
  try {
    const res = await fetch("/api/jobs", { cache: "no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    LIVE_JOBS = Array.isArray(data.jobs) ? data.jobs : [];
    rebuild();
    setSync(true, "Live inbox · " + LIVE_JOBS.length + " mobile reports");
    draw();
  } catch (err) {"""

    new_pull = """async function pullInbox() {
  if (Date.now() < skipPullUntil) return;
  try {
    const res = await fetch("/api/jobs", { cache: "no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    LIVE_JOBS = Array.isArray(data.jobs) ? data.jobs : [];
    rebuild();
    setSync(true, "Live inbox · " + LIVE_JOBS.length + " mobile reports");
    draw();
    if (selected) {
      const fresh = JOBS.find((x) => x.group_id === selected);
      if (fresh) showDetail(fresh);
    }
  } catch (err) {"""

    if old_pull not in text:
        raise SystemExit("pullInbox missing")
    text = text.replace(old_pull, new_pull)
    return text


def main():
    DASH_HTML.write_text(patch_css(DASH_HTML.read_text(encoding="utf-8")), encoding="utf-8")
    DASH_JS.write_text(patch_js(DASH_JS.read_text(encoding="utf-8")), encoding="utf-8")
    print("status UI improved")


if __name__ == "__main__":
    main()
