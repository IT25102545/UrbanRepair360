from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def load_config() -> dict:
    path = project_root() / "configs" / "project.yaml"
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def artifacts_dir() -> Path:
    d = project_root() / load_config()["paths"]["artifacts_dir"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def reports_dir() -> Path:
    d = project_root() / load_config()["paths"]["reports_dir"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def data_dir() -> Path:
    return project_root() / load_config()["paths"]["data_dir"]


def processed_dir() -> Path:
    d = project_root() / load_config()["paths"]["processed_dir"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def official_split_path() -> Path:
    return artifacts_dir() / "splits" / "split_manifest.csv"


def decisions_path() -> Path:
    return artifacts_dir() / "preprocess" / "image_decisions.csv"
