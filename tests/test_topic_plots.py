from pathlib import Path

import numpy as np
import pandas as pd

from topic_modeling.plots import intertopic_coords, plot_model_comparison, plot_prevalence_heatmap


def test_intertopic_coords_few_topics_uses_pca():
    c = intertopic_coords(np.random.default_rng(0).normal(size=(3, 8)), 42)
    assert c.shape == (3, 2)


def test_heatmap_and_comparison_write_files(tmp_path):
    prev = pd.DataFrame({"label": ["A", "A", "B", "B"], "kasus": ["karo", "sukoharjo"] * 2,
                         "platform": ["x"] * 4, "share": [.5, .2, .5, .8]})
    assert Path(plot_prevalence_heatmap(prev, "label", ["kasus", "platform"], tmp_path / "h.png")).exists()
    cmp = pd.DataFrame({"model": ["bertopic", "lda"], "c_v": [.5, .4], "c_npmi": [.05, .01],
                        "diversity": [.8, .6], "pct_jelas": [.7, .4]})
    assert Path(plot_model_comparison(cmp, tmp_path / "m.png")).exists()


def test_intertopic_map_numbers_bubbles_and_lists_labels(tmp_path, monkeypatch):
    import topic_modeling.plots as P
    seen = {}
    monkeypatch.setattr(P, "_save", lambda fig, path: seen.setdefault("fig", fig) and path)
    coords = np.array([[0.0, 0.0], [0.1, 0.0], [5.0, 5.0]])
    P.plot_intertopic(coords, [10, 20, 30], ["Topik panjang A", "Topik B", "Topik C"], tmp_path / "i.png")
    fig = seen["fig"]
    assert [t.get_text() for t in fig.axes[0].texts] == ["1", "2", "3"]   # label panjang tidak lagi di atas gelembung
    listing = " ".join(t.get_text() for t in fig.texts)
    assert "1. Topik panjang A" in listing and "3. Topik C" in listing


def test_intertopic_map_uses_topic_ids_when_given(tmp_path, monkeypatch):
    import topic_modeling.plots as P
    seen = {}
    monkeypatch.setattr(P, "_save", lambda fig, path: seen.setdefault("fig", fig) and path)
    coords = np.array([[0.0, 0.0], [0.1, 0.0], [5.0, 5.0]])
    P.plot_intertopic(coords, [10, 20, 30], ["A", "B", "C"], tmp_path / "i.png", ids=[4, 6, 24])
    fig = seen["fig"]
    assert [t.get_text() for t in fig.axes[0].texts] == ["4", "6", "24"]
    assert "24. C" in " ".join(t.get_text() for t in fig.texts)
