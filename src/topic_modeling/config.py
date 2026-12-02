"""Muat config topic modeling (config/topic_modeling.yaml)."""
from pathlib import Path

import yaml

REQUIRED_KEYS = ["seed", "data", "fit_sample", "embedding", "umap", "hdbscan", "vectorizer", "extra_stopwords",
                 "location_terms", "outliers", "lda", "evaluation", "sensitivity", "comparison", "anti_goal", "paths"]


def load_topic_config(path: str | Path = "config/topic_modeling.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    missing = [k for k in REQUIRED_KEYS if k not in cfg]
    if missing:
        raise ValueError(f"config topic modeling kurang kunci: {', '.join(missing)}")
    return cfg
