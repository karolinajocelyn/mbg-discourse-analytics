"""Konstanta, pemuatan data, dan helper statistik bersama untuk analisis sentimen & stance (TK-3, Person 3).

Semua path relatif terhadap root repo. Data dibaca dari `processed/latest/` (atau `$ANMEDSOS_PROCESSED`);
file yang memuat teks atau doc_id hanya ditulis ke `outputs/private/` (tidak di-commit).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

PROCESSED = Path(os.environ.get("ANMEDSOS_PROCESSED", REPO / "processed" / "latest"))
OUT = REPO / "outputs"
TABLES, FIGS = OUT / "tables", OUT / "figures"
PUBLIC = OUT / "sentiment_stance"                 # pedoman, log sampling (tanpa teks / doc_id)
PRIVATE = OUT / "private" / "sentiment_stance"    # sampel anotasi, label, prediksi per doc_id
for _d in (TABLES, FIGS, PUBLIC, PRIVATE):
    _d.mkdir(parents=True, exist_ok=True)

SEED = 20261201
CASES = ["sukoharjo", "karo"]
PLATFORMS = ["x", "youtube"]
SEGS = ["S1", "S2", "S3", "S4", "S5"]
SENT = ["negative", "neutral", "positive"]
STANCE = ["oppose", "neutral", "support"]
GROUPS = [f"{k}_{p}" for k in CASES for p in PLATFORMS]
LABEL = {"x": "X", "youtube": "YouTube", "sukoharjo": "Sukoharjo", "karo": "Karo",
         "negative": "Negatif", "neutral": "Netral", "positive": "Positif",
         "oppose": "Menolak", "support": "Mendukung"}
THIN = 30   # sel < 30 dokumen ditandai tipis

# Hash akun bot AI di X (temuan Person 4). Hash akun tidak di-commit: disimpan di outputs/private/sentiment_stance/bot_authors.txt
_BOT_FILE = PRIVATE / "bot_authors.txt"
BOT_AUTHORS = _BOT_FILE.read_text().split() if _BOT_FILE.exists() else []

# Kampanye terkoordinasi X Karo 17 Agustus 2026: daftar doc_id dari Person 4
CAMPAIGN_IDS_CSV = TABLES / "framing_coordinated_campaign_ids.csv"
TOPICS_CSV = Path(os.environ.get("P2_TOPIC_CSV", OUT / "private" / "topic_assignments.csv"))

COLS = ["doc_id", "platform", "kasus", "doc_type", "video_id", "author_hash", "date_wib", "day", "segmen",
        "phase", "after_health_report", "text_clean", "parent_text_clean", "quoted_text_clean",
        "context_required", "context_available", "video_thread_capped", "kw_hentikan", "kw_lanjutkan",
        "like_count", "n_tokens", "is_slogan", "in_v_stance", "channel_type_norm"]


def load_view(name: str = "v_sentiment") -> pd.DataFrame:
    """Baca view Person 1 (`processed/latest/views/<name>.parquet`) dan tambahkan kolom bantu."""
    v = pd.read_parquet(PROCESSED / "views" / f"{name}.parquet")
    keep = [c for c in COLS if c in v.columns]
    v = v[keep].copy()
    v["group"] = v.kasus + "_" + v.platform
    v["video_thread_capped"] = v.video_thread_capped.fillna(False).astype(bool)
    return v


def stance_input(v: pd.DataFrame, max_ctx_chars: int = 400) -> pd.Series:
    """Teks masukan stance: `Membalas: <induk> | Komentar: <teks>` bila butuh konteks."""
    def one(r):
        ctx = r.parent_text_clean if isinstance(r.parent_text_clean, str) and r.parent_text_clean.strip() else None
        if ctx is None and isinstance(r.get("quoted_text_clean"), str) and r.quoted_text_clean.strip():
            ctx = r.quoted_text_clean
        if bool(r.context_required) and ctx:
            return f"Membalas: {ctx[:max_ctx_chars]} | Komentar: {r.text_clean}"
        return r.text_clean
    return v.apply(one, axis=1)


def campaign_ids() -> set:
    if CAMPAIGN_IDS_CSV.exists():
        return set(pd.read_csv(CAMPAIGN_IDS_CSV).doc_id.astype(str))
    return set()


def inauthentic_mask(v: pd.DataFrame) -> pd.Series:
    """True untuk konten tidak autentik: kampanye terkoordinasi 17 Agu 2026 + bot AI."""
    return v.doc_id.isin(campaign_ids()) | v.author_hash.isin(BOT_AUTHORS)


def load_topics(path: Path = TOPICS_CSV) -> pd.DataFrame:
    """topic_assignments.csv (Person 2); memperbaiki baris yang seluruhnya terbungkus kutip (bug simpan Excel)."""
    import csv
    import io
    t = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    bad = t[t.columns[1]].isna() & t[t.columns[0]].str.contains(",", na=False)
    if bad.any():
        fixed = pd.DataFrame([next(csv.reader(io.StringIO(s))) for s in t.loc[bad, t.columns[0]]], columns=t.columns)
        t = pd.concat([t[~bad], fixed], ignore_index=True)
    t.attrs["n_rows_repaired"] = int(bad.sum())
    t["topic"] = pd.to_numeric(t["topic"]).astype("Int64")
    return t


# ---------------------------------------------------------------- statistik
def wilson(k, n, z: float = 1.96):
    """Interval kepercayaan Wilson 95% untuk proporsi k/n (dalam persen)."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        p = k / n
        den = 1 + z ** 2 / n
        c = (p + z ** 2 / (2 * n)) / den
        h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return 100 * (c - h), 100 * (c + h)


def distribution(v: pd.DataFrame, by, col: str, classes, weight: str | None = None) -> pd.DataFrame:
    """Proporsi kelas per kelompok (long format) + penyebut eksplisit + CI Wilson + flag tipis.
    Bila `weight` diberikan (mis. video_weight), proporsi dihitung tertimbang (makro per video); CI memakai n efektif."""
    by = [by] if isinstance(by, str) else list(by)
    rows = []
    for key, g in v.groupby(by, observed=True, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        n = len(g)
        w = g[weight].astype(float) if weight else pd.Series(1.0, index=g.index)
        n_eff = w.sum() ** 2 / (w ** 2).sum() if weight else n
        for c in classes:
            share = w[g[col] == c].sum() / w.sum()
            lo, hi = wilson(share * n_eff, n_eff)
            rows.append({**dict(zip(by, key)), "kelas": c, "n_kelas": int((g[col] == c).sum()), "n": n,
                         "pct": 100 * share, "ci_lo": float(lo), "ci_hi": float(hi), "tipis": n < THIN})
    return pd.DataFrame(rows).round({"pct": 1, "ci_lo": 1, "ci_hi": 1})


def video_weight(v: pd.DataFrame) -> pd.Series:
    """1 / jumlah komentar video itu di subset (dihitung ulang per subset); NA untuk X."""
    n = v.groupby("video_id").doc_id.transform("size")
    return (1.0 / n).where(v.platform == "youtube")


def hf_revision(name: str) -> str:
    """Hash commit model Hugging Face yang ada di cache lokal (untuk reprodusibilitas)."""
    ref = Path.home() / ".cache" / "huggingface" / "hub" / f"models--{name.replace('/', '--')}" / "refs" / "main"
    return ref.read_text().strip() if ref.exists() else "unknown"
