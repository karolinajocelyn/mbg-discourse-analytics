# Framing Analysis (TK-3, Person 4): RQ2 dan bagian framing RQ3

Manual content analysis atas 360 dokumen sampel berstrata dari `v_rq2` pada empat dimensi:
- atribusi tanggung jawab
- penyebab yang diyakini
- tuntutan publik
- level kegagalan (crisis framing)

Hasilnya menjawab RQ2 (Sukoharjo vs Karo, dan Karo sebelum/sesudah laporan kesehatan 8 September 2026) serta menyumbang perbandingan X vs YouTube untuk RQ3.

Semua path di bawah relatif terhadap root repo.

## File

| Path | Isi | Di-commit |
|---|---|---|
| `src/framing/make_sample.py` | Sampel berstrata (6 strata × 60, pilot 30, recode 40) + coding sheet Excel dengan dropdown | ya |
| `src/framing/framing_analysis.py` | Validasi coding, Cohen's κ, proporsi + CI Wilson, Fisher exact + koreksi Holm, grafik | ya |
| `src/framing/build_notebook.py` | Membuat ulang `notebooks/06_framing_analysis.ipynb` | ya |
| `notebooks/06_framing_analysis.ipynb` | Notebook analisis (disimpan tanpa output) | ya |
| `outputs/framing/codebook_framing.md` | Codebook / annotation guidelines v1.0, **versi publik** (tanpa kutipan teks) | ya |
| `outputs/framing/sampling_log.md` | Kriteria sampling, populasi vs sampel per strata × segmen | ya |
| `outputs/framing/framing_sample_frame.csv` | Daftar `doc_id` sampel (pilot/main/recode, strata), tanpa teks | ya |
| `outputs/tables/framing_*.csv` | 11 tabel hasil (angka saja) | ya |
| `outputs/figures/framing_fig*.png` | Gambar F1–F5 untuk laporan | ya |
| `outputs/private/framing/` | Coding sheet, recode, pilot, codebook lengkap dengan kutipan. **Berisi teks**, hanya lokal | tidak |

Isi `outputs/private/framing/` (dibagikan antar-anggota lewat Drive tim, bukan Git):

| File | Status |
|---|---|
| `framing_coding_sheet_after_coding.xlsx` | Hasil coding final (sheet `coding`, 360 dokumen) |
| `framing_recode_v2_diisi.xlsx` | Recode final untuk reliabilitas intra-coder (40 dokumen) |
| `framing_coding_sheet_after_pilot.xlsx`, `pilot_second_coder_claude.csv`, `pilot_review.md` | Pilot 30 dokumen; hanya untuk revisi codebook, tidak dianalisis |
| `codebook_framing.md` | Codebook lengkap dengan kutipan contoh |

## Menjalankan

```bash
pip install -e .                               # dependensi utama (pyproject.toml)
pip install -r src/framing/requirements.txt    # tambahan untuk framing
```

1. **(Opsional) Membuat ulang sampel.** Seed `20261129` membuat sampelnya identik. Langkah ini menimpa template coding sheet kosong di `outputs/private/framing/`, `framing_sample_frame.csv`, dan `sampling_log.md`.
   ```bash
   python src/framing/make_sample.py
   ```
2. **Coding manual.** Ikuti `outputs/framing/codebook_framing.md`. Langkah ini sudah selesai; letakkan kedua file final di `outputs/private/framing/`.
3. **Analisis.**
   ```bash
   cd notebooks
   jupyter nbconvert --to notebook --execute --inplace 06_framing_analysis.ipynb
   jupyter nbconvert --clear-output --inplace 06_framing_analysis.ipynb   # sebelum commit (repo publik)
   ```

Variabel lingkungan yang bisa dipakai:
- `ANMEDSOS_PROCESSED`: folder `processed/latest` (default `processed/latest` di root repo; sama dengan notebook Person 1).
- `FRAMING_XLSX`: file coding.
- `RECODE_XLSX`: file recode.

## Keputusan analisis

| Parameter | Nilai |
|---|---|
| Populasi | `v_rq2` (11.794 dokumen: relevan, bukan spam/duplikat/emoji-only, mengandung kata kunci RQ2) |
| Strata | kasus × platform × periode; periode Karo = `after_health_report` (8 Sep 2026 WIB) |
| Sampel | 60 per strata; segmen S1–S5 proporsional di dalam strata; maks. 2 komentar per video YouTube |
| Himpunan analisis utama | `relevan = YA`, jenis ≠ BERITA, tanpa konten tidak autentik (n = 243) |
| Konten tidak autentik | bot AI `a18a76622c79b435` (`fa.BOT_AUTHORS`); kampanye terkoordinasi 17 Agustus 2026: 30 tweet, 22 akun (`fa.coordinated_campaign_mask()`, daftar di `outputs/tables/framing_coordinated_campaign_ids.csv`) |
| Uji | Fisher exact per kategori, koreksi Holm per dimensi; CI Wilson 95% |
| Perbandingan | Sukoharjo vs Karo-sebelum per platform; Karo sebelum vs sesudah per platform; X vs YouTube per kasus |
| Konsistensi pergeseran (RQ3) | deskriptif, ambang ≥ 5 poin persentase |
| Reliabilitas | intra-coder, 40 dokumen: κ 0,67 (frame) sampai 1,00 (relevansi) |

## Integrasi RQ3 dengan Person 2 dan 3

Bagian 10 notebook membaca `outputs/tables/topic_assignments.csv` (Person 2; atau `$P2_TOPIC_CSV`) dan `outputs/tables/sentiment_stance.csv` (Person 3; atau `$P3_LABELS_CSV`) bila ada. Formatnya: CSV dengan `doc_id` ditambah kolom label (`topic`, `sentiment`, `stance`).

Untuk topik Person 2, bagian 10 menghitung dua hal:
- **Konvergensi per dokumen** → `framing_topic_convergence.csv`: apakah dokumen di topik tertentu lebih sering mendapat kode framing yang sepadan.
- **Triangulasi skala korpus** → `framing_topic_triangulation.csv`: pola antarstrata topik vs kode framing.

Pemetaan topik ke kode (`TOPIC_MAP` di notebook) dibuat dari label topik dan perlu dikonfirmasi Person 2.

`fa.load_topics()` memperbaiki 2.003 baris di versi `topic_assignments.csv` per 30 Nov 2026. Di baris itu (topik 2, 22, 23, 24, yang labelnya mengandung koma), seluruh isi baris tersimpan sebagai satu kolom. Pembacaan `pd.read_csv` biasa akan kehilangan keempat topik tersebut.

**Catatan untuk semua analisis X:**
- Akun `a18a76622c79b435` adalah bot AI (21 balasan di populasi Karo X).
- Ada 30 tweet kampanye terkoordinasi pada 17 Agustus 2026: template pujian sanksi BGN terhadap SPPG, 22 akun, semuanya 0 like. Sebanyak 26 di antaranya masuk `v_sentiment`, `v_stance`, `v_rq2`, dan `v_topic`. Daftar `doc_id`-nya ada di `outputs/tables/framing_coordinated_campaign_ids.csv`.

Keduanya sebaiknya dikeluarkan dari analisis sentimen, stance, dan statistik deskriptif, atau setidaknya diuji sebagai sensitivitas.
