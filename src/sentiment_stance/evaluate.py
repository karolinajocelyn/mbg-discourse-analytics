"""Evaluasi model terhadap label anotasi: metrik per kelas, macro-F1, bootstrap CI, confusion matrix, kappa."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix, f1_score, precision_recall_fscore_support

from common import PRIVATE, SEED


def load_gold():
    """Gabungkan sampel + label anotasi utama (+ annotator kedua bila ada)."""
    s = pd.read_csv(PRIVATE / "annotation_sample.csv", dtype={"doc_id": str})
    g = pd.read_csv(PRIVATE / "annotation_labels.csv", dtype={"doc_id": str})
    s = s.merge(g, on="doc_id", how="left", validate="1:1")
    a2_path = PRIVATE / "annotator2_sheet_filled.xlsx"
    if a2_path.exists():
        a2 = pd.read_excel(a2_path, sheet_name="anotasi", dtype={"doc_id": str})
        a2 = a2[["doc_id", "sentiment_gold", "stance_gold"]].rename(
            columns={"sentiment_gold": "sentiment_a2", "stance_gold": "stance_a2"})
        for c in ["sentiment_a2", "stance_a2"]:
            a2[c] = a2[c].astype(str).str.strip().str.lower().replace({"nan": np.nan, "": np.nan})
        s = s.merge(a2, on="doc_id", how="left")
    return s


def metrics_table(y_true, y_pred, classes, weight=None):
    p, r, f, n = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0,
                                                 sample_weight=weight)
    out = pd.DataFrame({"kelas": classes, "precision": p, "recall": r, "f1": f,
                        "support": [int((np.asarray(y_true) == c).sum()) for c in classes]})
    macro = f1_score(y_true, y_pred, labels=classes, average="macro", zero_division=0, sample_weight=weight)
    acc = float(np.average(np.asarray(y_true) == np.asarray(y_pred), weights=weight))
    out = pd.concat([out, pd.DataFrame([{"kelas": "macro_avg", "precision": out.precision.mean(),
                                          "recall": out.recall.mean(), "f1": macro, "support": len(y_true)},
                                         {"kelas": "accuracy", "f1": acc, "support": len(y_true)}])])
    return out.round(3)


def bootstrap_macro_f1(y_true, y_pred, classes, n_boot=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    vals = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y_true), len(y_true))
        vals.append(f1_score(y_true[i], y_pred[i], labels=classes, average="macro", zero_division=0))
    return np.percentile(vals, [2.5, 97.5]).round(3)


def confusion(y_true, y_pred, classes):
    cm = confusion_matrix(y_true, y_pred, labels=classes)
    return pd.DataFrame(cm, index=pd.Index(classes, name="gold"), columns=pd.Index(classes, name="prediksi"))


def kappa_table(df, pairs):
    rows = []
    for task, a, b, classes in pairs:
        d = df.dropna(subset=[a, b])
        if len(d) == 0:
            continue
        rows.append({"tugas": task, "n": len(d), "agreement_%": round(100 * (d[a] == d[b]).mean(), 1),
                     "cohen_kappa": round(cohen_kappa_score(d[a], d[b], labels=classes), 3)})
    out = pd.DataFrame(rows)
    if len(out):
        out["interpretasi"] = pd.cut(out.cohen_kappa, [-1, 0, .2, .4, .6, .8, 1.01],
                                     labels=["poor", "slight", "fair", "moderate", "substantial", "almost perfect"])
    return out


def plot_confusion(ax, cm, title, labels=None):
    import matplotlib.pyplot as plt
    m = cm.values
    norm = m / m.sum(axis=1, keepdims=True).clip(min=1)
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    labels = labels or list(cm.index)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Prediksi model")
    ax.set_ylabel("Label anotasi")
    ax.grid(False)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            ax.text(j, i, f"{m[i, j]}\n({100 * norm[i, j]:.0f}%)", ha="center", va="center", fontsize=8,
                    color="white" if norm[i, j] > 0.55 else "#191919")
    ax.set_title(title)
    plt.setp(ax.spines.values(), visible=False)
