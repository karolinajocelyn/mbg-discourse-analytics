import numpy as np

from conftest import REPO
from topic_modeling.bertopic_model import build_bertopic, embed_corpus
from topic_modeling.config import load_topic_config


class FakeEnc:
    def __init__(self):
        self.calls = 0

    def encode(self, texts, batch_size=64, show_progress_bar=False):
        self.calls += 1
        return np.ones((len(texts), 4), dtype="float32")


def test_embed_cache_hit(tmp_path):
    enc = FakeEnc()
    p = tmp_path / "e.npz"
    embed_corpus(["a", "b"], ["d1", "d2"], "m", p, encoder=enc)
    embed_corpus(["a", "b"], ["d1", "d2"], "m", p, encoder=enc)
    assert enc.calls == 1


def test_embed_cache_recomputes_when_doc_ids_change(tmp_path):
    enc = FakeEnc()
    p = tmp_path / "e.npz"
    embed_corpus(["a", "b"], ["d1", "d2"], "m", p, encoder=enc)
    e = embed_corpus(["a", "b", "c"], ["d1", "d2", "d3"], "m", p, encoder=enc)
    assert enc.calls == 2 and e.shape == (3, 4)


def test_build_bertopic_overrides():
    cfg = load_topic_config(REPO / "config/topic_modeling.yaml")
    m = build_bertopic(cfg, n_neighbors=5, min_cluster_size=15)
    assert m.umap_model.n_neighbors == 5 and m.hdbscan_model.min_cluster_size == 15
    assert "mbg" in m.vectorizer_model.stop_words


def test_build_bertopic_uses_min_samples_from_config():
    cfg = load_topic_config(REPO / "config/topic_modeling.yaml")
    cfg["hdbscan"]["min_samples"] = 7
    assert build_bertopic(cfg).hdbscan_model.min_samples == 7


def test_embed_cache_recomputes_when_texts_change(tmp_path):
    enc = FakeEnc()
    p = tmp_path / "e.npz"
    embed_corpus(["a", "b"], ["d1", "d2"], "m", p, encoder=enc)
    embed_corpus(["a", "B"], ["d1", "d2"], "m", p, encoder=enc)
    assert enc.calls == 2


def test_embed_cache_recomputes_when_model_changes(tmp_path):
    enc = FakeEnc()
    p = tmp_path / "e.npz"
    embed_corpus(["a", "b"], ["d1", "d2"], "m1", p, encoder=enc)
    embed_corpus(["a", "b"], ["d1", "d2"], "m2", p, encoder=enc)
    assert enc.calls == 2
