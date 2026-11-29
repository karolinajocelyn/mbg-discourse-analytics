import pandas as pd
import pytest

from topic_modeling.metrics import (assignment_ari, coherence, prevalence, shared_dominant, topic_diversity,
                                    video_weights)


def test_topic_diversity():
    assert topic_diversity([["a", "b"], ["b", "c"]], topk=2) == 0.75


def test_coherence_drops_unknown_and_bigrams():
    texts = [["racun", "anak"], ["racun", "sekolah"], ["anak", "sekolah"]] * 5
    v = coherence([["racun", "anak", "zzz", "racun anak"]], texts, "c_npmi", topn=10)
    assert -1.0 <= v <= 1.0


def test_prevalence_fills_missing_topics_with_zero():
    d = pd.DataFrame({"kasus": ["karo", "karo", "sukoharjo"], "topic": [0, 1, 0]})
    p = prevalence(d, ["kasus"]).set_index(["kasus", "topic"])
    assert p.loc[("sukoharjo", 1), "share"] == 0 and p.loc[("karo", 0), "share"] == 0.5


def test_prevalence_weighted():
    d = pd.DataFrame({"g": ["a"] * 3, "topic": [0, 0, 1], "w": [0.25, 0.25, 1.0]})
    assert prevalence(d, ["g"], weight_col="w").set_index("topic").loc[1, "share"] == pytest.approx(2 / 3)


def test_video_weights_recomputed_on_subset():
    d = pd.DataFrame({"platform": ["youtube"] * 3 + ["x"], "video_id": ["v1", "v1", "v2", None]})
    w = video_weights(d.iloc[[0, 2, 3]])
    assert list(w.iloc[:2]) == [1.0, 1.0] and pd.isna(w.iloc[2])


def test_shared_dominant_status():
    prev = pd.DataFrame({"platform": ["x"] * 4, "kasus": ["karo", "sukoharjo"] * 2, "topic": [0, 0, 1, 1],
                         "n": [1] * 4, "share": [0.10, 0.09, 0.20, 0.02]})
    s = shared_dominant(prev, ["platform"], 0.03, 0.05, 2.0).set_index("topic")
    assert s.loc[0, "status"] == "bersama" and s.loc[1, "status"] == "dominan_karo"


def test_shared_dominant_zero_denominator_is_inf():
    prev = pd.DataFrame({"platform": ["x"] * 2, "kasus": ["karo", "sukoharjo"], "topic": [0, 0],
                         "n": [1, 0], "share": [0.0, 0.10]})
    s = shared_dominant(prev, ["platform"], 0.03, 0.05, 2.0).iloc[0]
    assert s["ratio"] == float("inf") and s["status"] == "dominan_sukoharjo"


def test_assignment_ari_identical():
    assert assignment_ari([0, 0, 1], [1, 1, 0]) == 1.0
