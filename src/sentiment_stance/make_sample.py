"""Sampel anotasi berstrata untuk evaluasi sentimen & stance (TK-3, Person 3).

Desain
- Populasi: `v_stance` (dokumen di v_stance juga anggota v_sentiment, jadi satu sampel melayani dua tugas).
- Strata utama: kasus x platform (4 kelompok), alokasi SAMA (125/kelompok = 500), bukan proporsional, supaya
  X Sukoharjo dan YouTube Sukoharjo terwakili cukup.
- Di dalam kelompok: (a) sub-strata pengayaan 10 dokumen dari dokumen ber-kata kunci `kw_lanjutkan` (kelas Support
  diperkirakan langka) dan (b) sisanya acak, proporsional per segmen S1-S5. Bobot inklusi disimpan agar metrik bisa
  dibobot balik ke proporsi populasi.
- YouTube: maks. 2 komentar per video per kelompok (meredam dominasi beberapa video).
- Split: dev 150 (pilih model/ambang), test 350 (angka akhir), berstrata per kelompok. 100 dokumen test (25 per
  kelompok) juga diberikan ke annotator kedua untuk Cohen's kappa.

Keluaran
- outputs/private/sentiment_stance/annotation_sample.csv  (doc_id + teks; TIDAK di-commit)
- outputs/private/sentiment_stance/annotator2_sheet.xlsx  (100 dokumen untuk annotator kedua, dropdown)
- outputs/sentiment_stance/sampling_log.md                (angka saja, di-commit)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import GROUPS, PRIVATE, PUBLIC, SEED, SEGS, load_view, stance_input

N_PER_GROUP, N_ENRICH, MAX_PER_VIDEO = 125, 10, 2
N_DEV = {"sukoharjo_x": 37, "sukoharjo_youtube": 38, "karo_x": 37, "karo_youtube": 38}   # = 150
N_A2_PER_GROUP = 25


def cap_per_video(df, rng):
    if df.platform.iat[0] != "youtube":
        return df
    df = df.sample(frac=1, random_state=rng.integers(1 << 31))
    return df.groupby("video_id", group_keys=False).head(MAX_PER_VIDEO)


def sample_group(g, rng):
    g = g.copy()
    g["sub"] = np.where(g.kw_lanjutkan.astype(bool), "kw_lanjutkan", "umum")
    pool = cap_per_video(g, rng)
    enrich = pool[pool["sub"] == "kw_lanjutkan"]
    enrich = enrich.sample(min(N_ENRICH, len(enrich)), random_state=rng.integers(1 << 31))
    rest_pool = pool[(pool["sub"] == "umum")]
    n_rest = N_PER_GROUP - len(enrich)
    # alokasi proporsional per segmen (largest remainder)
    share = g[g["sub"] == "umum"].segmen.value_counts(normalize=True).reindex(SEGS).fillna(0)
    raw = share * n_rest
    alloc = np.floor(raw).astype(int)
    alloc[(raw - alloc).sort_values(ascending=False).index[: n_rest - alloc.sum()]] += 1
    parts = []
    for s, k in alloc.items():
        cand = rest_pool[rest_pool.segmen == s]
        parts.append(cand.sample(min(k, len(cand)), random_state=rng.integers(1 << 31)))
    rest = pd.concat(parts)
    if len(rest) < n_rest:   # segmen kekurangan kandidat (efek batas per video) -> isi dari segmen lain
        left = rest_pool.drop(rest.index)
        rest = pd.concat([rest, left.sample(n_rest - len(rest), random_state=rng.integers(1 << 31))])
    s = pd.concat([enrich, rest])
    # bobot inklusi: populasi sub-strata / sampel sub-strata
    N_sub = g["sub"].value_counts()
    n_sub = s["sub"].value_counts()
    s["w_incl"] = s["sub"].map(N_sub / n_sub)
    return s


def main():
    rng = np.random.default_rng(SEED)
    v = load_view("v_stance")
    parts = [sample_group(v[v.group == grp], rng) for grp in GROUPS]
    s = pd.concat(parts)
    # split dev/test berstrata per kelompok
    s["split"] = "test"
    for grp, k in N_DEV.items():
        idx = s[s.group == grp].sample(k, random_state=rng.integers(1 << 31)).index
        s.loc[idx, "split"] = "dev"
    s["annotator2"] = False
    for grp in GROUPS:
        idx = s[(s.group == grp) & (s.split == "test")].sample(N_A2_PER_GROUP, random_state=rng.integers(1 << 31)).index
        s.loc[idx, "annotator2"] = True
    s["stance_text"] = stance_input(s)
    s = s.sample(frac=1, random_state=SEED).reset_index(drop=True)   # acak urutan anotasi
    s.insert(0, "no", range(1, len(s) + 1))
    keep = ["no", "doc_id", "group", "kasus", "platform", "doc_type", "segmen", "after_health_report", "video_id",
            "sub", "w_incl", "split", "annotator2", "context_required", "text_clean", "parent_text_clean",
            "quoted_text_clean", "stance_text"]
    s[keep].to_csv(PRIVATE / "annotation_sample.csv", index=False, encoding="utf-8")

    # lembar annotator kedua: teks + kolom kosong, dropdown
    a2 = s[s.annotator2][["no", "doc_id", "platform", "context_required", "parent_text_clean", "text_clean"]].copy()
    a2 = a2.rename(columns={"parent_text_clean": "membalas_konteks", "text_clean": "teks"})
    for c in ["sentiment_gold", "stance_gold", "usul_pengganti", "butuh_konteks", "ragu", "catatan"]:
        a2[c] = ""
    path = PRIVATE / "annotator2_sheet.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        a2.to_excel(xw, sheet_name="anotasi", index=False)
        ws = xw.sheets["anotasi"]
        from openpyxl.worksheet.datavalidation import DataValidation
        n = len(a2) + 1
        cols = {c: i + 1 for i, c in enumerate(a2.columns)}
        for col, opts in [("sentiment_gold", "positive,negative,neutral"), ("stance_gold", "support,oppose,neutral"),
                          ("usul_pengganti", "0,1"), ("butuh_konteks", "0,1"), ("ragu", "0,1")]:
            dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=True)
            letter = ws.cell(row=1, column=cols[col]).column_letter
            dv.add(f"{letter}2:{letter}{n}")
            ws.add_data_validation(dv)
        from openpyxl.styles import Alignment
        for c, wdt in [("membalas_konteks", 50), ("teks", 70)]:
            letter = ws.cell(row=1, column=cols[c]).column_letter
            ws.column_dimensions[letter].width = wdt
            for r in range(2, n + 1):
                ws[f"{letter}{r}"].alignment = Alignment(wrap_text=True, vertical="top")

    # log publik (angka saja)
    pop = v.groupby(["group", "segmen"]).size().rename("populasi")
    smp = s.groupby(["group", "segmen"]).size().rename("sampel")
    seg = pd.concat([pop, smp], axis=1).fillna(0).astype(int).reset_index()
    by_g = s.groupby("group").agg(sampel=("doc_id", "size"), dev=("split", lambda x: (x == "dev").sum()),
                                  test=("split", lambda x: (x == "test").sum()),
                                  pengayaan_kw_lanjutkan=("sub", lambda x: (x == "kw_lanjutkan").sum()),
                                  annotator2=("annotator2", "sum"),
                                  butuh_konteks=("context_required", "sum"))
    by_g.insert(0, "populasi", v.groupby("group").size())
    vids = s[s.platform == "youtube"].groupby("group").video_id.nunique().rename("video_unik")
    lines = ["# Log sampling anotasi sentimen & stance (Person 3)", "",
             f"- Populasi: `v_stance` ({len(v):,} dokumen). Seed: {SEED}. Skrip: `src/sentiment_stance/make_sample.py`.",
             f"- {N_PER_GROUP} dokumen per kasus x platform (alokasi sama), termasuk pengayaan {N_ENRICH} dokumen ber-kata kunci "
             "`kw_lanjutkan` per kelompok; sisanya proporsional per segmen.",
             f"- YouTube: maks. {MAX_PER_VIDEO} komentar per video per kelompok.",
             "- Bobot inklusi (`w_incl` = populasi sub-strata / sampel sub-strata) dipakai untuk metrik tertimbang populasi.",
             "- Split: dev 150 / test 350; 100 dokumen test (25 per kelompok) dianotasi ulang oleh annotator kedua.", "",
             "## Per kelompok", "", by_g.reset_index().to_markdown(index=False), "",
             "## YouTube: video unik dalam sampel", "", vids.reset_index().to_markdown(index=False), "",
             "## Per kelompok x segmen", "", seg.to_markdown(index=False), ""]
    (PUBLIC / "sampling_log.md").write_text("\n".join(lines), encoding="utf-8")
    print(by_g)


if __name__ == "__main__":
    main()
