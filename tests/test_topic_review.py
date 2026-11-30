import pandas as pd
import pytest

from topic_modeling.review import (REVIEW_COLUMNS, apply_merges, label_rate, load_review, make_review_table,
                                   public_topic_info)


def _rev(**over):
    r = make_review_table("bertopic", {0: ["a"], 1: ["b"]}, {0: 5, 1: 3}, {0: ["t"], 1: ["u"]})
    r["label_final"] = ["Kondisi korban", "Anggaran"]
    r["nilai_final"] = ["jelas", "samar"]
    for k, v in over.items():
        r[k] = v
    return r


def test_make_review_table_columns():
    r = make_review_table("lda", {0: ["a", "b"]}, {0: 2}, {0: ["x", "y"]})
    assert list(r.columns) == REVIEW_COLUMNS
    assert r.loc[0, "keywords"] == "a, b" and r.loc[0, "contoh"] == "x ||| y"


def test_load_review_rejects_blank_and_invalid(tmp_path):
    p = tmp_path / "r.csv"
    _rev(label_final=["Kondisi korban", ""]).to_csv(p, index=False)
    with pytest.raises(ValueError, match="bertopic.*1"):
        load_review(p)
    _rev(nilai_final=["jelas", "Jelas!"]).to_csv(p, index=False)
    with pytest.raises(ValueError, match="1"):
        load_review(p)


def test_load_review_filters_model(tmp_path):
    p = tmp_path / "r.csv"
    both = pd.concat([_rev(), _rev(model="lda", label_final=["", ""])])
    both.to_csv(p, index=False)
    assert len(load_review(p, "bertopic")) == 2
    with pytest.raises(ValueError, match="lda"):
        load_review(p)


def test_label_rate_and_merges(tmp_path):
    p = tmp_path / "r.csv"
    _rev(merge_ke=[None, 0]).to_csv(p, index=False)
    r = load_review(p)
    assert label_rate(r) == 0.5
    assert apply_merges(pd.Series([0, 1, -1]), r).tolist() == [0, 0, -1]
    assert "contoh" not in public_topic_info(r).columns


def test_apply_merges_resolves_chain():
    r = pd.DataFrame({"topic": [0, 1, 2], "merge_ke": pd.array([pd.NA, 0, 1], dtype="Int64")})
    assert apply_merges(pd.Series([2, 1, 0]), r).tolist() == [0, 0, 0]


def test_load_review_rejects_review_from_another_model_run(tmp_path):
    p = tmp_path / "r.csv"
    _rev().to_csv(p, index=False)
    assert len(load_review(p, "bertopic", current_counts={0: 5, 1: 3})) == 2
    with pytest.raises(ValueError, match="2"):             # topik baru 2 tidak ada di review
        load_review(p, "bertopic", current_counts={0: 5, 1: 3, 2: 4})
    with pytest.raises(ValueError, match="1"):             # ukuran topik 1 berbeda -> review milik run lain
        load_review(p, "bertopic", current_counts={0: 5, 1: 9})


def test_load_review_rejects_invalid_merge_target(tmp_path):
    p = tmp_path / "r.csv"
    _rev(merge_ke=["6a", None]).to_csv(p, index=False)
    with pytest.raises(ValueError, match="merge_ke"):
        load_review(p, "bertopic")
    _rev(merge_ke=[99, None]).to_csv(p, index=False)
    with pytest.raises(ValueError, match="merge_ke"):
        load_review(p, "bertopic")


def test_load_review_rejects_unknown_model_name(tmp_path):
    p = tmp_path / "r.csv"
    _rev().to_csv(p, index=False)
    with pytest.raises(ValueError, match="bertopik"):
        load_review(p, "bertopik")
