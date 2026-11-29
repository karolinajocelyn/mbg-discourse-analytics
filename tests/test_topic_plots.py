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
