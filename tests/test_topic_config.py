import pytest

from conftest import REPO
from topic_modeling.config import load_topic_config


def test_load_topic_config_reads_repo_file():
    cfg = load_topic_config(REPO / "config/topic_modeling.yaml")
    assert cfg["seed"] == 42 and cfg["fit_sample"]["yt_karo_n"] == 3000
    assert cfg["hdbscan"]["min_cluster_size"] == 80 and cfg["hdbscan"]["min_samples"] == 5
    assert cfg["hdbscan"]["cluster_selection_method"] == "leaf"
    assert cfg["vectorizer"]["min_df"] == 1


def test_load_topic_config_missing_key(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("seed: 42\n")
    with pytest.raises(ValueError, match="umap"):
        load_topic_config(p)
