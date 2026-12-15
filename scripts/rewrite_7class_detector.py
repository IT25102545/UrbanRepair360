"""Replace mobile detector with independent 7-class scores."""
from pathlib import Path

DETECT = r'''
  function clamp(min, max, v) { return Math.max(min, Math.min(max, v)); }
  function clamp01(v) { return clamp(0, 1, v); }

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
      research_note: "On-device 7-class research scorer (not Colab models).",
    };
  }

'''


def replace_block(text: str, start_name: str, end_name: str, new_block: str) -> str:
    start = text.find(f"  function {start_name}(")
    end = text.find(f"  function {end_name}(")
    if start < 0 or end < 0 or end <= start:
        raise SystemExit(f"cannot find {start_name}..{end_name}")
    return text[:start] + new_block + text[end:]


def main():
    path = Path(r"d:\PROJECTS\AIML NEW\cloudflare_pack\public\mobile\js\app.js")
    text = path.read_text(encoding="utf-8")

    # Remove old clamp helpers if present after analyzeFrame to avoid duplicates
    # Replace scoreAllClasses through analyzeFrame (keep buildSegOverlay etc.)
    # Current order: scoreAllClasses, conformal..., quality..., buildSeg..., ... analyzeFrame, grabFrame/clamp?

    # Find analyzeFrame and scoreAllClasses independently
    # Replace scoreAllClasses function only
    s0 = text.find("  function scoreAllClasses(")
    s1 = text.find("  function conformalFromScores(")
    if s0 < 0 or s1 < 0:
        raise SystemExit("scoreAllClasses missing")
    # extract scoreAllClasses from DETECT
    score_fn = DETECT[DETECT.find("  function scoreAllClasses(") : DETECT.find("  function analyzeFrame(")]
    text = text[:s0] + score_fn + text[s1:]

    # Remove existing clamp/clamp01 near analyzeFrame if any later
    a0 = text.find("  function analyzeFrame(")
    a1 = text.find("  function grabFrame(")
    if a0 < 0 or a1 < 0:
        raise SystemExit("analyzeFrame missing")
    analyze_fn = DETECT[DETECT.find("  function clamp(") : ]
    # DETECT ends with analyzeFrame and clamps at start - reorder: put analyze then clamps before grabFrame
    analyze_only = DETECT[DETECT.find("  function analyzeFrame(") :]
    clamps = DETECT[DETECT.find("  function clamp(") : DETECT.find("  function scoreAllClasses(")]
    # Actually DETECT starts with clamp then scoreAll then analyze. Rebuild:
    clamps = "  function clamp(min, max, v) { return Math.max(min, Math.min(max, v)); }\n  function clamp01(v) { return clamp(0, 1, v); }\n\n"
    analyze_only = DETECT[DETECT.find("  function analyzeFrame(") :]
    # strip trailing clamps from analyze_only if any - analyze_only in DETECT doesn't include leading clamps
    text = text[:a0] + clamps + analyze_only + text[a1:]

    # Update glass score readout for all 7
    old = "          ` · car ${result.car_score} · litter ${result.litter_score} · road ${result.road_score} · hole ${result.hole_score}`;"
    new = "          ` · car ${result.car_score} · litter ${result.litter_score} · road ${result.road_score} · hole ${result.hole_score} · sign ${result.sign_score} · vand ${result.vandalism_score}`;"
    if old in text:
        text = text.replace(old, new)

    # Dedupe clamp if duplicated
    first = text.find("  function clamp(min, max, v)")
    second = text.find("  function clamp(min, max, v)", first + 5)
    while second > 0:
        # remove second clamp+clamp01 pair
        end = text.find("\n  function ", second + 5)
        text = text[:second] + text[end + 1 :]
        second = text.find("  function clamp(min, max, v)", first + 5)

    path.write_text(text, encoding="utf-8")
    print("rewrote 7-class detector", path.stat().st_size)


if __name__ == "__main__":
    main()
