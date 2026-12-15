const STORE_URL = "https://urbanrepair360.internal/jobs-inbox-v1";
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
  if (typeof photo === "string" && photo.startsWith("data:image/") && photo.length < 800) {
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
    note: String(input.note || "From mobile report").slice(0, 500),
    lat: input.lat == null || input.lat === "" ? null : Number(input.lat),
    lon: input.lon == null || input.lon === "" ? null : Number(input.lon),
    place: String(input.place || "").slice(0, 160),
    photo,
    seg_overlay: typeof input.seg_overlay === "string" ? input.seg_overlay : null,
    after_photo: typeof input.after_photo === "string" ? input.after_photo : null,
    prediction_set: Array.isArray(input.prediction_set) ? input.prediction_set.slice(0, 4) : [],
    quality_ok: input.quality_ok !== false,
    quality_score: input.quality_score == null ? null : Number(input.quality_score),
    quality_issues: Array.isArray(input.quality_issues) ? input.quality_issues.slice(0, 6) : [],
    redacted: !!input.redacted,
    repair_verified: input.repair_verified == null ? null : !!input.repair_verified,
    repair_change: input.repair_change == null ? null : Number(input.repair_change),
    audit: Array.isArray(input.audit) ? input.audit.slice(0, 20) : [],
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
  const url = new URL(context.request.url);
  const id = String(url.searchParams.get("id") || "").trim();
  const jobs = await readJobs(context.env);
  if (!id) {
    await writeJobs(context.env, []);
    return json({ ok: true, jobs: [], count: 0, cleared: true });
  }
  const next = jobs.filter((j) => (j.group_id || j.id) !== id);
  await writeJobs(context.env, next);
  return json({ ok: true, deleted: id, count: next.length, jobs: next });
}
