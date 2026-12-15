from pathlib import Path

p = Path(r"d:\PROJECTS\AIML NEW\mobile\js\app.js")
t = p.read_text(encoding="utf-8")

old = """      if (px >= midStart && px < midEnd) {
        if (
          (sat > 0.16 && y > 50 && y < 210 && !(g > r + 25 && g > b + 15)) ||
          (sat < 0.14 && y > 85 && y < 195 && Math.abs(r - g) < 22 && Math.abs(g - b) < 22)
        ) {
          vehicle++;
        }
      }"""
new = """      if (px >= midStart && px < midEnd) {
        const nonGreenPaint = sat > 0.22 && y > 45 && y < 210 && !(g > r + 22 && g > b + 12);
        const warmCar = sat > 0.18 && y > 50 && y < 200 && r > g + 8 && r > b + 5;
        const coolCar = sat > 0.2 && y > 50 && y < 200 && b > r + 10 && b > g + 5;
        if (nonGreenPaint || warmCar || coolCar) vehicle++;
      }"""
if old in t:
    t = t.replace(old, new)
    print("vehicle ok")
else:
    print("vehicle skip")

old2 = """    const carScore = Math.min(
      1,
      vehicleFrac * 2.2 + (horizEdge / n) * 1.4 + redFrac * 1.5 + Math.max(0, brightFrac - 0.05) * 0.6
    );
    const litterScore = Math.min(
      1,
      colorfulFrac * 2.0 + plasticFrac * 2.2 + clutterFrac * 1.3 + brightFrac * 0.9 - lowerDarkFrac * 0.7 - carScore * 0.5
    );
    const holeScore = Math.min(
      1,
      (hole / n) * 3.2 +
        lowerDarkFrac * 0.9 -
        vehicleFrac * 1.8 -
        carScore * 0.8 -
        litterScore * 1.6 -
        plasticFrac * 1.4 -
        colorfulFrac * 1.2
    );

    let slug = "damaged_road";
    if (carScore >= 0.28 || vehicleFrac >= 0.14 || redFrac > 0.035) slug = "illegal_parking";
    else if (
      litterScore >= 0.26 ||
      plasticFrac >= 0.12 ||
      (colorfulFrac >= 0.1 && brightFrac >= 0.12 && holeScore < 0.28)
    ) {
      slug = "littering_garbage";
    } else if (holeScore > 0.28 && carScore < 0.2 && litterScore < 0.2) slug = "pothole";"""

new2 = """    const carScore = Math.max(0, Math.min(1, vehicleFrac * 3.2 + redFrac * 1.8 - edgeFrac * 0.35));
    const roadScore = Math.max(0, Math.min(1, edgeFrac * 1.3 + darkFrac * 0.7 - vehicleFrac * 2.0 - colorfulFrac * 1.2));
    const litterScore = Math.max(0, Math.min(1, colorfulFrac * 2.0 + plasticFrac * 2.2 + clutterFrac * 1.1 + brightFrac * 0.7 - lowerDarkFrac * 0.5 - carScore * 0.4));
    const holeScore = Math.max(0, Math.min(1, (hole / n) * 3.0 + lowerDarkFrac * 1.1 + roadScore * 0.45 - vehicleFrac * 1.5 - carScore * 0.6 - litterScore * 1.4));

    let slug = "damaged_road";
    const looksLikeCar = carScore >= 0.34 && vehicleFrac >= 0.07 && roadScore < carScore + 0.05;
    if (looksLikeCar || (redFrac > 0.05 && vehicleFrac >= 0.05 && roadScore < 0.35)) slug = "illegal_parking";
    else if (litterScore >= 0.28 || plasticFrac >= 0.12) slug = "littering_garbage";
    else if (holeScore >= 0.26 && roadScore >= 0.2) slug = "pothole";
    else if (roadScore >= 0.32 || edgeFrac >= 0.12) slug = holeScore >= 0.18 ? "pothole" : "damaged_road";"""

if old2 in t:
    t = t.replace(old2, new2)
    print("scores ok")
else:
    print("scores skip")

p.write_text(t, encoding="utf-8")
