"""Sampel stratifikasi untuk manual framing coding (RQ2, Person 4).

Populasi : processed/latest/views/v_rq2.parquet (TK-2; atau $ANMEDSOS_PROCESSED/views/v_rq2.parquet)
Strata   : kasus x platform x periode (Karo: sebelum/sesudah 8 Sep 2026; Sukoharjo: satu periode)
Di dalam : alokasi proporsional per segmen (S1-S5); YouTube maks. VIDEO_CAP dokumen per video
Output   : outputs/private/framing/framing_coding_sheet.xlsx  (berisi teks; sheet README, kode, pilot, coding, recode)
           outputs/framing/framing_sample_frame.csv        (metadata sampel, tanpa teks)
           outputs/framing/sampling_log.md                 (populasi vs sampel per strata x segmen)

Jalankan dari root repo: python src/framing/make_sample.py
"""
import argparse
import os
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SEED = 20261129
N_MAIN = 60        # per strata  -> 6 x 60 = 360
N_PILOT = 5        # per strata  -> 30, terpisah dari sampel utama
N_RECODE = 40      # subset sampel utama untuk reliabilitas intra-coder
VIDEO_CAP = 2      # maks. dokumen per video YouTube per strata

CODES = {
    "relevan": ["YA", "TIDAK"],
    "jenis": ["OPINI", "BERITA", "INFO"],
    "resp_utama": ["BGN", "SPPG", "PUSAT", "PEMDA", "SEKOLAH", "APARAT", "LAIN", "NONE"],
    "sebab": ["PANGAN", "DISTRIBUSI", "PENGAWASAN", "OPERASIONAL", "KORUPSI", "DESAIN", "LAIN", "NONE"],
    "tuntutan_utama": ["INVESTIGASI", "KOMPENSASI", "EVALUASI", "AKUNTABILITAS", "HENTIKAN", "LANJUTKAN",
                       "LAIN", "NONE"],
    "frame": ["INDIVIDU", "INSTITUSI", "SISTEMIK", "NONE"],
}
CODE_COLS = ["relevan", "jenis", "resp_utama", "resp_lain", "sebab", "tuntutan_utama", "tuntutan_lain", "frame",
             "alasan", "catatan"]
INFO_COLS = ["no", "doc_id", "strata", "kasus", "platform", "doc_type", "waktu_wib", "segmen", "periode",
             "judul_video", "konteks", "teks"]


def load(processed):
    v = pd.read_parquet(Path(processed) / "views/v_rq2.parquet")
    periode = v.after_health_report.map({True: "sesudah", False: "sebelum"})
    v["periode"] = periode.where(v.kasus == "karo", "-")
    v["strata"] = v.kasus + "_" + v.platform + v.periode.map({"sebelum": "_sebelum", "sesudah": "_sesudah", "-": ""})
    v["waktu_wib"] = (pd.to_datetime(v.created_at, utc=True).dt.tz_convert("Asia/Jakarta")
                      .dt.strftime("%Y-%m-%d %H:%M"))
    ctx = v.parent_text_clean.fillna("")
    quoted = v.quoted_text_clean.fillna("") if "quoted_text_clean" in v else ""
    v["konteks"] = ctx.where(ctx != "", ("[KUTIPAN] " + quoted).where(quoted != "", ""))
    v["judul_video"] = v.video_title_masked.fillna("")
    v["teks"] = v.text_clean
    return v


def allocate(sizes, n):
    """Alokasi proporsional (largest remainder), dibatasi ukuran tiap segmen."""
    n = min(n, int(sizes.sum()))
    raw = sizes / sizes.sum() * n
    alloc = raw.astype(int)
    for k in (raw - alloc).sort_values(ascending=False).index[: n - alloc.sum()]:
        alloc[k] += 1
    while (over := (alloc - sizes).clip(lower=0)).sum():   # segmen kecil kekurangan -> pindah ke segmen lain
        alloc -= over
        room = sizes - alloc
        for k in room[room > 0].sort_values(ascending=False).index[: over.sum()]:
            alloc[k] += 1
    return alloc


def draw(pool, n, seed):
    pool = pool.sample(frac=1, random_state=seed)
    if (pool.platform == "youtube").any():
        pool = pool[pool.groupby("video_id").cumcount() < VIDEO_CAP]
    alloc = allocate(pool.segmen.value_counts().sort_index(), n)
    return pd.concat([pool[pool.segmen == s].head(k) for s, k in alloc.items() if k > 0])


def build(v):
    pilot, main = [], []
    for i, (name, g) in enumerate(sorted(v.groupby("strata"), key=lambda t: t[0])):
        p = draw(g, N_PILOT, SEED + i)
        pilot.append(p)
        main.append(draw(g[~g.doc_id.isin(p.doc_id)], N_MAIN, SEED + 100 + i))
    pilot = pd.concat(pilot).sample(frac=1, random_state=SEED)
    main = pd.concat(main).sample(frac=1, random_state=SEED + 1)
    per = -(-N_RECODE // main.strata.nunique())
    recode = (main.groupby("strata").sample(per, random_state=SEED + 2)
              .sample(frac=1, random_state=SEED + 3).head(N_RECODE))
    return pilot, main, recode


def sheet_frame(df):
    out = df.reset_index(drop=True).copy()
    out["no"] = range(1, len(out) + 1)
    out = out[INFO_COLS]
    for c in CODE_COLS:
        out[c] = ""
    for c in ["teks", "konteks", "judul_video"]:   # cegah teks diawali '=' dibaca Excel sebagai rumus
        out[c] = out[c].where(~out[c].str.startswith("="), " " + out[c])
    return out


README = [
    ["Coding sheet framing analysis (RQ2): Person 4"],
    ["Pedoman lengkap: outputs/framing/codebook_framing.md. Ringkasan kode: sheet 'kode'."],
    [""],
    ["Urutan kerja"],
    ["1. Sheet 'pilot' (30 dok.): kode semua, lalu revisi codebook ke v1.0."],
    ["2. Sheet 'coding' (360 dok.): coding utama dengan codebook v1.0. Jangan mengurutkan ulang baris."],
    ["3. Sheet 'recode' (40 dok.): kerjakan >= 24 jam setelah coding utama, TANPA melihat sheet 'coding'."],
    [""],
    ["Kolom"],
    ["Kolom abu-abu = info (jangan diubah). Kolom kuning = diisi. Dropdown tersedia untuk kode utama."],
    ["resp_lain / tuntutan_lain: boleh beberapa kode dipisah '|', mis. BGN|SPPG."],
    ["alasan: salin 2-6 kata pemicu dari teks, wajib bila ada kode selain NONE. catatan: '? KODE_ALTERNATIF' bila ragu."],
    ["Uji tunjuk-kata: tidak bisa menunjuk kata di teks -> NONE. NONE itu normal (lihat codebook v1.0 aturan 0, 1a, 1b)."],
    ["konteks: teks yang dibalas/dikutip; hanya untuk memahami rujukan, bukan untuk dikode."],
    ["periode: Karo sebelum/sesudah laporan kesehatan 8 Sep 2026 (WIB); '-' untuk Sukoharjo."],
]


def write_xlsx(path, pilot, main, recode):
    kode = pd.DataFrame({k: pd.Series(v) for k, v in CODES.items()})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        pd.DataFrame(README).to_excel(xw, sheet_name="README", index=False, header=False)
        kode.to_excel(xw, sheet_name="kode", index=False)
        for name, df in [("pilot", pilot), ("coding", main), ("recode", recode)]:
            sheet_frame(df).to_excel(xw, sheet_name=name, index=False)

    wb = load_workbook(path)
    wb["README"].column_dimensions["A"].width = 110
    wb["README"]["A1"].font = Font(bold=True, size=13)
    for cell in ("A4", "A9"):
        wb["README"][cell].font = Font(bold=True)
    grey, yellow = PatternFill("solid", fgColor="E7E6E6"), PatternFill("solid", fgColor="FFF2CC")
    widths = {"no": 5, "doc_id": 16, "strata": 16, "kasus": 9, "platform": 8, "doc_type": 10, "waktu_wib": 15,
              "segmen": 7, "periode": 8, "judul_video": 30, "konteks": 40, "teks": 70, "alasan": 30, "catatan": 25}
    for name in ("pilot", "coding", "recode"):
        ws = wb[name]
        header = [c.value for c in ws[1]]
        n = ws.max_row
        for j, col in enumerate(header, start=1):
            letter = ws.cell(1, j).column_letter
            ws.cell(1, j).font = Font(bold=True)
            ws.cell(1, j).fill = yellow if col in CODE_COLS else grey
            ws.column_dimensions[letter].width = widths.get(col, 14)
            if col in ("teks", "konteks", "judul_video"):
                for i in range(2, n + 1):
                    ws.cell(i, j).alignment = Alignment(wrap_text=True, vertical="top")
            if col in CODES:
                dv = DataValidation(type="list", formula1=f'"{",".join(CODES[col])}"', allow_blank=True,
                                    showErrorMessage=True, error="Pakai kode dari sheet 'kode'.")
                dv.add(f"{letter}2:{letter}{n}")
                ws.add_data_validation(dv)
        ws.freeze_panes = "M2"   # kolom info s.d. 'teks' tetap terlihat
        ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def sampling_log(v, pilot, main, recode):
    pop = v.groupby(["strata", "segmen"]).size().rename("populasi")
    smp = main.groupby(["strata", "segmen"]).size().rename("sampel_utama")
    t = pd.concat([pop, smp], axis=1).fillna(0).astype(int).reset_index()
    tot = (t.groupby("strata")[["populasi", "sampel_utama"]].sum().reset_index())
    yt = main[main.platform == "youtube"].groupby("strata").video_id.agg(["nunique", "size"])
    lines = [
        "# Log sampling: framing coding (RQ2)", "",
        f"- Populasi: `v_rq2` TK-2 ({len(v):,} dokumen): in_scope_main, bukan spam, dup_keep, bukan emoji-only/"
        "low-content, dan mengandung minimal satu kata kunci RQ2 (`config/keywords_rq2.yaml`).",
        "- Strata: kasus x platform x periode. Periode Karo: sebelum (13 Agu-7 Sep 2026) / sesudah (8-26 Sep 2026)"
        " laporan dampak kesehatan, kolom `after_health_report` (WIB). Sukoharjo: satu periode.",
        f"- Ukuran: {N_MAIN} dokumen per strata (alokasi sama, bukan proporsional) agar tiap kelompok bisa"
        " dibandingkan; proporsi dihitung **di dalam** strata.",
        "- Di dalam strata: alokasi proporsional per segmen S1-S5 (9 hari per segmen).",
        f"- YouTube: maks. {VIDEO_CAP} komentar per video per strata, untuk meredam dominasi beberapa video"
        " (mis. 5 video = 49% komentar Sukoharjo).",
        f"- Pilot: {N_PILOT} per strata ({len(pilot)}), diambil lebih dulu dan **tidak** masuk sampel utama/analisis.",
        f"- Recode intra-coder: {len(recode)} dokumen acak berstrata dari sampel utama.",
        f"- Seed: {SEED}. Skrip: `src/framing/make_sample.py`.", "",
        "## Ringkasan per strata", "", tot.to_markdown(index=False), "",
        "## YouTube: jumlah video dalam sampel utama", "",
        yt.rename(columns={"nunique": "video_unik", "size": "dokumen"}).to_markdown(), "",
        "## Rincian per strata x segmen", "", t.to_markdown(index=False), "",
        "## Catatan keterbatasan", "",
        "- Populasi terfilter kata kunci: dokumen yang membahas atribusi tanpa kata kunci tidak terwakili.",
        "- Sampel berbobot sama per strata, sehingga gabungan lintas strata tidak mewakili volume asli."
        " Untuk angka gabungan, bobot = populasi_strata / sampel_strata.",
        "- Sukoharjo terkonsentrasi di S1 (X: 340 dari 347 dokumen), jadi perbandingan antar-segmen Sukoharjo"
        " tidak informatif.",
        "- 13 video Karo kena batas 500 thread (D12 TK-2); cakupan X dibatasi endpoint counts.",
    ]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    repo = Path(__file__).resolve().parents[2]
    ap.add_argument("--processed", default=os.environ.get("ANMEDSOS_PROCESSED", str(repo / "processed" / "latest")),
                    help="folder processed/latest hasil pipeline TK-2")
    ap.add_argument("--out", default=str(repo), help="root repo")
    a = ap.parse_args()
    out = Path(a.out)
    v = load(a.processed)
    pilot, main_s, recode = build(v)
    assert not set(pilot.doc_id) & set(main_s.doc_id)
    assert main_s.doc_id.is_unique and set(recode.doc_id) <= set(main_s.doc_id)
    priv, pub = out / "outputs/private/framing", out / "outputs/framing"
    priv.mkdir(parents=True, exist_ok=True)
    pub.mkdir(parents=True, exist_ok=True)
    write_xlsx(priv / "framing_coding_sheet.xlsx", pilot, main_s, recode)
    frame = pd.concat([pilot.assign(set="pilot"), main_s.assign(set="main")])
    frame["in_recode"] = frame.doc_id.isin(recode.doc_id) & (frame.set == "main")
    frame[["doc_id", "set", "in_recode", "strata", "kasus", "platform", "periode", "segmen", "waktu_wib",
           "video_id"]].to_csv(pub / "framing_sample_frame.csv", index=False)
    (pub / "sampling_log.md").write_text(sampling_log(v, pilot, main_s, recode), encoding="utf-8")
    print(main_s.groupby(["strata", "segmen"]).size().unstack(fill_value=0))
    print(f"pilot={len(pilot)} main={len(main_s)} recode={len(recode)}")


if __name__ == "__main__":
    main()
