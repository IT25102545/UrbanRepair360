# Preprocess report

Original `data/` is unchanged. Keep/drop log: `artifacts/preprocess/image_decisions.csv`.
Official modelling file: `artifacts/splits/split_manifest.csv`.

- Source images: **9660**
- Kept as eval-primary: **4452**
- Dropped: **5208**
- Extra train augs (train groups only, after advance): **3386**

## Drop / keep counts

- `visual_duplicate`: 5040
- `kept`: 4452
- `blank_black`: 122
- `mosaic_destroyed`: 43
- `blank_white`: 2
- `exact_duplicate`: 1

## Pixel normalization (letterboxed train, including extra augs)

See `norm_stats.json` (refit by `run_advance_data.py`).

- mean RGB (0–1): `[0.4785, 0.4698, 0.456]`
- std RGB (0–1): `[0.2746, 0.2689, 0.2723]`
- On disk JPEGs stay 0–255. Training does `ToTensor` (0–1) then `Normalize(mean, std)`.

## Visual duplicates

Near-duplicates (Roboflow augs + dHash) share `group_id`. After dropping blanks, **one** image per group is kept for metrics. Visual copies of **train** groups may return as extra augs (`eval_primary=False`).
