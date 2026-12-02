"""Visualisasi topic modeling. Semua fungsi menyimpan PNG 200 dpi ke `path` dan mengembalikan path-nya."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

STATUS_COLORS = {"bersama": "#4C72B0", "dominan_karo": "#DD8452", "dominan_sukoharjo": "#55A868",
                 "lainnya": "#B0B0B0"}
CASE_COLORS = {"karo": "#DD8452", "sukoharjo": "#55A868"}


def _save(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


def intertopic_coords(topic_embs: np.ndarray, seed: int) -> np.ndarray:
    n = len(topic_embs)
    if n < 5:
        from sklearn.decomposition import PCA
        return PCA(n_components=2, random_state=seed).fit_transform(topic_embs)
    from umap import UMAP
    return UMAP(n_neighbors=min(15, n - 1), n_components=2, metric="cosine", random_state=seed,
                init="random").fit_transform(topic_embs)


def plot_intertopic(coords, sizes, labels, path, ids=None):
    """Gelembung diberi nomor topik (`ids`; default 1..n) karena label panjang saling tumpang tindih; daftar
    nomor → label di sisi kanan."""
    ids = list(ids) if ids is not None else list(range(1, len(labels) + 1))
    fig, ax = plt.subplots(figsize=(13, 7))
    fig.subplots_adjust(right=0.62)
    s = np.asarray(sizes, dtype=float)
    ax.scatter(coords[:, 0], coords[:, 1], s=40 + 2000 * s / s.max(), alpha=0.45, color="#4C72B0",
               edgecolor="white")
    for i, (x, y) in zip(ids, coords):
        ax.annotate(str(i), (x, y), fontsize=8, ha="center", va="center", fontweight="bold")
    ax.set_title("Peta jarak antartopik (ukuran = jumlah dokumen)")
    ax.set_xticks([]), ax.set_yticks([])
    fig.text(0.64, 0.88, "\n".join(f"{i}. {lab}" for i, lab in zip(ids, labels)), fontsize=8, va="top",
             linespacing=1.5)
    return _save(fig, path)


def plot_keywords(words: dict[int, list[tuple[str, float]]], labels: dict[int, str], path, topn=8):
    topics = list(words)
    ncol = 4
    nrow = int(np.ceil(len(topics) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4 * ncol, 2.6 * nrow), squeeze=False)
    for ax, t in zip(axes.flat, topics):
        w = words[t][:topn][::-1]
        ax.barh([x for x, _ in w], [v for _, v in w], color="#4C72B0")
        ax.set_title(labels.get(t, str(t)), fontsize=9)
        ax.tick_params(labelsize=8)
    for ax in list(axes.flat)[len(topics):]:
        ax.axis("off")
    fig.suptitle("Kata kunci teratas per topik (bobot c-TF-IDF)")
    fig.tight_layout()
    return _save(fig, path)


def plot_prevalence_heatmap(prev, row, cols, path):
    wide = prev.pivot_table(index=row, columns=cols, values="share", fill_value=0.0)
    fig, ax = plt.subplots(figsize=(2 + 1.4 * wide.shape[1], 1 + 0.45 * wide.shape[0]))
    im = ax.imshow(wide.values, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(wide.shape[1]))
    ax.set_xticklabels([" / ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in wide.columns],
                       rotation=30, ha="right")
    ax.set_yticks(range(wide.shape[0]))
    ax.set_yticklabels(wide.index)
    vmax = wide.values.max() or 1
    for i in range(wide.shape[0]):
        for j in range(wide.shape[1]):
            v = wide.values[i, j]
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=8,
                    color="white" if v > 0.6 * vmax else "black")
    fig.colorbar(im, ax=ax, label="Proporsi dokumen")
    ax.set_title("Proporsi topik per kelompok")
    return _save(fig, path)


def plot_shared_dominant(sd, labels, path):
    platforms = list(sd.platform.unique())
    fig, axes = plt.subplots(1, len(platforms), figsize=(9 * len(platforms), 0.5 * sd.topic.nunique() + 2),
                             squeeze=False, gridspec_kw={"wspace": 0.9})
    for ax, p in zip(axes[0], platforms):
        d = sd[sd.platform == p].sort_values("share_karo")
        y = np.arange(len(d))
        ax.barh(y - 0.2, d.share_karo, 0.4, color=CASE_COLORS["karo"], label="Karo")
        ax.barh(y + 0.2, d.share_sukoharjo, 0.4, color=CASE_COLORS["sukoharjo"], label="Sukoharjo")
        ax.set_yticks(y)
        ax.set_yticklabels([labels.get(t, str(t)) for t in d.topic], fontsize=8)
        for yy, st in zip(y, d.status):
            ax.get_yticklabels()[yy].set_color(STATUS_COLORS[st] if st != "lainnya" else "black")
        ax.set_title(f"{p}: Karo vs Sukoharjo")
        ax.set_xlabel("Proporsi dokumen")
        ax.legend(loc="lower right")
    fig.text(0.5, -0.02, "Warna label: biru = bersama, oranye = dominan Karo, hijau = dominan Sukoharjo",
             ha="center", fontsize=8)
    return _save(fig, path)


def plot_trends(prev_karo_seg, path, thin: set):
    platforms = list(prev_karo_seg.platform.unique())
    fig, axes = plt.subplots(1, len(platforms), figsize=(7 * len(platforms), 5), squeeze=False, sharey=True)
    for ax, p in zip(axes[0], platforms):
        d = prev_karo_seg[prev_karo_seg.platform == p]
        for lab, g in d.groupby("label"):
            g = g.sort_values("segmen")
            line, = ax.plot(g.segmen, g.share, marker="o", label=lab)
            hollow = g[[(p, s) in thin for s in g.segmen]]
            ax.scatter(hollow.segmen, hollow.share, s=60, facecolor="white", edgecolor=line.get_color(), zorder=3)
        ax.set_title(f"Karo, {p}")
        ax.set_xlabel("Segmen (9 hari)")
        ax.set_ylabel("Proporsi dokumen")
    axes[0][-1].legend(fontsize=7, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.text(0.5, -0.02, "Titik berongga: segmen dengan n < 30 dokumen", ha="center", fontsize=8)
    return _save(fig, path)


def plot_before_after(prev_ba, path):
    platforms = list(prev_ba.platform.unique())
    fig, axes = plt.subplots(1, len(platforms), figsize=(7 * len(platforms), 0.45 * prev_ba.label.nunique() + 2),
                             squeeze=False)
    for ax, p in zip(axes[0], platforms):
        w = prev_ba[prev_ba.platform == p].pivot_table(index="label", columns="after_health_report",
                                                      values="share", fill_value=0.0)
        w = w.sort_values(w.columns[-1])
        y = np.arange(len(w))
        ax.barh(y - 0.2, w.get(False, 0), 0.4, color="#8DA0CB", label="Sebelum 8 Sep")
        ax.barh(y + 0.2, w.get(True, 0), 0.4, color="#E78AC3", label="Sesudah 8 Sep")
        ax.set_yticks(y)
        ax.set_yticklabels(w.index, fontsize=8)
        ax.set_title(f"Karo, {p}")
        ax.set_xlabel("Proporsi dokumen")
        ax.legend(loc="lower right")
    return _save(fig, path)


def plot_model_comparison(cmp, path):
    metrics = [("c_v", "Coherence c_v"), ("c_npmi", "Coherence NPMI"), ("diversity", "Topic diversity"),
               ("pct_jelas", "% topik bisa dilabeli jelas")]
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.2))
    for ax, (col, title) in zip(axes, metrics):
        vals = cmp[col].astype(float)
        ax.bar(cmp.model, vals.fillna(0), color=["#4C72B0", "#DD8452", "#C44E52"][:len(cmp)])
        for i, v in enumerate(vals):
            ax.text(i, (0 if pd.isna(v) else v), "n/a" if pd.isna(v) else f"{v:.2f}", ha="center", va="bottom",
                    fontsize=8)
        ax.set_title(title, fontsize=9)
        ax.tick_params(axis="x", labelsize=8, rotation=20)
    fig.suptitle("BERTopic vs LDA")
    fig.tight_layout()
    return _save(fig, path)
