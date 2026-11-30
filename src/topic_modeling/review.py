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


def load_review(path: str | Path, model_name: str | None = None,
                current_counts: dict[int, int] | None = None) -> pd.DataFrame:
    """Muat review dan tolak bila belum lengkap, bila merge_ke tidak valid, atau (dengan current_counts =
    {topik: jumlah dokumen} dari model yang baru dijalankan) bila review milik run/model lain."""
    r = pd.read_csv(path, dtype={"label_final": "string", "nilai_final": "string", "merge_ke": "string"},
                    keep_default_na=True)
    if model_name is not None:
        r = r[r.model == model_name].reset_index(drop=True)
        if r.empty:
            raise ValueError(f"tidak ada baris review untuk model '{model_name}'")
    if current_counts is not None:
        have = dict(zip(r.topic.astype(int), r.n.astype(int)))
        diff = sorted(set(have) ^ set(current_counts)) + sorted(
            t for t in set(have) & set(current_counts) if have[t] != current_counts[t])
        if diff:
            raise ValueError(f"review tidak cocok dengan model yang baru dijalankan (topik/jumlah dokumen berbeda: "
                             f"{diff}); buat ulang review untuk run ini")
    blank = r.label_final.fillna("").str.strip() == ""
    bad = ~r.nilai_final.fillna("").str.strip().isin(NILAI)
    problems = r[blank | bad]
    if len(problems):
        where = "; ".join(f"{m} topik {t}" for m, t in zip(problems.model, problems.topic))
        raise ValueError(f"review belum lengkap (label_final kosong atau nilai_final bukan "
                         f"{sorted(NILAI)}): {where}")
    r["nilai_final"] = r.nilai_final.str.strip()
    raw = r.merge_ke.fillna("").str.strip()
    num = pd.to_numeric(raw.where(raw != ""), errors="coerce")
    valid_target = [pd.isna(k) or (float(k).is_integer() and int(k) != t and int(k) in set(r[r.model == m].topic))
                    for m, t, k in zip(r.model, r.topic, num)]
    bad_merge = ((raw != "") & num.isna()) | ~pd.Series(valid_target)
    if bad_merge.any():
        where = "; ".join(f"{m} topik {t} -> {k!r}" for m, t, k in
                          zip(r.model[bad_merge], r.topic[bad_merge], raw[bad_merge]))
        raise ValueError(f"merge_ke tidak valid (harus nomor topik lain yang ada): {where}")
    r["merge_ke"] = num.astype("Int64")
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
