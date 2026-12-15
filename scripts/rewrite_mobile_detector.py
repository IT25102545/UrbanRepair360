"""Rewrite mobile on-device detector with balanced car/litter/road scores."""
from pathlib import Path

NEW_SCORE = r'''  function scoreAllClasses(area, obstruction, depth, features) {
    const scores = {};
    const car = features.carScore || 0;
    const hole = features.holeScore || 0;
    const litter = features.litterScore || 0;
    const road = features.roadScore || 0;
    Object.keys(HAZARD).forEach((slug) => {
      const geo = scoreClass(slug, area, obstruction, depth);
      let bonus = 0;
      if (slug === "illegal_parking") {
        bonus += car * 2.6 + (features.carBodyFrac || 0) * 2.2 + (features.paintFrac || 0) * 1.8;
        bonus += (features.redFrac || 0) * 1.2;
        bonus -= road * 1.6 + litter * 1.2;
      }
      if (slug === "pothole") {
        bonus += hole * 2.4 + (features.lowerDarkFrac || 0) * 1.1 + road * 0.7;
        bonus -= car * 2.0 + litter * 1.8;
      }
      if (slug === "damaged_road") {
        bonus += road * 2.2 + (features.edgeFrac || 0) * 0.9 + (features.asphaltFrac || 0) * 1.0;
        bonus -= car * 1.8 + litter * 1.2;
      }
      if (slug === "broken_road_sign") {
        bonus += (features.edgeFrac || 0) * 0.7 + (features.brightFrac || 0) * 0.5;
        bonus -= car * 0.8 + road * 0.6 + litter * 0.4;
      }
      if (slug === "littering_garbage") {
        bonus += litter * 2.6 + (features.colorfulFrac || 0) * 1.6 + (features.trashPaleFrac || 0) * 1.4;
        bonus -= car * 2.2 + road * 1.0 + (features.carBodyFrac || 0) * 2.0;
      }
      if (slug === "vandalism") {
        bonus += (features.edgeFrac || 0) * 0.5 - (features.darkFrac || 0) * 0.2 - car * 0.5 - road * 0.3;
      }
      if (slug === "mixed_issues") {
        bonus += (features.darkFrac || 0) * 0.3 + (features.edgeFrac || 0) * 0.3;
      }
      scores[slug] = geo.impact + bonus;
    });
    return scores;
  }
'''

NEW_ANALYZE = r'''  function analyzeFrame(imgEl) {
    const canvas = $("snapCanvas");
    const w = 160;
    const h = 120;
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(imgEl, 0, 0, w, h);
    const data = ctx.getImageData(0, 0, w, h).data;
    const n = w * h;

    let dark = 0;
    let bright = 0;
    let redish = 0;
    let greenish = 0;
    let edge = 0;
    let lowerDark = 0;
    let asphalt = 0;
    let hole = 0;
    let paint = 0;
    let carBody = 0;
    let colorful = 0;
    let trashPale = 0;
    let clutter = 0;

    const lowerStart = Math.floor(h * 0.55) * w;
    const midStart = Math.floor(h * 0.2) * w;
    const midEnd = Math.floor(h * 0.88) * w;

    for (let i = 0, px = 0; i < data.length; i += 4, px++) {
      const r = data[i];
      const g = data[i + 1];
      const b = data[i + 2];
      const y = 0.299 * r + 0.587 * g + 0.114 * b;
      const mx = Math.max(r, g, b);
      const mn = Math.min(r, g, b);
      const sat = (mx - mn) / (mx + 1e-3);
      const inMid = px >= midStart && px < midEnd;
      const inLower = px >= lowerStart;

      if (y < 70) dark++;
      if (y > 200) bright++;
      if (r > 145 && g < 115 && b < 115) redish++;
      if (g > r + 22 && g > b + 12) greenish++;
      if (inLower && y < 80) lowerDark++;

      // Asphalt / road surface (dull gray, mid-dark)
      if (sat < 0.09 && y > 35 && y < 135) asphalt++;
      if (inLower && y < 52 && sat < 0.1) hole++;

      // Car paint: strong non-green chroma in mid band
      if (inMid && sat > 0.2 && y > 40 && y < 215 && !(g > r + 20 && g > b + 10)) paint++;

      // White/silver/black car bodies: large mid-band pale or dark panels
      // (distinct from tiny trash fragments)
      if (inMid && sat < 0.12 && ((y > 110 && y < 215) || (y > 25 && y < 70))) carBody++;

      // Litter colorful scraps
      if (sat > 0.24 && y > 65 && y < 230 && !(g > r + 28 && g > b + 18)) colorful++;

      // Pale trash only in scattered/high brightness crumbs, not big car panels
      if (!inMid && y > 165 && sat < 0.14) trashPale++;
      if (inLower && y > 150 && sat < 0.14 && y < 210) trashPale++;

      if ((y > 150 && sat > 0.16) || (y > 185 && sat < 0.12 && !inMid)) clutter++;

      if (px % w < w - 1) {
        const ny = 0.299 * data[i + 4] + 0.587 * data[i + 5] + 0.114 * data[i + 6];
        if (Math.abs(y - ny) > 28) edge++;
      }
    }

    const features = {
      darkFrac: dark / n,
      brightFrac: bright / n,
      edgeFrac: edge / n,
      redFrac: redish / n,
      greenFrac: greenish / n,
      lowerDarkFrac: lowerDark / (n * 0.45),
      asphaltFrac: asphalt / n,
      paintFrac: paint / n,
      carBodyFrac: carBody / n,
      colorfulFrac: colorful / n,
      trashPaleFrac: trashPale / n,
      clutterFrac: clutter / n,
      vehicleFrac: 0,
    };
    features.vehicleFrac = features.paintFrac + features.carBodyFrac * 0.65;

    // Balanced scores in [0,1]
    features.carScore = clamp01(
      features.paintFrac * 2.8 +
        features.carBodyFrac * 2.4 +
        features.redFrac * 1.3 -
        features.asphaltFrac * 0.9 -
        features.trashPaleFrac * 0.8
    );
    features.roadScore = clamp01(
      features.asphaltFrac * 1.7 +
        features.edgeFrac * 1.1 +
        features.darkFrac * 0.45 -
        features.paintFrac * 2.0 -
        features.carBodyFrac * 2.2 -
        features.colorfulFrac * 1.0
    );
    features.litterScore = clamp01(
      features.colorfulFrac * 2.1 +
        features.trashPaleFrac * 1.8 +
        features.clutterFrac * 0.9 +
        features.brightFrac * 0.35 -
        features.carBodyFrac * 2.4 -
        features.paintFrac * 1.8 -
        features.asphaltFrac * 0.7
    );
    features.holeScore = clamp01(
      (hole / n) * 3.0 +
        features.lowerDarkFrac * 1.15 +
        features.roadScore * 0.4 -
        features.carScore * 1.2 -
        features.litterScore * 1.2 -
        features.carBodyFrac * 1.5
    );

    // Decision order with hard scene gates
    const looksLikeParking =
      features.carScore >= 0.3 ||
      (features.carBodyFrac >= 0.1 && features.paintFrac + features.carBodyFrac >= 0.12) ||
      (features.carBodyFrac >= 0.14 && features.roadScore < 0.35);
    const looksLikeLitter =
      !looksLikeParking &&
      (features.litterScore >= 0.3 ||
        (features.colorfulFrac >= 0.09 && features.carBodyFrac < 0.08));
    const looksLikeRoad =
      !looksLikeParking &&
      !looksLikeLitter &&
      (features.roadScore >= 0.28 ||
        (features.asphaltFrac >= 0.25 && features.edgeFrac >= 0.1));

    let slug = "damaged_road";
    if (looksLikeParking) slug = "illegal_parking";
    else if (looksLikeLitter) slug = "littering_garbage";
    else if (looksLikeRoad && features.holeScore >= 0.24) slug = "pothole";
    else if (looksLikeRoad) slug = "damaged_road";
    else if (features.edgeFrac > 0.15 && features.brightFrac > 0.14 && features.asphaltFrac < 0.2) slug = "broken_road_sign";
    else if (features.edgeFrac > 0.12 && features.darkFrac < 0.15) slug = "vandalism";
    else if (features.darkFrac > 0.18 && features.edgeFrac > 0.12) slug = "mixed_issues";

    const area = clamp(
      0.08,
      0.92,
      looksLikeParking
        ? features.vehicleFrac * 1.6 + 0.15
        : looksLikeLitter
          ? features.clutterFrac * 1.3 + features.brightFrac * 0.8
          : features.darkFrac * 1.4 + features.edgeFrac * 0.9
    );
    const obstruction = clamp(
      0.05,
      0.95,
      looksLikeParking
        ? features.vehicleFrac * 1.2
        : looksLikeLitter
          ? features.clutterFrac * 1.1
          : features.lowerDarkFrac * 1.2
    );
    const depth = clamp(
      0.05,
      0.8,
      looksLikeParking || looksLikeLitter
        ? 0.08
        : Math.abs(features.darkFrac - features.brightFrac) + features.edgeFrac * 0.4
    );

    const scores = scoreAllClasses(area, obstruction, depth, features);
    scores[slug] = (scores[slug] || 0) + 0.2;
    if (looksLikeParking) {
      scores.illegal_parking += 0.55;
      scores.littering_garbage -= 0.55;
      scores.pothole -= 0.35;
      scores.damaged_road -= 0.35;
    } else if (looksLikeLitter) {
      scores.littering_garbage += 0.45;
      scores.illegal_parking -= 0.4;
      scores.pothole -= 0.35;
    } else if (looksLikeRoad) {
      scores.illegal_parking -= 0.5;
      scores.littering_garbage -= 0.35;
      if (features.holeScore >= 0.24) scores.pothole += 0.4;
      else scores.damaged_road += 0.4;
    }

    const ranked = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    slug = ranked[0][0];
    // Final safety: parking scene never stays as litter
    if (looksLikeParking && slug === "littering_garbage") slug = "illegal_parking";
    if (looksLikeRoad && slug === "illegal_parking") {
      slug = features.holeScore >= 0.24 ? "pothole" : "damaged_road";
    }

    const geo = scoreClass(slug, area, obstruction, depth);
    const conf = conformalFromScores(scores, slug);
    if (looksLikeParking && !conf.prediction_set.includes("illegal_parking")) {
      conf.prediction_set = ["illegal_parking", ...conf.prediction_set].slice(0, 4);
      conf.human_review_rule = true;
    }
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
      class_scores: scores,
      prediction_set: conf.prediction_set,
      conformal_review: conf.human_review_rule,
      car_score: +features.carScore.toFixed(3),
      hole_score: +features.holeScore.toFixed(3),
      litter_score: +features.litterScore.toFixed(3),
      road_score: +features.roadScore.toFixed(3),
      ...quality,
      seg_overlay: buildSegOverlay(imgEl, maskHint),
      research_note: "On-device research demo (not the trained Colab models).",
    };
  }

  function clamp(min, max, v) {
    return Math.max(min, Math.min(max, v));
  }
  function clamp01(v) {
    return clamp(0, 1, v);
  }

'''


def replace_fn(text: str, name: str, new_fn: str) -> str:
    start = text.find(f"  function {name}(")
    if start < 0:
        raise SystemExit(f"missing {name}")
    # find next function at same indent
    nxt = text.find("\n  function ", start + 5)
    if nxt < 0:
        raise SystemExit(f"no next after {name}")
    return text[:start] + new_fn + text[nxt + 1 :]


def main():
    path = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\mobile\js\app.js")
    text = path.read_text(encoding="utf-8")
    text = replace_fn(text, "scoreAllClasses", NEW_SCORE)
    text = replace_fn(text, "analyzeFrame", NEW_ANALYZE)

    # clearer score line in glass
    old_q = """      if (result.car_score != null) {
        q.textContent += ` · car ${result.car_score} · hole ${result.hole_score}`;
        if (result.litter_score != null) q.textContent += ` · litter ${result.litter_score}`;
        if (result.road_score != null) q.textContent += ` · road ${result.road_score}`;
      }"""
    new_q = """      if (result.car_score != null) {
        q.textContent =
          (result.quality_ok ? `Quality OK ${result.quality_score.toFixed(2)}` : `Quality flag`) +
          ` · car ${result.car_score} · litter ${result.litter_score} · road ${result.road_score} · hole ${result.hole_score}`;
      }"""
    if old_q in text:
        text = text.replace(old_q, new_q)

    path.write_text(text, encoding="utf-8")
    print("cloudflare mobile detector rewritten")


if __name__ == "__main__":
    main()
