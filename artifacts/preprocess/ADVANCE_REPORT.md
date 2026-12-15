# Advanced data pass (clean split frozen)

Val / calibration / test **group_ids did not change**. Macro-F1 stays the primary metric.

## What changed

- Letterbox 384 with RGB pad (114,114,114) — no stretch.
- Safe extra train augs (visual dups of train groups only): **3386**
- Eval-primary images (metrics / EDA / test): **4452**
- Residual cross-split near-dup pairs (flag only): **2622**
- Train keepers down-weighted as residual leak: **787**
- Train keepers with OOF label-noise ≥ 0.75: **206**
- Train images used for pixel mean/std: **6279**
- Train mean RGB: `[0.4785, 0.4698, 0.456]`
- Train std RGB: `[0.2746, 0.2689, 0.2723]`

## How to train

- Load `split_manifest.csv`. Filter `usable`.
- Metrics / early-stop / test: `eval_primary == True` only.
- Loss: `train_sample_weight` (class-balanced × quality × overlay × noise × leak).
- Optional: subtract `logit_adjustment` (see `artifacts/metrics/logit_adjustment.json`).
- Do not resplit. Do not train on dropped blanks or val/test visual copies.

Class priors (eval-primary train): `{'littering_garbage': 0.29623228482544073, 'vandalism': 0.40753543034911854, 'broken_road_sign': 0.15243691669547182, 'damaged_road': 0.02212236432768752, 'illegal_parking': 0.0076045627376425855, 'mixed_issues': 0.006221914967162115, 'pothole': 0.10784652609747666}`
