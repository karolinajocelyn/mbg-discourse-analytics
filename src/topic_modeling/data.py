"""Korpus topic modeling: muat v_topic, sampel latih seimbang, cek topik 'lokasi'."""
import re
from pathlib import Path

import numpy as np
import pandas as pd


def load_v_topic(cfg: dict) -> pd.DataFrame:
    path = Path(cfg["data"]["processed_dir"]) / "views" / f"{cfg['data']['view']}.parquet"
    return pd.read_parquet(path).sort_values("doc_id").reset_index(drop=True)


def fit_sample_mask(df: pd.DataFrame, n_yt_karo: int, stratify: str, seed: int) -> pd.Series:
    """True untuk semua dokumen kecuali YT Karo; di sel itu tepat n_yt_karo dokumen, proporsional per strata."""
    ytk = (df.platform == "youtube") & (df.kasus == "karo")
    mask = pd.Series(~ytk.to_numpy(), index=df.index)
    sub = df[ytk]
    n = min(n_yt_karo, len(sub))
    sizes = sub.groupby(stratify).size()
    quota = sizes / sizes.sum() * n
    alloc = np.floor(quota).astype(int)
    rest = n - alloc.sum()
    if rest:  # largest remainder
        order = (quota - alloc).sort_values(ascending=False, kind="stable").index[:rest]
        alloc[order] += 1
    rng = np.random.default_rng(seed)
    for stratum, k in alloc.items():
        idx = sub.index[sub[stratify] == stratum].to_numpy()
        mask[rng.choice(idx, size=int(k), replace=False)] = True
    return mask


def location_flags(df: pd.DataFrame, topic_col: str, text_col: str, terms: list[str],
                   case_share: float, location_share: float) -> pd.DataFrame:
    """Per topik: komposisi kasus dan % dokumen yang memuat nama lokasi (kata utuh)."""
    pat = re.compile(r"\b(" + "|".join(map(re.escape, terms)) + r")\b", re.IGNORECASE)
    has_loc = df[text_col].fillna("").map(lambda t: bool(pat.search(t)))
    d = df.assign(_loc=has_loc)
    d = d[d[topic_col] != -1]
    rows = []
    for topic, g in d.groupby(topic_col):
        shares = g.kasus.value_counts(normalize=True)
        rows.append({"topic": topic, "n": len(g), "top_case": shares.index[0],
                     "top_case_share": float(shares.iloc[0]), "location_share": float(g._loc.mean())})
    out = pd.DataFrame(rows)
    out["flagged"] = (out.top_case_share > case_share) & (out.location_share > location_share)
    return out
