"""Metrik evaluasi topik dan prevalensi per kelompok."""
import numpy as np
import pandas as pd


def topic_diversity(topics: list[list[str]], topk: int) -> float:
    tops = [t[:topk] for t in topics if t]
    if not tops:
        return float("nan")
    return len({w for t in tops for w in t}) / (len(tops) * topk)


def coherence(topics: list[list[str]], texts: list[list[str]], measure: str, topn: int) -> float:
    """Coherence gensim; bigram & kata di luar kamus dibuang dulu, topik < 2 kata dilewati."""
    from gensim.corpora import Dictionary
    from gensim.models.coherencemodel import CoherenceModel

    dic = Dictionary(texts)
    clean = []
    for t in topics:
        words = [w for w in t if " " not in w and w in dic.token2id][:topn]
        if len(words) >= 2:
            clean.append(words)
    if not clean:
        return float("nan")
    cm = CoherenceModel(topics=clean, texts=texts, dictionary=dic, coherence=measure, processes=1)
    return float(cm.get_coherence())


def video_weights(df: pd.DataFrame) -> pd.Series:
    n = df.groupby("video_id")["video_id"].transform("size")
    return (1.0 / n).where(df.platform == "youtube")


def prevalence(df: pd.DataFrame, group_cols: list[str], topic_col: str = "topic",
               weight_col: str | None = None) -> pd.DataFrame:
    """Proporsi topik per kelompok (format panjang, grid lengkap, 0 untuk kombinasi kosong)."""
    w = df[weight_col] if weight_col else pd.Series(1.0, index=df.index)
    d = df.assign(_w=w.fillna(0.0))
    agg = d.groupby(group_cols + [topic_col]).agg(n=("_w", "size"), _ws=("_w", "sum"))
    groups = d[group_cols].drop_duplicates().itertuples(index=False, name=None)
    topics = sorted(d[topic_col].unique())
    full = pd.MultiIndex.from_tuples([(*g, t) for g in groups for t in topics], names=group_cols + [topic_col])
    agg = agg.reindex(full, fill_value=0)
    tot = agg.groupby(level=group_cols)["_ws"].transform("sum")
    agg["share"] = (agg["_ws"] / tot.replace(0, np.nan)).fillna(0.0)
    return agg.drop(columns="_ws").reset_index().astype({"n": int})


def shared_dominant(prev: pd.DataFrame, by: list[str], shared_min: float, dominant_pp: float,
                    dominant_ratio: float, topic_col: str = "topic") -> pd.DataFrame:
    wide = prev.pivot_table(index=by + [topic_col], columns="kasus", values="share", fill_value=0.0)
    out = pd.DataFrame({"share_karo": wide.get("karo", 0.0), "share_sukoharjo": wide.get("sukoharjo", 0.0)})
    out["diff_pp"] = out.share_karo - out.share_sukoharjo
    hi = out[["share_karo", "share_sukoharjo"]].max(axis=1)
    lo = out[["share_karo", "share_sukoharjo"]].min(axis=1)
    out["ratio"] = np.where(lo > 0, hi / lo.where(lo > 0, 1), np.where(hi > 0, np.inf, 1.0))
    dominant = (out.diff_pp.abs() >= dominant_pp) & (out.ratio >= dominant_ratio)
    shared = (out.share_karo >= shared_min) & (out.share_sukoharjo >= shared_min)
    out["status"] = np.select(
        [dominant & (out.diff_pp > 0), dominant & (out.diff_pp < 0), shared],
        ["dominan_karo", "dominan_sukoharjo", "bersama"], default="lainnya")
    return out.reset_index()


def assignment_ari(a, b) -> float:
    from sklearn.metrics import adjusted_rand_score
    return float(adjusted_rand_score(a, b))
