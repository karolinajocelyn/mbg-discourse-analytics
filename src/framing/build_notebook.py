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
       "**Konten tidak autentik dikecualikan** dari semua himpunan analisis:\n\n"
       "- **Bot AI:** akun X dengan aktivitas tertinggi di populasi Karo (21 balasan) adalah bot AI yang menjawab "
       "pertanyaan pengguna (\"Gue AI, bukan aparat…\"). Dokumennya sudah dikode `BERITA` saat coding.\n"
       "- **Kampanye terkoordinasi (17 Agustus 2026):** 30 tweet original bertemplat dari 22 akun dalam ±5 jam "
       "(15.00–20.59 WIB), semuanya 0 like, memuji rencana sanksi BGN terhadap SPPG. Aturan deteksi: "
       "`fa.coordinated_campaign_mask()`. Daftar `doc_id`: `outputs/tables/framing_coordinated_campaign_ids.csv`. "
       "Dokumen ini dikode sebagai OPINI saat coding karena isinya memang opini; dikeluarkan karena bukan suara "
       "publik yang autentik. Bagian 9 menampilkan hasil bila dokumen ini tetap dimasukkan."),
    code("BOT_AUTHORS = fa.BOT_AUTHORS\n"
         "V = pd.read_parquet(PROCESSED / 'views/v_rq2.parquet', columns=['doc_id', 'author_hash', 'platform', 'kasus', "
         "'date_wib', 'doc_type', 'like_count', 'text_clean'])\n"
         "CAMPAIGN = set(V.loc[fa.coordinated_campaign_mask(V), 'doc_id'])\n"
         "coding = coding.merge(V[['doc_id', 'author_hash']], on='doc_id', how='left')\n"
         "is_bot, is_camp = coding.author_hash.isin(BOT_AUTHORS), coding.doc_id.isin(CAMPAIGN)\n"
         "print(f'kampanye di populasi v_rq2: {len(CAMPAIGN)} dokumen')\n"
         "print('di sampel: bot', is_bot.sum(), coding[is_bot].jenis.value_counts().to_dict(), '| kampanye', is_camp.sum(), "
         "coding[is_camp].strata.value_counts().to_dict())\n"
         "ct = pd.crosstab(coding.strata, [coding.relevan, coding.jenis]).reindex(fa.GROUP_ORDER)\n"
         "ct.to_csv(TAB / 'framing_relevan_jenis.csv'); display(ct)\n"
         "clean = coding[~is_bot & ~is_camp]\n"
         "A = fa.analysis_set(clean, public_only=True)       # analisis utama\n"
         "A_all = fa.analysis_set(clean, public_only=False)   # sensitivitas: termasuk BERITA\n"
         "A_camp = fa.analysis_set(coding[~is_bot], public_only=True)   # sensitivitas: kampanye tetap dimasukkan\n"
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
    md("### Sensitivitas: kampanye terkoordinasi dimasukkan\nPerbandingan yang paling terdampak: Karo X sebelum (tempat keempat "
       "dokumen kampanye di sampel) dan X vs YouTube di Karo."),
    code("rows = []\n"
         "for name, data in [('tanpa_kampanye', A), ('dengan_kampanye', A_camp)]:\n"
         "    for dim in fa.DIMS:\n"
         "        c = fa.compare_two(data, dim, 'platform', 'x', 'youtube', within={'kasus': 'karo'})\n"
         "        rows.append(c.assign(versi=name, dimensi=dim))\n"
         "camp_sens = pd.concat(rows)\n"
         "camp_sens.to_csv(TAB / 'framing_campaign_sensitivity.csv', index=False)\n"
         "camp_sens[camp_sens.kode.isin(['INDIVIDU', 'AKUNTABILITAS', 'SPPG', 'HENTIKAN'])]"
         ".pivot_table(index=['dimensi', 'kode'], columns='versi', values=['pct_a', 'pct_b', 'p_holm'])"),

    md("## 10. Triangulasi dengan topik Person 2 (RQ1/RQ3)\n"
       "Topik BERTopic Person 2 mencakup seluruh `v_topic` (14.946 dokumen), sedangkan framing hanya 360 dokumen sampel. "
       "Beberapa topik secara isi sepadan dengan kode framing. Pemetaan di bawah dibuat oleh Person 4 dari **label** topik "
       "dan perlu dikonfirmasi Person 2. Dua pertanyaan:\n\n"
       "1. **Konvergensi per dokumen:** pada dokumen yang punya kedua label, apakah dokumen di topik tertentu lebih sering "
       "mendapat kode framing yang sepadan?\n"
       "2. **Skala korpus:** apakah pola antarstrata dari sampel framing juga terlihat pada proporsi topik di seluruh korpus?"),
    code("P2_TOPIC = Path(os.environ.get('P2_TOPIC_CSV', ROOT / 'outputs/tables/topic_assignments.csv'))   # dari Person 2\n"
         "TOPIC_MAP = {   # kode framing: (kolom framing, [nomor topik Person 2])\n"
         "    'HENTIKAN': ('tuntutan_utama', [6, 20, 22, 23]),   # penghentian MBG; sekolah menolak; larang anak makan; keracunan berulang + sekolah menolak\n"
         "    'INVESTIGASI': ('tuntutan_utama', [10]),           # tuntutan proses hukum dan pidana\n"
         "    'AKUNTABILITAS': ('tuntutan_utama', [18]),         # penindakan dan pertanggungjawaban BGN/SPPG\n"
         "    'EVALUASI': ('tuntutan_utama', [17]),              # usulan alternatif bantuan dan pelaksanaan MBG\n"
         "    'PUSAT': ('resp_utama', [12, 15]),                 # tanggung jawab Presiden Prabowo; kritik pemerintah dan rezim\n"
         "    'KORUPSI': ('sebab', [11]),                        # pemborosan anggaran dan uang rakyat\n"
         "    'PANGAN': ('sebab', [3]),                          # keamanan makanan dan pengelolaan penyajian\n"
         "}\n"
         "if not P2_TOPIC.exists():\n"
         "    print('belum ada:', P2_TOPIC)\n"
         "else:\n"
         "    topics = fa.load_topics(P2_TOPIC)\n"
         "    print(f\"{len(topics)} baris topik; {topics.attrs['n_rows_repaired']} baris rusak diperbaiki saat dibaca\")\n"
         "    vt = pd.read_parquet(PROCESSED / 'views/v_topic.parquet', columns=['doc_id', 'author_hash', 'kasus', 'platform', 'after_health_report'])\n"
         "    T = topics[['doc_id', 'topic', 'label']].merge(vt, on='doc_id')\n"
         "    T = T[~T.author_hash.isin(BOT_AUTHORS) & ~T.doc_id.isin(CAMPAIGN)]\n"
         "    per = T.after_health_report.map({True: '_sesudah', False: '_sebelum'})\n"
         "    T['strata'] = T.kasus + '_' + T.platform + per.where(T.kasus == 'karo', '')\n"
         "    print('dokumen topik per strata:', T.groupby('strata').size().reindex(fa.GROUP_ORDER).to_dict())"),
    md("### 10a. Konvergensi per dokumen\nDokumen himpunan analisis yang juga punya topik (outlier −1 dibuang). "
       "Kode dihitung dari kode utama atau kode tambahan."),
    code("if P2_TOPIC.exists():\n"
         "    AT = A.merge(T[['doc_id', 'topic', 'label']], on='doc_id')\n"
         "    AT = AT[AT.topic != -1]\n"
         "    print('dokumen dengan kode framing + topik:', len(AT))\n"
         "    conv = fa.topic_convergence(AT, TOPIC_MAP)\n"
         "    conv.to_csv(TAB / 'framing_topic_convergence.csv', index=False); display(conv)"),
    md("### 10b. Skala korpus\n% dokumen per strata: kelompok topik di seluruh korpus topik vs kode framing di sampel. "
       "Ukurannya berbeda (topik vs kode), jadi yang dibandingkan adalah **pola antarstrata**, bukan besarnya angka."),
    code("if P2_TOPIC.exists():\n"
         "    tri = fa.topic_triangulation(T, A, TOPIC_MAP)\n"
         "    tri.to_csv(TAB / 'framing_topic_triangulation.csv', index=False)\n"
         "    display(tri.pivot(index='strata', columns='kode', values=['pct_kode_sampel', 'pct_topik_korpus']).reindex(fa.GROUP_ORDER))"),
    md("### 10c. Label Person 3 (sentimen/stance)\nAkan dijalankan bila file tersedia."),
    code("P3_LABELS = Path(os.environ.get('P3_LABELS_CSV', ROOT / 'outputs/tables/sentiment_stance.csv'))   # dari Person 3\n"
         "if P3_LABELS.exists():\n"
         "    J = A.merge(pd.read_csv(P3_LABELS, encoding='utf-8-sig'), on='doc_id', how='left')\n"
         "    if 'stance' in J:\n"
         "        display(pd.crosstab(J.tuntutan_utama, J.stance, normalize='index').round(2))   # HENTIKAN vs oppose?\n"
         "else:\n"
         "    print('belum ada:', P3_LABELS)"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                               "language": "python"}})
out = Path(__file__).resolve().parents[2] / "notebooks/06_framing_analysis.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print(out)
