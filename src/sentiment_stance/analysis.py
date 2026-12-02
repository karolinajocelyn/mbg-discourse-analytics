"""Analisis komparatif sentimen & stance (TK-3, Person 3): dipanggil dari notebook 04 dan 05.

Semua tabel yang ditulis ke outputs/tables/ berisi angka agregat saja (tanpa teks / doc_id).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import (CASES, GROUPS, LABEL, PLATFORMS, PRIVATE, SEGS, SENT, STANCE, TABLES, THIN, distribution,
                    inauthentic_mask, load_topics, load_view, video_weight)

SENT_KEYS = ["w11wo_roberta", "mdhugol_bert", "cardiff_xlmr", "indobertweet"]
STANCE_KEYS = ["mdeberta_xnli", "indobertweet"]


# ---------------------------------------------------------------- skor -> label
def sentiment_scores(key):
    return pd.read_parquet(PRIVATE / f"scores_sentiment_{key}.parquet")


def stance_scores(key):
    return pd.read_parquet(PRIVATE / f"scores_stance_{key}.parquet")


def argmax_label(df, classes):
    cols = [f"p_{c}" for c in classes]
    p = df[cols].values
    return pd.Series(np.array(classes)[p.argmax(1)], index=df.index), pd.Series(p.max(1), index=df.index)


def nli_label(df, thr, kind="ent"):
    """Zero-shot NLI: kelas dengan skor entailment tertinggi; bila keduanya < thr -> neutral."""
    o, s = df[f"{kind}_oppose"].values, df[f"{kind}_support"].values
    lab = np.where(o >= s, "oppose", "support")
    best = np.maximum(o, s)
    lab = np.where(best < thr, "neutral", lab)
    return pd.Series(lab, index=df.index), pd.Series(best, index=df.index)


# ---------------------------------------------------------------- tabel distribusi
def save(df, name):
    df.to_csv(TABLES / f"{name}.csv", index=False, encoding="utf-8")
    return df


def dist_by_case_platform(v, col, classes):
    return distribution(v, ["platform", "kasus"], col, classes)


def youtube_robustness(v, col, classes):
    """YouTube: proporsi dokumen vs makro per video vs tanpa 13 video capped (video_weight dihitung ulang)."""
    yt = v[v.platform == "youtube"].copy()
    yt["w"] = video_weight(yt)
    a = distribution(yt, "kasus", col, classes).assign(versi="dokumen")
    b = distribution(yt, "kasus", col, classes, weight="w").assign(versi="makro_per_video")
    nc = yt[~yt.video_thread_capped].copy()
    c = distribution(nc, "kasus", col, classes).assign(versi="tanpa_video_capped")
    out = pd.concat([a, b, c])
    out["n_video"] = out.kasus.map(yt.groupby("kasus").video_id.nunique())
    return out


def karo_time(v, col, classes):
    k = v[v.kasus == "karo"]
    seg = distribution(k, ["platform", "segmen"], col, classes)
    k = k.assign(periode=np.where(k.after_health_report.astype("boolean").fillna(False), "sesudah_8_sep", "sebelum_8_sep"))
    per = distribution(k, ["platform", "periode"], col, classes)
    return seg, per


def crosstab_sent_stance(v):
    rows = []
    for (kasus, plat), g in v.groupby(["kasus", "platform"]):
        ct = pd.crosstab(g.sentiment, g.stance).reindex(index=SENT, columns=STANCE, fill_value=0)
        for s in SENT:
            n_s = int(ct.loc[s].sum())
            for t in STANCE:
                rows.append({"kasus": kasus, "platform": plat, "sentimen": s, "stance": t, "n": int(ct.loc[s, t]),
                             "n_sentimen": n_s, "pct_dalam_sentimen": round(100 * ct.loc[s, t] / n_s, 1) if n_s else np.nan})
    return pd.DataFrame(rows)


def topic_triangulation(v, col, classes):
    t = load_topics()
    m = v.merge(t[["doc_id", "topic", "label"]], on="doc_id", how="inner")
    m = m[m.topic >= 0]
    out = distribution(m, ["topic"], col, classes)
    out["label_topik"] = out.topic.map(m.drop_duplicates("topic").set_index("topic").label)
    out.attrs["n_irisan"] = len(m)
    out.attrs["n_rows_repaired"] = t.attrs.get("n_rows_repaired", 0)
    return out


def sensitivity_inauthentic(v, col, classes):
    """X Karo dengan vs tanpa kampanye terkoordinasi 17 Agu 2026 + bot AI."""
    x = v[(v.platform == "x") & (v.kasus == "karo")]
    mask = inauthentic_mask(x)
    a = distribution(x, "kasus", col, classes).assign(versi="semua")
    b = distribution(x[~mask], "kasus", col, classes).assign(versi="tanpa_konten_tidak_autentik")
    out = pd.concat([a, b])
    out["n_dibuang"] = int(mask.sum())
    return out


def two_prop_test(k1, n1, k2, n2):
    """Uji dua proporsi (z, dua sisi)."""
    from statsmodels.stats.proportion import proportions_ztest
    z, p = proportions_ztest([k1, k2], [n1, n2])
    return float(z), float(p)



def gold_vs_model(v, col, classes, gold, gold_col):
    """Proporsi per kasus x platform menurut label anotasi (sampel berstrata, dibobot w_incl; CI Wilson dengan n efektif)
    dibandingkan proporsi keluaran model pada seluruh kelompok. Ini cek bias model langsung terhadap angka distribusi."""
    from common import wilson
    rows = []
    for (plat, kasus), g in v.groupby(["platform", "kasus"]):
        s = gold[(gold.platform == plat) & (gold.kasus == kasus)]
        w = s.w_incl.astype(float)
        n_eff = w.sum() ** 2 / (w ** 2).sum()
        for c in classes:
            share = w[s[gold_col] == c].sum() / w.sum()
            lo, hi = wilson(share * n_eff, n_eff)
            rows.append({"platform": plat, "kasus": kasus, "kelas": c, "n_kelompok": len(g),
                         "pct_model": round(100 * (g[col] == c).mean(), 1), "n_anotasi": len(s),
                         "pct_anotasi": round(100 * share, 1), "ci_lo": round(float(lo), 1), "ci_hi": round(float(hi), 1)})
    out = pd.DataFrame(rows)
    out["model_di_luar_ci"] = (out.pct_model < out.ci_lo) | (out.pct_model > out.ci_hi)
    return out
