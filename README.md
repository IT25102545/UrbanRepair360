# UrbanRepair360

**A Geometry-Aware, Value-Passing, and Risk-Audited Municipal Issue Intelligence System**

UrbanRepair360 is a modular computer vision pipeline that turns a street photograph into a structured municipal maintenance case: issue classification across 7 civic distress categories, damage mask localization, relative monocular depth geometry, transparent urgency scoring (Levels 1–4), and an interactive mobile-to-officer dashboard workflow.

---

## Architecture Overview

Rather than relying on a single monolithic model, UrbanRepair360 uses a deterministic **value-passing pipeline**:

```text
Street Photo (RGB + optional GPS)
  │
  ├─► 1. Classification Cascade (7 Classes)
  │     ConvNeXt V2-Base ──► DINOv2-Base (+ pass head) ──► SigLIP-Base (+ pass head) ──► ViT-B/16 (+ pass head)
  │
  ├─► 2. Damage Localization
  │     Live Demo: Concept-prompted SAM 3 (largest region, empty-mask fallback)
  │     Offline Benchmark: DeepLabV3+ (ResNet-50), SegFormer-B2, YOLOv8n-seg
  │
  ├─► 3. Geometry & Relative Depth
  │     Mask Area (A) + Lower-Half Obstruction (O) + Depth Anything V2 Small Relative Contrast (ΔD)
  │
  └─► 4. Urgency Scoring & Triage
        Impact = 0.40·Hazard + 0.25·Area + 0.20·Obstruction + 0.15·|ΔD|  ──► Urgency 1–4
        Mobile Upload (/mobile/) ──► API (/api/jobs) ──► Officer Dashboard (/dashboard/)
```

---

## Dataset & Split Protocol

- **Source:** [Road Issues Detection Dataset (Kaggle)](https://www.kaggle.com/) — 9,660 raw JPEG files audited down to **4,452 clean unique-scene images** via cryptographic + perceptual hash (`dHash`/`pHash`) deduplication and quality filtering.
- **Frozen Grouped Split (seed `42`, 0 cross-split group leaks):**
  - **Train:** 2,893 clean images (6,279 with train-only augmentations)
  - **Validation:** 667 images (checkpoint selection)
  - **Calibration:** 445 images (conformal calibration)
  - **Test:** 447 images (held-out final evaluation)
- **Classes (7):** `vandalism` (1,814), `littering_garbage` (1,318), `broken_road_sign` (679), `pothole` (480), `damaged_road` (99), `illegal_parking` (34), `mixed_issues` (28).
- **Verified Mask Subset:** 484 human-checked binary damage masks (324 train / 64 val / 48 calibration / 48 test).

---

## Key Benchmark Results

### Classification (Frozen Test Split, `n = 447`, Primary Metric: Macro-F1)

| Model / Stage | Val Macro-F1 | Cal Macro-F1 | Test Macro-F1 | Test Top-1 Acc. |
|---|---:|---:|---:|---:|
| Heuristic Control (Non-ML) | — | — | 0.2238 | 40.94% |
| Logistic Regression (Quality Features) | 0.4060 | — | 0.3728 | — |
| Random Forest (7 Quality Features) | 0.4980 | — | 0.5096 | 84.12% |
| ConvNeXt V2-Base (Standalone / Stage C1) | 0.8350 | 0.7839 | 0.7616 | 96.87% |
| DINOv2-Base (Standalone, Frozen) | 0.7938 | — | 0.7831 | 94.85% |
| SigLIP-Base (Standalone, Fine-Tuned) | 0.7690 | — | 0.8250 | 95.50% |
| ViT-B/16 (Standalone, Fine-Tuned) | 0.7816 | — | 0.8581 | 97.09% |
| **4-Stage Value-Passing Cascade (Stage C4)** | **0.8219** | **0.8432** | **0.9001** | **97.54%** |

### Binary Damage Segmentation (484 Checked Masks, `n_test = 48`)

| Model | Backbone | Val Damage IoU | Test Damage IoU | Test mIoU |
|---|---|---:|---:|---:|
| YOLOv8n-seg | CSPDarkNet | 0.567 | 0.485 | 0.558 |
| SegFormer-B2 | MiT-B2 | **0.621** | 0.575 | 0.667 |
| **DeepLabV3+** | **ResNet-50** | 0.606 | **0.581** | **0.691** |

### Geometry, Risk Audit & Urgency Findings

- **Relative Depth (`Depth Anything V2 Small`, 484 masks):** Mean area `0.357`, mean lower-half obstruction `0.332`, mean relative depth contrast `0.272` (ground-truth masks) / `0.259` (fused masks). Relative contrast only — no metric centimetre depth is claimed.
- **Urgency Alignment (64 shared validation scenes):** Inter-annotator QWK = `0.605` (50.0% exact match); quartile formula QWK = `0.090 / −0.028`; 4-feature learned logistic head QWK = `0.107 / 0.187`.
- **Split Conformal Audit (`n_cal = 445`, `α = 0.10`):** Achieved `97.5%` test coverage with singleton sets (mean set size `1.00`, `0%` abstention), showing that uncalibrated softmax outputs require temperature scaling or confidence cutoffs for abstention queues.
- **Spatial-Visual Duplicates:** 252 candidate cross-group duplicate pairs surfaced across 1,318 GPS-bearing images (`≤ 50 m` same class or DINOv2 cosine `≥ 0.92` within `80 m`).

---

## Repository Structure

```text
UrbanRepair360/
├── configs/
│   └── project.yaml              # Split, preprocessing, class taxonomy & metric config
├── live_demo/
│   ├── chain.py                  # End-to-end 4-stage cascade + SAM 3 + Depth + Urgency
│   ├── server.py                 # Local HTTP server (:8790) for /mobile/ & /dashboard/
│   ├── mobile.html               # Mobile upload interface
│   ├── dashboard.html            # Officer case queue & map interface
│   └── download_weights.ps1      # Helper script to fetch HF base weights
├── cloudflare_pack/              # Cloudflare Pages + Functions + KV web deployment
├── notebooks/                    # EDA & Colab T4 training notebooks
├── scripts/                      # Preprocessing, baselines, evaluation & reporting scripts
├── artifacts/
│   ├── class_counts.csv          # Audited dataset counts
│   ├── splits/                   # Frozen split manifests & leakage verification CSVs
│   ├── cases/                    # Cascade probability logs, pass heads (.pt), urgency CSVs
│   └── metrics/                  # Saved evaluation JSON summaries (weights excluded)
├── pyproject.toml
├── requirements.txt
└── requirements-colab.txt
```

---

## Setup & Running Locally

### 1. Environment Installation (Python 3.12)

```bash
python3.12 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install torch torchvision transformers ultralytics
```

### 2. Model Weights & Dataset (Not Stored in Git)

Large model checkpoints and raw image datasets are excluded from GitHub due to file size limits. Place them in the paths below before running the live inference server:

| File / Folder | Expected Path | Approx. Size |
|---|---|---:|
| SAM 3 weights | `live_demo/sam3.pt` | 3.2 GB |
| Stage C1 (ConvNeXt V2) | `artifacts/metrics/clf_fonseka/best.pt` | 335 MB |
| Stage C2 (DINOv2-Base) | `artifacts/metrics/clf_weerasinghe/best.pt` | 330 MB |
| Stage C3 (SigLIP-Base) | `artifacts/metrics/clf_wimalasiri/best.pt` | 354 MB |
| Stage C4 (ViT-B/16) | `artifacts/metrics/clf_herath/best.pt` | 327 MB |
| HF Base Models (`READY`) | `live_demo/weights/` | ~2–3 GB |

*(The three 23 KB cascade pass heads in `artifacts/cases/` are lightweight and included directly in the repository.)*

### 3. Run the Local Live Demo

```bash
cd live_demo
python -u server.py
```

- **Mobile capture UI:** `http://127.0.0.1:8790/mobile/`
- **Officer dashboard:** `http://127.0.0.1:8790/dashboard/`

---

## Limitations & Ethical Safeguards

- **Research Prototype Only:** Trained and evaluated on a public Kaggle dataset; external validation on local Sri Lankan streets is required before municipal deployment.
- **No Unsupervised Citations:** Provisional illegal-parking rupee fees are for demonstration/triage only and must require human officer sign-off prior to enforcement.
- **Non-Metric Depth:** Monocular depth outputs relative contrast only, not calibrated centimetre measurements.
- **GPS & Privacy:** Missing GPS coordinates remain `NULL` (never imputed). Production deployment requires mandatory server-side face and license-plate redaction prior to storage.
