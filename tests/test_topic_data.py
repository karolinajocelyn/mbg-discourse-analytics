import pandas as pd

from topic_modeling.data import fit_sample_mask, location_flags


def _df():
    rows = ([("youtube", "karo", "S1")] * 60 + [("youtube", "karo", "S2")] * 40
            + [("x", "karo", "S1")] * 7 + [("youtube", "sukoharjo", "S1")] * 5)
    d = pd.DataFrame(rows, columns=["platform", "kasus", "segmen"])
    d["doc_id"] = [f"d{i}" for i in range(len(d))]
    return d


def test_fit_sample_mask_sizes_and_strata():
    d = _df()
    m = fit_sample_mask(d, 10, "segmen", 42)
    ytk = (d.platform == "youtube") & (d.kasus == "karo")
    assert m[ytk].sum() == 10
    assert d[m & ytk].segmen.value_counts().to_dict() == {"S1": 6, "S2": 4}
    assert m[~ytk].all()


def test_fit_sample_mask_deterministic():
    d = _df()
    assert fit_sample_mask(d, 10, "segmen", 42).equals(fit_sample_mask(d, 10, "segmen", 42))


def test_location_flags():
    d = pd.DataFrame({"topic": [0] * 10 + [1] * 10,
                      "kasus": ["karo"] * 10 + ["karo"] * 5 + ["sukoharjo"] * 5,
                      "text_clean": ["Berastagi lagi"] * 6 + ["anak sakit"] * 4 + ["x"] * 10})
    f = location_flags(d, "topic", "text_clean", ["berastagi"], 0.9, 0.5).set_index("topic")
    assert bool(f.loc[0, "flagged"]) and f.loc[0, "location_share"] == 0.6
    assert not bool(f.loc[1, "flagged"])


def test_location_flags_whole_word_only():
    d = pd.DataFrame({"topic": [0, 0], "kasus": ["karo", "karo"], "text_clean": ["karosel", "Karo!"]})
    f = location_flags(d, "topic", "text_clean", ["karo"], 0.9, 0.5)
    assert f.loc[0, "location_share"] == 0.5
