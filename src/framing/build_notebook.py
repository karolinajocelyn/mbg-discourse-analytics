"""Membuat notebooks/06_framing_analysis.ipynb (sel kosong output). Jalankan dari root repo: python src/framing/build_notebook.py"""
from pathlib import Path

import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("# 06 — Framing Analysis (RQ2 + RQ3)\n\n"
       "Analisis hasil manual coding framing: atribusi tanggung jawab, penyebab, tuntutan, dan level kegagalan.\n\n"
       "- Pedoman: `outputs/framing/codebook_framing.md` · Sampel: `outputs/framing/sampling_log.md`\n"
       "- Input (lokal, berisi teks, tidak di-commit): `outputs/private/framing/framing_coding_sheet_after_coding.xlsx` (sheet `coding`) dan `framing_recode_v2_diisi.xlsx` (sheet `recode`)\n"
       "- Aturan: proporsi dihitung **di dalam** kelompok; analisis utama = dokumen `relevan=YA` dan bukan "
       "`BERITA` (suara publik). Sensitivitas: semua kode (utama+lain) dan termasuk BERITA."),
    code("import os, sys\nfrom pathlib import Path\nimport pandas as pd, matplotlib.pyplot as plt\n\n"
         "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
         "sys.path.insert(0, str(ROOT / 'src' / 'framing'))\n"
         "import framing_analysis as fa\n\n"
         "XLSX = Path(os.environ.get('FRAMING_XLSX', ROOT / 'outputs/private/framing/framing_coding_sheet_after_coding.xlsx'))\n"
         "PROCESSED = Path(os.environ.get('ANMEDSOS_PROCESSED', ROOT / 'processed' / 'latest'))   # output pipeline TK-2\n"
         "TAB, FIG = ROOT / 'outputs/tables', ROOT / 'outputs/figures'\n"
         "TAB.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)\n"
         "pd.set_option('display.max_colwidth', 120)"),

    md("## 1. Muat dan validasi hasil coding\nSemua baris di tabel masalah harus diperbaiki di Excel sebelum lanjut."),
    code("coding = fa.load_sheet(XLSX, 'coding')\n"
         "# recode dari file terpisah tanpa sheet coding; sheet 'recode' di file coding utama tidak dipakai.\n"
         "RECODE_XLSX = Path(os.environ.get('RECODE_XLSX', ROOT / 'outputs/private/framing/framing_recode_v2_diisi.xlsx'))\n"
         "recode = fa.load_sheet(RECODE_XLSX, 'recode')\n"
         "issues = fa.validate(coding)\nprint(f'{len(coding)} dokumen, {len(issues)} masalah')\nissues.head(30)"),

    md("## 2. Reliabilitas intra-coder (Cohen's κ)\n"
       "40 dokumen dikode ulang dalam sesi terpisah (`framing_recode_v2_diisi.xlsx`), tanpa melihat label pertama. "
       "Interpretasi Landis & Koch (1977)."),
    code("kappa, merged = fa.intra_coder_kappa(coding, recode)\nkappa.to_csv(TAB / 'framing_intracoder_kappa.csv', index=False)\nkappa"),
    code("# dokumen yang labelnya berbeda antar-coding, untuk dibahas di laporan\n"
         "dims = ['resp_utama', 'sebab', 'tuntutan_utama', 'frame']\n"
         "diff = merged[[any(r[f'{d}_1'] != r[f'{d}_2'] for d in dims) for _, r in merged.iterrows()]]\n"
         "diff[['doc_id', 'teks_1'] + [f'{d}_{i}' for d in dims for i in (1, 2)]]"),

    md("## 3. Himpunan analisis\nBerapa dokumen yang relevan, dan berapa yang berupa BERITA, per kelompok.\n\n"
       "**Akun bot AI dikecualikan.** Akun X dengan aktivitas tertinggi di populasi Karo (21 balasan) adalah bot AI "
       "yang menjawab pertanyaan pengguna (\"Gue AI, bukan aparat…\"). Dokumennya dikode `BERITA` saat coding "
       "dan dikeluarkan secara eksplisit dari semua himpunan analisis."),
    code("BOT_AUTHORS = ['a18a76622c79b435']\n"
         "auth = pd.read_parquet(PROCESSED / 'views/v_rq2.parquet', columns=['doc_id', 'author_hash'])\n"
         "coding = coding.merge(auth, on='doc_id', how='left')\n"
         "print('dokumen bot di sampel:', coding.author_hash.isin(BOT_AUTHORS).sum(), "
         "coding[coding.author_hash.isin(BOT_AUTHORS)].jenis.value_counts().to_dict())\n"
         "ct = pd.crosstab(coding.strata, [coding.relevan, coding.jenis]).reindex(fa.GROUP_ORDER)\n"
         "ct.to_csv(TAB / 'framing_relevan_jenis.csv'); display(ct)\n"
         "nobot = coding[~coding.author_hash.isin(BOT_AUTHORS)]\n"
         "A = fa.analysis_set(nobot, public_only=True)     # analisis utama\n"
         "A_all = fa.analysis_set(nobot, public_only=False)  # sensitivitas: termasuk BERITA\n"
         "A.groupby('strata').size().reindex(fa.GROUP_ORDER).rename('n_analisis')"),

    md("## 4. Distribusi tiap dimensi per kelompok\nTabel = % dokumen dalam kelompok (kode utama). "
       "Visualisasi 1 dan 2: atribusi tanggung jawab dan tuntutan publik."),
    code("for dim in fa.DIMS:\n"
         "    t = fa.wide(fa.proportions(A, dim))\n"
         "    t.to_csv(TAB / f'framing_dist_{dim}.csv')\n"
         "    print(fa.LABEL[dim]); display(t)"),
    code("fa.plot_distribution(fa.proportions(A, 'resp', drop_none=True), 'resp', "
         "title='Atribusi tanggung jawab (dokumen yang mengatribusikan)')\n"
         "plt.savefig(FIG / 'framing_fig1_responsibility_distribution.png', dpi=200, bbox_inches='tight'); plt.show()\n"
         "fa.plot_distribution(fa.proportions(A, 'tuntutan', drop_none=True), 'tuntutan', "
         "title='Tuntutan publik (dokumen yang menuntut)')\n"
         "plt.savefig(FIG / 'framing_fig2_public_demands.png', dpi=200, bbox_inches='tight'); plt.show()"),

    md("### Isi kategori `LAIN` (dari kolom `catatan`)\nSubkategori yang muncul dari data; dilaporkan secara kualitatif."),
    code("for col in ['resp_utama', 'sebab', 'tuntutan_utama']:\n"
         "    d = A[A[col] == 'LAIN'][['strata', 'catatan', 'teks']]\n"
         "    print(f'\\n{col} = LAIN: {len(d)} dokumen'); display(d)"),

    md("## 5. Sukoharjo vs Karo (RQ2)\n"
       "Pembanding utama = **Sukoharjo vs Karo-sebelum** per platform. Keduanya sama-sama periode awal pasca-insiden "
       "(Sukoharjo hampir seluruhnya di S1), sehingga perbandingan tidak tercampur efek laporan kesehatan."),
    code("rows = []\nfor plat in ['x', 'youtube']:\n    for dim in fa.DIMS:\n"
         "        c = fa.compare_two(A, dim, 'strata', f'sukoharjo_{plat}', f'karo_{plat}_sebelum')\n"
         "        rows.append(c.assign(platform=plat, dimensi=dim))\n"
         "kasus_cmp = pd.concat(rows)\nkasus_cmp.to_csv(TAB / 'framing_sukoharjo_vs_karo.csv', index=False)\n"
         "kasus_cmp[kasus_cmp.p_fisher < .1]"),

    md("## 6. Sebelum vs sesudah 8 September 2026 — Karo (RQ2)\n"
       "Uji Fisher exact per kode, p dikoreksi Holm per dimensi. Visualisasi 3."),
    code("rows = []\nfor plat in ['x', 'youtube']:\n    for dim in fa.DIMS:\n"
         "        c = fa.compare_two(A, dim, 'periode', 'sebelum', 'sesudah', within={'kasus': 'karo', 'platform': plat})\n"
         "        rows.append(c.assign(platform=plat, dimensi=dim, chi2_p=c.attrs.get('chi2_p')))\n"
         "ba = pd.concat(rows)\nba.to_csv(TAB / 'framing_before_after_karo.csv', index=False)\nba"),
    code("for dim in ['resp', 'tuntutan']:\n"
         "    fa.plot_before_after(A, dim, fname=FIG / f'framing_fig3_before_after_{dim}.png'); plt.show()"),

    md("## 7. X vs YouTube (RQ3)\nVisualisasi 4. Karo = sebelum + sesudah digabung tanpa bobot (60 + 60 per platform)."),
    code("for dim in ['resp', 'tuntutan', 'frame']:\n"
         "    fa.plot_cross_platform(A, dim, fname=FIG / f'framing_fig4_cross_platform_{dim}.png'); plt.show()"),
    code("rows = []\nfor kasus in ['sukoharjo', 'karo']:\n    for dim in fa.DIMS:\n"
         "        c = fa.compare_two(A, dim, 'platform', 'x', 'youtube', within={'kasus': kasus})\n"
         "        rows.append(c.assign(kasus=kasus, dimensi=dim))\n"
         "plat_cmp = pd.concat(rows)\nplat_cmp.to_csv(TAB / 'framing_x_vs_youtube.csv', index=False)\n"
         "plat_cmp[plat_cmp.p_fisher < .1]"),
    md("### Konsistensi pergeseran antar-platform\n"
       "Apakah arah perubahan sebelum→sesudah (Karo) sama di X dan YouTube? Ambang perubahan bermakna: ≥ 5 pp. "
       "Pola: *konsisten*, *berlawanan*, *berubah di satu platform saja*, atau *stabil di keduanya*. "
       "Ingat n kecil di X (lihat bagian 3), jadi tabel ini deskriptif, bukan uji statistik."),
    code("cons = pd.concat({dim: fa.shift_consistency(A, dim) for dim in fa.DIMS})\n"
         "cons.to_csv(TAB / 'framing_shift_consistency.csv'); cons"),

    md("## 8. Heatmap distribusi framing\nVisualisasi 5."),
    code("fa.plot_heatmap(A, fname=FIG / 'framing_fig5_framing_heatmap.png'); plt.show()"),

    md("## 9. Analisis sensitivitas\n(a) semua kode (utama + lain); (b) termasuk BERITA. "
       "Kesimpulan dianggap kuat bila arahnya sama dengan analisis utama."),
    code("sens = []\nfor dim in ['resp', 'tuntutan']:\n"
         "    for name, data, mode in [('utama', A, 'utama'), ('semua_kode', A, 'semua'), ('termasuk_berita', A_all, 'utama')]:\n"
         "        sens.append(fa.wide(fa.proportions(data, dim, mode=mode)).stack().rename(name).to_frame()"
         ".assign(dimensi=dim))\n"
         "sens = pd.concat(sens).groupby(['dimensi', 'kode', 'strata']).first()\n"
         "sens.to_csv(TAB / 'framing_sensitivity.csv'); sens.head(30)"),

    md("## 10. Gabung dengan label Person 2 (topik) dan Person 3 (sentimen/stance) — RQ3\n"
       "Isi path file setelah tersedia. Format yang disepakati: CSV dengan kolom `doc_id` + label."),
    code("P2_TOPIC = ROOT / 'outputs/tables/topic_assignment.csv'      # dari Person 2\n"
         "P3_LABELS = ROOT / 'outputs/tables/sentiment_stance.csv'      # dari Person 3\n"
         "J = A.copy()\nfor p in [P2_TOPIC, P3_LABELS]:\n"
         "    if p.exists():\n        J = J.merge(pd.read_csv(p), on='doc_id', how='left')\n"
         "    else:\n        print('belum ada:', p.name)\n"
         "if 'stance' in J:\n"
         "    display(pd.crosstab(J.tuntutan_utama, J.stance, normalize='index').round(2))   # HENTIKAN vs oppose?\n"
         "if 'topic' in J:\n"
         "    display(pd.crosstab(J.topic, J.frame, normalize='columns').round(2))"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                               "language": "python"}})
out = Path(__file__).resolve().parents[2] / "notebooks/06_framing_analysis.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print(out)
