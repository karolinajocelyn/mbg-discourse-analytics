# Desain TK-3 Person 2 — Topic Modeling

Tanggal: 2026-11-29 · Deadline TK-3: 2 Desember 2026, 23:59 WIB
Sumber tugas: `TK3_KCSA.docx` bagian 2.2. Data: `processed/latest/` (run `20261028T033849Z`, sudah divalidasi Person 1).

## 1. Tujuan dan alasan

Mengidentifikasi tema utama diskusi publik tentang kasus keracunan MBG, lalu membandingkan tema
**Sukoharjo (2025) vs Karo (2026)** (RQ1) dan **X vs YouTube** (RQ3), termasuk pergeseran tema Karo
sebelum/sesudah laporan kesehatan 8 Sep 2026. Hasilnya dipakai di Discussion bersama sentimen/stance
(Person 3) dan framing (Person 4), jadi `topic` per `doc_id` harus bisa di-join ke hasil mereka.

**Goals**
- Satu set topik yang sama untuk semua kelompok, supaya perbandingan antarkasus/antarplatform sah.
- Pemilihan metode yang terjustifikasi: BERTopic (utama) vs LDA (pembanding) dengan metrik yang sama.
- Topik dilabeli manual dan terdokumentasi; noise ditandai.
- Semua bisa dijalankan ulang (seed tetap, config tercatat, embedding di-cache).

**Non-goals**
- Mengulang preprocessing TK-2 (pakai `text_clean` / `text_topic` apa adanya).
- Membandingkan beberapa model embedding.
- Tren waktu Sukoharjo (data hampir seluruhnya di fase awal: X 411/422, YT 1.037/1.199).
- Uji statistik formal per topik (cukup proporsi + selisih poin persen).

**Anti-goals** (gagal walau kodenya jalan)
- Topik yang ternyata cuma memisahkan "dokumen Karo" vs "dokumen Sukoharjo" berdasarkan nama lokasi,
  bukan tema.
- Perbandingan memakai jumlah absolut (YT Karo ≈ 10× Sukoharjo di `v_topic`).
- Teks dokumen (meski sudah dimasking) ter-commit ke repo publik.

## 2. Data

`processed/latest/views/v_topic.parquet` (14.946 dokumen; sudah bebas duplikat, emoji-only, low-content,
dan YT maks. 200 komentar/video).

| sel | n | median token `text_clean` |
|---|---:|---:|
| X Karo | 1.438 | 32 |
| X Sukoharjo | 422 | 22 |
| YT Karo | 11.887 | 11 |
| YT Sukoharjo | 1.199 | 11 |

Kolom yang dipakai: `doc_id`, `platform`, `kasus`, `doc_type`, `video_id`, `video_weight`,
`video_thread_capped`, `segmen`, `phase`, `day`, `after_health_report`, `text_clean`, `text_topic`, `n_tokens`.
Catatan Person 1 yang berlaku: `created_at` tz-naive bernilai UTC (pakai `segmen`/`day`/`date_wib`);
`after_health_report` NA untuk Sukoharjo.

## 3. Pendekatan yang dipertimbangkan

| Pendekatan | Untung | Rugi | Keputusan |
|---|---|---|---|
| **A. BERTopic satu model gabungan, dilatih pada sampel seimbang, LDA sebagai pembanding** | Topik konsisten lintas kelompok; embedding tahan teks pendek, slang, code-mixing | Langkah tambahan untuk balancing | **Dipilih** |
| B. BERTopic terpisah per kasus/platform lalu topik dicocokkan | Tema khas tiap kelompok lebih tajam | Pencocokan manual antar-model sulit dipertanggungjawabkan; lebih lama | Ditolak |
| C. LDA saja | Paling sederhana | Komentar YT median 11 token → ko-okurensi kata jarang, topik cenderung kabur | Ditolak sebagai utama, dipakai sebagai pembanding |

Person 2 memilih A, dengan LDA dirancang sebagai pembanding agar pemilihan metode di laporan berbasis bukti.

## 4. Pipeline

### 4.1 Persiapan korpus
- Muat `v_topic`. Catat ukuran per sel, distribusi `n_tokens`, dan berapa dokumen < 4 token (≈6% di YT).
- Sampel latih (`fit_sample`): **YT Karo diambil acak 3.000 dokumen** (seed 42, distratifikasi per `segmen`
  agar proporsi waktunya terjaga); tiga sel lain dipakai seluruhnya. Total ≈ 6.060. Kolom `in_fit_sample`
  disimpan.
- Pemeriksaan slang/code-mixing: tampilkan 30 token terbanyak di `text_topic` per sel yang tidak ada di kamus
  slang TK-2; cukup didokumentasikan (tidak mengubah preprocessing).

### 4.2 BERTopic (model utama)
- Embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` dari `text_clean`, dihitung
  **sekali untuk seluruh 14.946 dokumen**, di-cache ke `outputs/private/topic_embeddings.npy` (tidak di-commit).
- UMAP: `n_neighbors=15, n_components=5, min_dist=0.0, metric="cosine", random_state=42`.
- HDBSCAN: `min_cluster_size=30, metric="euclidean", cluster_selection_method="eom", prediction_data=True`.
- Representasi kata: `CountVectorizer` pada `text_topic` (sudah stem + stopword), `ngram_range=(1,2)`,
  `min_df=5`, ditambah **stopword khusus topik**: istilah program yang ada di hampir semua dokumen
  (mis. `mbg`, `makan`, `gizi`, `gratis`, `program`) dan **nama lokasi/kasus** (`karo`, `sukoharjo`,
  `berastagi`, nama sekolah). Daftar final ditentukan dari document frequency dan dicatat di config.
- Fit pada `fit_sample`, lalu `transform` ke seluruh korpus (embedding dari cache).
- Outlier (`-1`): `reduce_outliers(strategy="embeddings", threshold=0.3)` (keputusan Claude). Hanya dokumen
  yang cukup mirip dengan suatu topik yang dipindahkan, sisanya tetap outlier. Tujuannya supaya komentar sangat
  pendek tidak dipaksa masuk topik. Laporkan % outlier sebelum & sesudah; threshold dicatat di config. Kolom
  `topic_raw` (sebelum reduksi) dan `topic` (sesudah) sama-sama disimpan.
- Penggabungan topik: setelah membaca topik, gabungkan topik yang jelas sama temanya via `merge_topics`;
  setiap penggabungan dicatat (dari → ke, alasan). Jumlah topik tidak dipaksa (`nr_topics=None`).
- Cek anti-goal (keputusan Claude): `text_clean` tetap dipakai apa adanya untuk embedding (sama dengan
  Person 3), padahal ±20% dokumen Sukoharjo memuat "sukoharjo" dan ±6% dokumen Karo memuat "karo". Jadi
  untuk tiap topik dihitung **komposisi kasus** dan **% dokumen yang memuat nama lokasi** (dari `text_clean`,
  bukan dari kata kunci). Topik yang > 90% satu kasus *dan* > 50% dokumennya memuat nama lokasi ditandai.
  Kalau ada ≥ 3 topik bertanda, embedding dihitung ulang dari `text_clean` yang nama lokasinya dimasking
  (`[LOKASI]`), dan keputusan itu dicatat.

### 4.3 LDA (pembanding)
- `gensim` LdaModel pada token `text_topic` dari **`fit_sample` yang sama**.
- Dictionary: `filter_extremes(no_below=5, no_above=0.5)`; stopword khusus topik yang sama dengan 4.2.
- Sweep `k ∈ {5, 10, 15, 20, 25, 30}` (`passes=10, random_state=42`); pilih k dengan c_v tertinggi.
  Jalankan juga sekali dengan **k = jumlah topik final BERTopic** agar perbandingan setara.

### 4.4 Perbandingan BERTopic vs LDA
Semua metrik dihitung dengan kode yang sama, pada 10 kata teratas per topik:
- Coherence **c_v** dan **NPMI** (gensim `CoherenceModel`, korpus referensi = token `text_topic` seluruh `v_topic`).
- **Topic diversity**: proporsi kata unik di 25 kata teratas semua topik.
- **Interpretabilitas**: Person 2 menilai tiap topik "bisa dilabeli jelas / samar / noise" dari kata kunci +
  5 dokumen contoh. Laporkan % topik yang bisa dilabeli jelas.

Aturan keputusan: model dengan % topik yang bisa dilabeli jelas lebih tinggi dipilih; coherence/diversity
dipakai sebagai penguat. Perkiraan awal: BERTopic menang. Kalau ternyata LDA menang, analisis komparatif
(4.6) dijalankan dengan LDA (topik = argmax distribusi topik dokumen) dan alasannya ditulis di laporan.

### 4.5 Interpretasi topik (AI-assisted, difinalkan Person 2)
Sesuai TK-3 §3.3 ("tidak boleh hanya mengandalkan label topik yang dihasilkan secara otomatis"):
Claude membuat **draf** (penilaian jelas/samar/noise untuk BERTopic *dan* LDA, usulan merge, label, kategori);
Person 2 membaca kata kunci + dokumen contoh lalu mengoreksi dan memfinalkan. Notebook **berhenti** di titik ini:
bagian setelahnya membaca `outputs/private/topic_labels_review.csv` dan menolak jalan kalau kolom `label_final`
masih kosong. Kolom file review: `model, topic, keywords, label_draf, kategori_draf, nilai_draf, label_final,
kategori_final, nilai_final, merge_ke, relevan_rq, is_noise, catatan_reviewer`. Penggunaan AI untuk draf label
dinyatakan di laporan (TK-3 §5, Integritas Akademik).

Untuk tiap topik model terpilih: 10 kata kunci, 5 dokumen representatif (dari BERTopic
`get_representative_docs` + 5 sampel acak), label manual Bahasa Indonesia, deskripsi singkat, kategori
panduan (keamanan/kualitas makanan, kondisi korban, tanggung jawab penyelenggara, pengawasan/evaluasi,
kompensasi, dukungan/kritik MBG, lainnya), `relevan_rq` (ya/tidak), `is_noise`.

### 4.6 Analisis komparatif
Proporsi = jumlah dokumen topik / jumlah dokumen kelompok (outlier sisa ditampilkan sebagai baris sendiri;
topik noise tetap dihitung tapi ditandai).
- **Kasus × platform** (4 sel): proporsi tiap topik. Untuk YouTube, tampilkan juga **proporsi makro per video**
  (pakai `video_weight`).
- **Bersama vs dominan**: topik "bersama" jika ≥ 3% di kedua kasus; "dominan Karo/Sukoharjo" jika selisih
  ≥ 5 poin persen dan rasio ≥ 2×. Dilakukan per platform.
- **Karo per waktu**: proporsi per `segmen` S1–S5 per platform (S2 X Karo hanya 20 dokumen → ditandai tipis),
  dan **sebelum vs sesudah 8 Sep** (`after_health_report`).
- **Sukoharjo**: dibandingkan per kasus saja (tanpa tren waktu), disebutkan sebagai keterbatasan.

### 4.7 Sensitivitas
- **Parameter**: grid `n_neighbors ∈ {5, 15}` × `min_cluster_size ∈ {15, 30}` (embedding cache yang sama).
  Per konfigurasi: jumlah topik, % outlier, c_v, diversity, dan kesamaan penugasan topik dengan konfigurasi
  utama (Adjusted Rand Index). Konfigurasi utama tetap 15/30 kecuali hasilnya jelas buruk.
- **Data**: proporsi 4.6 dihitung ulang tanpa video ber-flag `video_thread_capped` (13 di korpus, 10 di
  antaranya ada di `v_topic`) (tanpa melatih ulang model).

### 4.8 Visualisasi (`outputs/figures/`)
- `topic_intertopic_map.png`: peta 2D topik (UMAP 2D dari embedding rata-rata topik, ukuran = jumlah dokumen),
  dibuat dengan matplotlib agar tidak butuh plotly/kaleido.
- `topic_keywords_bar.png`: bar c-TF-IDF kata kunci per topik relevan.
- `topic_prevalence_heatmap.png`: topik × 4 sel (kasus × platform).
- `topic_prevalence_case_platform.png`: bar perbandingan topik bersama/dominan.
- `topic_trends_karo.png`: tren proporsi topik Karo per segmen, per platform.
- `topic_karo_before_after.png`: sebelum vs sesudah 8 Sep.
- `topic_model_comparison.png`: BERTopic vs LDA (c_v, NPMI, diversity, % bisa dilabeli).

## 5. Output dan struktur file

| File | Isi | Commit? |
|---|---|---|
| `notebooks/03_topic_modeling.ipynb` | seluruh pipeline, bisa dijalankan dari atas | ya (output di-strip) |
| `config/topic_modeling.yaml` | semua parameter, seed, ukuran sampel, stopword khusus | ya |
| `outputs/private/topic_assignments.csv` | `doc_id, platform, kasus, segmen, after_health_report, in_fit_sample, topic_raw, topic, topic_prob` | **tidak** (doc_id bisa dilacak ke post/akun; TK-3 §4.9 & §5 Etika). Dibagikan ke Person 3/4 lewat Drive |
| `outputs/tables/topic_info.csv` | topik, ukuran, 10 kata kunci, label, kategori, relevan_rq, is_noise | ya |
| `outputs/tables/topic_prevalence_*.csv` | proporsi per kelompok, per video, sensitivitas tanpa capped | ya |
| `outputs/tables/topic_model_comparison.csv`, `topic_lda_k_sweep.csv`, `topic_sensitivity.csv`, `topic_merges.csv` | evaluasi | ya |
| `outputs/private/topic_representative_docs.csv` | dokumen contoh (berisi teks) | **tidak** |
| `outputs/private/topic_labels_review.csv` | draf + label final (berisi kutipan dokumen) | **tidak**; versi tanpa kutipan masuk `topic_info.csv` |
| `outputs/private/topic_embeddings.npy`, model tersimpan | cache | **tidak** |
| `reports/03_topic_modeling.md` | draf Metodologi & Hasil untuk laporan | lokal (sesuai README) |

Dependensi baru, sebagai grup opsional `analysis` di `pyproject.toml`: `bertopic`, `sentence-transformers`,
`gensim`, `matplotlib` (torch versi CPU ikut otomatis). Jalan di CPU laptop; Colab tidak wajib.

Branch: `tk3/person2-topic-modeling` dibuat dari `origin/tk3/person1-validation-descriptive` (keputusan Claude),
karena aturan gitignore `outputs/private/` dan `reports/` serta struktur `outputs/` baru ada di sana. Kalau branch
Person 1 sudah di-merge ke `master` sebelum mulai, pakai `master`.

## 6. Keputusan Person 2
- Model: BERTopic (utama) + LDA (pembanding), satu model gabungan dengan sampel seimbang.
- Label topik: draf AI, difinalkan Person 2 setelah membaca dokumen; dinyatakan di laporan.
- Tidak ada tabel per dokumen di repo; hanya agregat.

## 7. Keputusan Claude (bisa dikoreksi)
- Ukuran sampel YT Karo 3.000 dan stratifikasi per segmen.
- Nama lokasi/kasus masuk stopword representasi (cegah topik "lokasi").
- Grid sensitivitas 2×2 dipertahankan karena murah setelah embedding di-cache.
- Ambang "bersama" (≥ 3%) dan "dominan" (≥ 5 pp dan ≥ 2×).
- Peta antartopik dibuat ulang dengan matplotlib.
- Embedding dari `text_clean` apa adanya, dicek lewat komposisi kasus + % nama lokasi (4.2).
- Threshold reduksi outlier 0.3; outlier sisa tetap dilaporkan.
- Base branch = branch Person 1.
- Teks dokumen contoh hanya di `outputs/private/`.

## 8. Diserahkan ke builder
Hiperparameter kecil (`min_samples` HDBSCAN, `top_n_words`), gaya visual, pembagian notebook ke helper di
`src/topic_modeling/` bila notebook terlalu panjang, dan isi daftar stopword khusus dari data.
