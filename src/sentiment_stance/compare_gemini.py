"""Bandingkan model lokal (notebook 04/05) dengan Gemini Flash via API pada 500 dokumen anotasi (TK-3, Person 3).

    python src/sentiment_stance/compare_gemini.py

Model lokal: sentimen = mdhugol IndoBERT (terpilih di dev), stance = IndoBERTweet fine-tune (prediksi OOF 5-fold).
Keluaran (agregat saja, tanpa teks/doc_id): outputs/tables/llm_vs_local_*.csv
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, f1_score

from analysis import argmax_label, sentiment_scores
from common import PRIVATE, SEED, SENT, STANCE, TABLES
from evaluate import bootstrap_macro_f1, confusion, load_gold, metrics_table

g = load_gold()
gem = pd.read_csv(PRIVATE / "gemini_labels.csv", dtype={"doc_id": str})
sent = sentiment_scores("mdhugol_bert")
sent["sentiment_local"] = argmax_label(sent, SENT)[0]
oof = pd.read_csv(PRIVATE / "oof_stance_indobertweet.csv", dtype={"doc_id": str})
oof["stance_local"] = argmax_label(oof, STANCE)[0]
d = (g.merge(gem[["doc_id", "sentiment_gemini", "stance_gemini"]], on="doc_id", validate="1:1")
      .merge(sent[["doc_id", "sentiment_local"]], on="doc_id", how="left")
      .merge(oof[["doc_id", "stance_local"]], on="doc_id", how="left"))
assert len(d) == 500 and d[["sentiment_local", "stance_local"]].notna().all().all()

TASKS = {"sentimen": ("sentiment", SENT), "stance": ("stance", STANCE)}


def paired_boot_diff(y, a, b, classes, n=2000):
    """Bootstrap berpasangan: selisih macro-F1 (Gemini - lokal) dan proporsi resampel di mana Gemini lebih baik."""
    rng = np.random.default_rng(SEED)
    y, a, b = map(np.asarray, (y, a, b))
    diffs = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        diffs.append(f1_score(y[i], b[i], labels=classes, average="macro", zero_division=0)
                     - f1_score(y[i], a[i], labels=classes, average="macro", zero_division=0))
    diffs = np.array(diffs)
    return np.percentile(diffs, [2.5, 97.5]).round(3), round(float((diffs > 0).mean()), 3)


summary, per_class, per_strata, props, cms = [], [], [], [], []
for task, (col, classes) in TASKS.items():
    for split in ["dev", "test"]:
        t = d[d.split == split]
        y = t[f"{col}_gold"]
        for src in ["local", "gemini"]:
            p = t[f"{col}_{src}"]
            mt = metrics_table(y, p, classes)
            mw = metrics_table(y, p, classes, weight=t.w_incl)
            ci = bootstrap_macro_f1(y, p, classes)
            summary.append({"tugas": task, "split": split, "sumber": src, "n": len(t),
                            "macro_f1": mt.set_index("kelas").f1["macro_avg"], "ci_low": ci[0], "ci_high": ci[1],
                            "accuracy": mt.set_index("kelas").f1["accuracy"],
                            "macro_f1_tertimbang_populasi": mw.set_index("kelas").f1["macro_avg"]})
            if split == "test":
                per_class.append(mt[mt.kelas.isin(classes)].assign(tugas=task, sumber=src))
                for grp, tg in t.groupby("group"):
                    per_strata.append({"tugas": task, "sumber": src, "group": grp, "n": len(tg),
                                       "macro_f1": round(f1_score(tg[f"{col}_gold"], tg[f"{col}_{src}"],
                                                                  labels=classes, average="macro",
                                                                  zero_division=0), 3)})
                cms.append(confusion(y, p, classes).reset_index().assign(tugas=task, sumber=src))
        if split == "test":
            lo_hi, p_better = paired_boot_diff(y, t[f"{col}_local"], t[f"{col}_gemini"], classes)
            summary.append({"tugas": task, "split": "test", "sumber": "selisih gemini-lokal",
                            "ci_low": lo_hi[0], "ci_high": lo_hi[1], "p_gemini_lebih_baik": p_better})
    # kesepakatan lokal vs gemini, dan proporsi kelas tertimbang populasi (semua 500)
    summary.append({"tugas": task, "split": "semua", "sumber": "kappa lokal vs gemini", "n": len(d),
                    "accuracy": round((d[f"{col}_local"] == d[f"{col}_gemini"]).mean(), 3),
                    "macro_f1": round(cohen_kappa_score(d[f"{col}_local"], d[f"{col}_gemini"]), 3)})
    for grp, tg in d.groupby("group"):
        for src in ["gold", "local", "gemini"]:
            w = tg.w_incl
            for c in classes:
                props.append({"tugas": task, "group": grp, "sumber": src, "kelas": c,
                              "pct_tertimbang": round(100 * np.average(tg[f"{col}_{src}"] == c, weights=w), 1)})

S = pd.DataFrame(summary).round(3)
S.to_csv(TABLES / "llm_vs_local_summary.csv", index=False)
pd.concat(per_class).to_csv(TABLES / "llm_vs_local_per_class_test.csv", index=False)
pd.DataFrame(per_strata).to_csv(TABLES / "llm_vs_local_per_strata_test.csv", index=False)
P = pd.DataFrame(props).pivot_table(index=["tugas", "group", "kelas"], columns="sumber",
                                     values="pct_tertimbang").reset_index()[["tugas", "group", "kelas", "gold",
                                                                              "local", "gemini"]]
P.to_csv(TABLES / "llm_vs_local_proporsi.csv", index=False)
pd.concat(cms).to_csv(TABLES / "llm_vs_local_confusion_test.csv", index=False)

pd.set_option("display.width", 200)
print(S.to_string())
print(pd.concat(per_class).to_string())
print(pd.DataFrame(per_strata).pivot_table(index=["tugas", "group"], columns="sumber", values="macro_f1"))
print(P.to_string())
print(pd.concat(cms).to_string())
gem = pd.read_csv(PRIVATE / "gemini_labels.csv").drop_duplicates("sec_batch")
print("token in/out total:", gem.tok_in_batch.sum(), gem.tok_out_batch.sum())
