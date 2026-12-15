from pathlib import Path

dash = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\dashboard\dashboard.js")
text = dash.read_text(encoding="utf-8")

if "function updateDashJob" not in text:
    text = text.replace(
        "  });\n}\n\nfunction normalize(j, live) {",
        "  });\n  applyOverrides();\n}\n\nfunction normalize(j, live) {",
        1,
    )
    helpers = r'''
const OVERRIDE_KEY = "ur360_dashboard_overrides_v1";

function loadOverrides() {
  try { return JSON.parse(localStorage.getItem(OVERRIDE_KEY) || "{}"); }
  catch (err) { return {}; }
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
}

'''
    text = text.replace(
        "function pretty(slug) { return NAMES[slug] || slug; }\n\n",
        "function pretty(slug) { return NAMES[slug] || slug; }\n" + helpers + "\n",
        1,
    )

old = """  if (j.audit && j.audit.length) {
    const audit = document.createElement(\"p\");
    audit.style.marginTop = \"8px\";
    audit.textContent = \"Audit: \" + j.audit.slice(0, 3).map((a) => a.action).join(\" → \");
    copy.append(audit);
  }
  box.append(photoNode({ photo: j.seg_overlay || j.photo, class_slug: j.class_slug, group_id: j.group_id }, \"\"), copy);
  if (j.lat != null && !j.place) {
    resolvePlace(j).then(() => {
      if (selected === j.group_id) showDetail(j);
      const rowMeta = document.querySelector('.job[data-id=\"' + j.group_id + '\"] .meta');
      if (rowMeta) {
        rowMeta.textContent =
          j.group_id + \" · \" + j.split + \" · impact \" + Number(j.impact_index).toFixed(2) + \" · \" + locationLabel(j);
      }
    });
  }
}"""

new = """  if (j.audit && j.audit.length) {
    const audit = document.createElement(\"p\");
    audit.style.marginTop = \"8px\";
    audit.textContent = \"Audit: \" + j.audit.slice(0, 3).map((a) => a.action).join(\" → \");
    copy.append(audit);
  }
  const statusLine = document.createElement(\"p\");
  statusLine.className = \"status-line\";
  statusLine.textContent = \"Status: \" + String(j.status || \"queued\").replace(\"_\", \" \");
  copy.append(statusLine);

  const actions = document.createElement(\"div\");
  actions.className = \"dash-actions\";
  const mk = (label, patch, action, primary) => {
    const btn = document.createElement(\"button\");
    btn.type = \"button\";
    btn.textContent = label;
    if (primary) btn.className = \"primary\";
    btn.onclick = async () => {
      actions.querySelectorAll(\"button\").forEach((b) => { b.disabled = true; });
      await updateDashJob(j, patch, action);
    };
    return btn;
  };
  actions.append(
    mk(\"Confirm / Queue\", { status: \"queued\", human_review: false }, \"confirm_queue\", true),
    mk(\"Needs a person\", { status: \"needs_person\", human_review: true }, \"needs_person\", false),
    mk(\"Repairing\", { status: \"repairing\", human_review: false }, \"repairing\", false),
    mk(\"Mark done\", { status: \"done\", human_review: false, repair_verified: true }, \"mark_done\", true)
  );
  copy.append(actions);

  box.append(photoNode({ photo: j.seg_overlay || j.photo, class_slug: j.class_slug, group_id: j.group_id }, \"\"), copy);
  if (j.lat != null && !j.place) {
    resolvePlace(j).then(() => {
      if (selected === j.group_id) showDetail(j);
      const rowMeta = document.querySelector('.job[data-id=\"' + j.group_id + '\"] .meta');
      if (rowMeta) {
        rowMeta.textContent =
          j.group_id + \" · \" + j.split + \" · \" + (j.status || \"queued\") + \" · impact \" + Number(j.impact_index).toFixed(2) + \" · \" + locationLabel(j);
      }
    });
  }
}"""

if old not in text:
    raise SystemExit("showDetail block not found")
text = text.replace(old, new)
text = text.replace(
    'meta.textContent = j.group_id + " · " + j.split + " · impact " + Number(j.impact_index).toFixed(2) + " · " + gps;',
    'meta.textContent = j.group_id + " · " + j.split + " · " + (j.status || "queued") + " · impact " + Number(j.impact_index).toFixed(2) + " · " + gps;',
)
dash.write_text(text, encoding="utf-8")
print("dashboard updated")

html = Path(r"d:\PROJECTS\AIML NEW\mobile\index.html")
h = html.read_text(encoding="utf-8")
h = h.replace(
    "family=Manrope:wght@400;500;600;700;800&family=Syne:wght@600;700;800",
    "family=Manrope:wght@400;500;600;700;800&family=Outfit:wght@600;700;800",
)
h = h.replace(
    """      <div class=\"brand\">
        <div class=\"mark\" aria-hidden=\"true\">
          <svg viewBox=\"0 0 32 32\" fill=\"none\"><path d=\"M6 22h20M8 16h16M12 10h8\" stroke=\"#f6efe2\" stroke-width=\"1.8\" stroke-linecap=\"round\"/><circle cx=\"16\" cy=\"16\" r=\"2.2\" fill=\"#e7c98a\"/></svg>
        </div>
        <div>
          <p class=\"eyebrow\">Group 23</p>
          <h1>UrbanRepair360</h1>
        </div>
      </div>""",
    """      <div class=\"brand\">
        <div>
          <p class=\"eyebrow\">Group 23</p>
          <h1>UrbanRepair360</h1>
        </div>
      </div>""",
)
html.write_text(h, encoding="utf-8")

css = Path(r"d:\PROJECTS\AIML NEW\mobile\css\app.css")
c = css.read_text(encoding="utf-8")
c = c.replace(
    """.brand { display: flex; gap: 10px; align-items: center; }
.mark {
  width: 40px; height: 40px; border-radius: 12px;
  background: linear-gradient(160deg, #146c66, #0c3f3c);
  box-shadow: 0 8px 18px rgba(15, 95, 90, 0.28);
  display: grid; place-items: center;
}
.mark svg { width: 22px; height: 22px; }
.eyebrow {
  margin: 0;
  font-size: 10px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  font-weight: 800;
  color: var(--teal);
}
h1 {
  margin: 0;
  font-family: Syne, sans-serif;
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.04em;
  line-height: 1;
}""",
    """.brand { display: flex; gap: 10px; align-items: center; }
.eyebrow {
  margin: 0;
  font-size: 10px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  font-weight: 800;
  color: var(--teal);
}
h1 {
  margin: 0;
  font-family: Outfit, Manrope, sans-serif;
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.03em;
  line-height: 1;
}""",
)
css.write_text(c, encoding="utf-8")
print("mobile branding updated")
