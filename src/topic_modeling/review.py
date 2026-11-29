"""Tabel review label topik: draf AI -> label final Person 2 (gerbang sebelum analisis komparatif)."""
from pathlib import Path

import pandas as pd

REVIEW_COLUMNS = ["model", "topic", "n", "keywords", "contoh", "label_draf", "kategori_draf", "nilai_draf",
                  "label_final", "kategori_final", "nilai_final", "merge_ke", "relevan_rq", "is_noise",
                  "catatan_reviewer"]
NILAI = {"jelas", "samar", "noise"}


def make_review_table(model_name: str, words: dict[int, list[str]], sizes: dict[int, int],
                      examples: dict[int, list[str]]) -> pd.DataFrame:
    rows = [{"model": model_name, "topic": t, "n": sizes.get(t, 0), "keywords": ", ".join(w[:10]),
             "contoh": " ||| ".join(examples.get(t, []))} for t, w in sorted(words.items())]
    return pd.DataFrame(rows).reindex(columns=REVIEW_COLUMNS)


def load_review(path: str | Path, model_name: str | None = None) -> pd.DataFrame:
    r = pd.read_csv(path, dtype={"label_final": "string", "nilai_final": "string"}, keep_default_na=True)
    if model_name is not None:
        r = r[r.model == model_name].reset_index(drop=True)
    blank = r.label_final.fillna("").str.strip() == ""
    bad = ~r.nilai_final.fillna("").str.strip().isin(NILAI)
    problems = r[blank | bad]
    if len(problems):
        where = "; ".join(f"{m} topik {t}" for m, t in zip(problems.model, problems.topic))
        raise ValueError(f"review belum lengkap (label_final kosong atau nilai_final bukan "
                         f"{sorted(NILAI)}): {where}")
    r["nilai_final"] = r.nilai_final.str.strip()
    r["merge_ke"] = pd.to_numeric(r.merge_ke, errors="coerce").astype("Int64")
    return r


def label_rate(review: pd.DataFrame) -> float:
    return float((review.nilai_final == "jelas").mean())


def apply_merges(topics: pd.Series, review: pd.DataFrame) -> pd.Series:
    """Ganti topik ber-merge_ke dengan tujuannya (rantai diikuti sampai ujung); -1 tetap -1."""
    m = {int(t): int(k) for t, k in zip(review.topic, review.merge_ke) if pd.notna(k)}

    def final(t):
        seen = set()
        while t in m and t not in seen:
            seen.add(t)
            t = m[t]
        return t

    return topics.map(lambda t: final(int(t)) if t != -1 else -1)


def public_topic_info(review: pd.DataFrame) -> pd.DataFrame:
    return review.drop(columns=["contoh"])
