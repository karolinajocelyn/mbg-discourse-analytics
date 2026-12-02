# MBG Discourse Analytics: Kasus Keracunan MBG di X dan YouTube (Sukoharjo 2025 vs Karo 2026)

Kode pengumpulan, preprocessing, dan analisis data untuk penelitian *Pergeseran Narasi Publik terhadap Program Makan
Bergizi Gratis (MBG)* (TK Analitika Media Sosial, Fasilkom UI). Pipeline mengambil unggahan X dan komentar YouTube
tentang dua kasus keracunan MBG (TK-2), lalu menganalisisnya dengan analitik deskriptif, topic modeling, sentimen &
stance, dan analisis framing (TK-3) untuk tiga pertanyaan penelitian:

- **RQ1**: tema, sentimen (emosi), dan sikap (stance) terhadap keberlanjutan program, Sukoharjo vs Karo.
- **RQ2**: atribusi tanggung jawab dan tuntutan publik, termasuk sebelum/sesudah laporan dampak kesehatan Karo.
- **RQ3**: perbedaan karakter diskusi X vs YouTube.

> **Data tidak ada di repo ini.** Isi post/komentar, ID akun, dan nama korban (anak di bawah umur) tidak boleh
> dipublikasikan, dan ketentuan X & YouTube tidak mengizinkan redistribusi konten mentah. Repo hanya berisi kode,
> konfigurasi, test dengan data sintetis, dan dokumentasi. Lihat [Data & etika](#data--etika).

---

## Alur end-to-end

```mermaid
flowchart LR
    subgraph COLLECT["1 · Pengumpulan (Python + requests)"]
        direction TB
        XA["X API v2<br/>GET /2/tweets/counts/all<br/>x_counts.py"]
        XB["X API v2<br/>GET /2/tweets/search/all<br/>x_collect.py"]
        XC["X API v2<br/>GET /2/tweets?ids=<br/>x_context.py"]
        YA["YouTube Data API v3<br/>search.list + videos.list<br/>youtube_collect.py discover"]
        YB["YouTube Data API v3<br/>commentThreads.list + comments.list<br/>youtube_collect.py comments"]
        YC["flatten + hash author<br/>youtube_collect.py flatten"]
        YA --> YB --> YC
    end

    subgraph RAW["2 · Penyimpanan mentah (read-only)"]
        direction TB
        R1["x/counts/*.json"]
        R2["x/raw/*.jsonl<br/>1 baris = 1 halaman respons"]
        R3["x/context/x_context.jsonl"]
        R4["youtube/*.csv<br/>kandidat video + komentar"]
    end

    subgraph PREP["3 · Preprocessing (pandas, Sastrawi) · python -m anmedsos_prep run"]
        direction TB
        P1["load + validasi skema<br/>dedup ID"]
        P2["window 45 hari WIB<br/>relevansi video & tweet<br/>bahasa"]
        P3["pseudonimisasi akun<br/>mask mention & nama korban"]
        P4["text_clean · text_topic · dup_key"]
        P5["flag duplikat & kualitas<br/>fitur waktu, kata kunci RQ2,<br/>bobot cakupan"]
        P6["QA otomatis + manifest"]
        P1 --> P2 --> P3 --> P4 --> P5 --> P6
    end

    subgraph OUT["4 · processed/latest/ (Parquet + CSV)"]
        direction TB
        O1["corpus_all"]
        O2["views/v_volume · v_sentiment<br/>v_stance · v_topic · v_rq2"]
        O3["attrition_log · qa_report<br/>manifest · data_dictionary"]
    end

    XA --> R1
    XB --> R2
    XC --> R3
    YC --> R4
    R1 & R2 & R3 & R4 --> P1
    P6 --> O1 & O2 & O3
```

---

## Struktur repo

```
config/                 pipeline.yaml (semua konstanta), aturan relevansi, kata kunci RQ2, kamus slang, stopword
src/anmedsos_prep/      paket preprocessing (load, scope, text, dedup, quality, features, corpus, qa, cli)
tests/                  pytest + proyek mini sintetis (tanpa data asli)
notebooks/eda_qa.ipynb  EDA, hanya membaca processed/latest/
notebooks/01_*, 02_*    TK-3: validasi data & analitik deskriptif
notebooks/03_*          TK-3: topic modeling BERTopic + LDA pembanding
notebooks/04_*, 05_*    TK-3: analisis sentimen & deteksi stance
notebooks/06_*          TK-3: analisis framing (coding manual) + triangulasi dengan topik dan stance
src/topic_modeling/     paket topic modeling (data, metrik, BERTopic, LDA, review label, plot); config/topic_modeling.yaml
src/sentiment_stance/   sampel anotasi, inferensi, fine-tune, evaluasi, pembanding Gemini (README sendiri)
src/framing/            sampel framing, analisis statistik, pembuat notebook 06 (README sendiri)
src/report_figures/     diagram & chart gabungan laporan (outputs/figures/report_d*.png)
outputs/tables/         TK-3: tabel agregat (angka saja, tanpa teks)
outputs/figures/        TK-3: gambar per analisis + gambar gabungan laporan
outputs/validation/     laporan validasi dataset
outputs/framing/        codebook framing v1.0, log sampling, daftar doc_id sampel (tanpa teks)
outputs/sentiment_stance/  pedoman anotasi v1.1, log sampling & anotasi
outputs/private/        berisi teks / ID per dokumen: TIDAK di-commit (dibagikan lewat Drive tim)
reports/                draf tulisan laporan (lokal, tidak di-commit)
x/                      collector X: x_counts.py, x_collect.py, x_context.py, x_verify.py, x_inspect.py, x_pilot.py
                        + LOG_PENGUMPULAN_X.md (perintah & versi skrip yang benar-benar dijalankan)
youtube/               collector YouTube (dipakai untuk kedua kasus): youtube_collect.py, make_candidates_all.py
preprocessing_plan.md                  rencana, temuan profiling data, keputusan D2-D17, keterbatasan
```

---

## 1. Pengumpulan data

Butuh kredensial sendiri. Simpan sebagai environment variable, **jangan** ditulis ke file atau di-commit.

```powershell
$env:X_BEARER_TOKEN = "..."     # X API (akses full-archive search, pay-per-use)
$env:YT_API_KEY = "..."         # YouTube Data API v3
$env:HASH_SALT = "..."          # salt rahasia tim untuk pseudonimisasi
```

### X (jalankan dari folder `x/`)

| Langkah | Perintah | Endpoint | Catatan |
|---|---|---|---|
| Volume per hari | `python x_counts.py` | `GET /2/tweets/counts/all` | Ditagih per request; dipakai untuk menentukan batas per segmen dan menghitung bobot cakupan |
| Tarik post | `python x_collect.py --only XS1,XK1b` | `GET /2/tweets/search/all` | Window 45 hari dibagi 5 segmen × 9 hari; batas post per segmen; `max_results` ≤ 500; pagination `next_token`; 429 → tunggu 60 detik; error lain → berhenti agar saldo tidak terbuang; tanpa expansions |
| Segmen padat | `python x_collect.py --only XS1 --days 0-2 --tag S1a --cap 80` | sama | Hasil X urut dari terbaru, jadi segmen yang mentok dipecah per hari |
| Konteks reply/quote | `python x_context.py` | `GET /2/tweets?ids=` | Hanya ID induk/kutipan yang belum ada di `raw/`, maks. 100 ID per request |
| Verifikasi | `python x_verify.py XS1 XS2` | (offline) | Bandingkan post terambil vs counts per hari |
| Uji kueri | `python x_pilot.py` | `GET /2/tweets/search/all` | Pilot 30 post per kueri; hasilnya tidak dipakai di data akhir |

Kueri (semua `-is:retweet`): XS1 lokasi Sukoharjo + istilah program, XS2 ayam kurang matang + program,
XK1b lokasi Karo + istilah program, XK2b nama korban/RSCM + istilah kasus. XS3/XK3 (gejala generik) hanya diambil
counts-nya. Definisi lengkap ada di `x/x_collect.py`. Setiap respons disimpan utuh sebagai satu baris JSONL di
`x/raw/x_<kasus>_<kueri>_<segmen>.jsonl`. Urutan perintah, opsi, dan versi skrip yang dipakai untuk tiap file
tercatat di [x/LOG_PENGUMPULAN_X.md](x/LOG_PENGUMPULAN_X.md).

### YouTube

Script menulis ke `raw/` dan `interim/` di folder tempat ia dijalankan, jadi jalankan dari folder data tiap kasus
(Sukoharjo: `youtube/sukoharjo/`). Kueri YS1–YS4 (Sukoharjo) dan YK1–YK7 (Karo) ada di `youtube/youtube_collect.py`.

```powershell
cd youtube\sukoharjo
python ..\youtube_collect.py discover --dry-run      # rencana kuota
python ..\youtube_collect.py discover                # search.list + videos.list per kueri x segmen -> interim/yt_candidates.csv
# (tim memberi label relevan=y/n di yt_candidates.csv untuk memilih video yang ditarik komentarnya)
python ..\youtube_collect.py comments --max-pages 5  # commentThreads.list (100 thread/halaman) + comments.list untuk reply
python ..\youtube_collect.py flatten                 # -> interim/yt_comments.csv, author di-hash (butuh HASH_SALT)
```

Kuota dihitung sendiri oleh script dan berhenti di `--quota-limit` (default 6.000 dari 10.000 unit/hari).
Komentar ditarik dengan urutan `relevance`, maks. 5 halaman per video (500 thread) dan semua reply, untuk video
dengan ≥ 5 komentar. Video yang file raw-nya sudah ada dilewati (`--force` untuk menimpa).

**Scrape ulang Karo (2026-10-27).** Supaya relevansi tidak bergantung pada label manual, komentar **semua** kandidat
Karo ditarik, lalu relevansi ditentukan aturan judul di preprocessing:

```powershell
python ..\make_candidates_all.py                     # salinan kandidat dengan relevan=y untuk semua video
python ..\youtube_collect.py --candidates interim/yt_candidates_all.csv comments
python ..\youtube_collect.py flatten --comments-csv interim/yt_comments_all.csv
```

Riwayat tarik YouTube: Sukoharjo 20–22 Oktober 2026 (log: `interim/yt_collection_log.csv`); Karo batch awal
2026-10-21 dan batch scrape ulang 2026-10-27 (terlihat di kolom `collected_at`).

---

## 2. Preprocessing

### Setup (sekali)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e .
nbstripout --install --attributes .gitattributes   # output notebook tidak ikut ter-commit
copy config\victim_names.example.txt config\victim_names.txt   # lalu isi pola nama korban (tidak di-commit)
```

### Letakkan data mentah

Path diatur di `config/pipeline.yaml` (`paths`). Defaultnya:

```
x/raw/*.jsonl  x/counts/*.json  x/context/x_context.jsonl
youtube/yt_candidates.csv  youtube/yt_comments_all.csv                       (Karo)
youtube/sukoharjo/interim/yt_candidates.csv  .../yt_comments.csv             (Sukoharjo)
```

### Jalankan

```powershell
$env:HASH_SALT = "..."                       # wajib; pipeline berhenti bila kosong
pytest                                       # 42 test, data sintetis
python -m anmedsos_prep check                # konstanta config == konstanta collector
python -m anmedsos_prep run                  # -> processed/<run_id>/ dan processed/latest/
```

Atau sekaligus: `.\run.ps1`. Run penuh butuh sekitar 1 menit. Input dan config yang sama menghasilkan output yang
identik byte per byte (kecuali `manifest.json`, yang memuat waktu run). Hal ini diuji di `tests/test_pipeline.py`.

### Apa yang dilakukan pipeline

| Tahap | Isi | Modul |
|---|---|---|
| Load & validasi | Nama file X harus sesuai pola; ID dibaca sebagai string; reply YouTube tanpa induk, video tak dikenal, dan ID duplikat ⇒ error | `load_x`, `load_youtube` |
| Dedup ID | Satu baris per tweet (gabungan kueri, metrik dari file terbaru) | `dedup` |
| Window | 45 hari sejak insiden (WIB); flag `in_window` collector YouTube wajib sama | `scope.add_time` |
| Relevansi video | Aturan judul yang sama untuk kedua kasus: `inti`, `inti_hari_awal`, `sub_kontroversi`, `tidak` (`config/relevance_rules.yaml`) | `scope.video_relevance` |
| Relevansi tweet | `keyword_case`, `incident_early` (XS2, hari 0–8), `rscm_late` (XK2b), `thread_context`, `ambiguous`, `none` | `scope.text_relevance` |
| Privasi | `author_id` X → `sha256(salt+id)[:16]`; mention → `@user`; nama korban → `[KORBAN]` | `pseudonymize`, `text` |
| Teks | `text_clean` (NFKC, zero-width, URL, mention, timestamp video; emoji & tanda baca tetap), `text_topic` (slang, stopword dengan negasi dipertahankan, stem Sastrawi), `dup_key` | `text` |
| Flag | duplikat lintas akun, self-repeat, copypasta, share judul berita, emoji-only, low-content, spam, akun hiperaktif | `dedup`, `quality` |
| Fitur | segmen S1–S5, fase, sebelum/sesudah laporan kesehatan, kata kunci RQ2, engagement persentil, bobot cakupan X, sampel topik ≤ 200/video, fitur kedalaman argumentasi | `features` |
| View | `v_volume` ⊃ `v_sentiment` ⊃ `v_stance` ⊃ `v_topic`, `v_rq2` | `corpus` |
| QA | Run gagal bila: `doc_id` ganda, di luar window, ID akun asli, mention/nama korban tersisa, sel kasus × platform kosong, attrition tidak rekonsiliasi, daftar video kena batas berubah, konstanta beda dengan collector | `qa` |

### Output (`processed/latest/`)

| File | Isi |
|---|---|
| `corpus_all.parquet` / `.csv` | semua dokumen in-window non-kosong + semua flag (kamus: `data_dictionary.md`) |
| `views/v_*.parquet` | subset siap pakai per analisis, + `video_weight` untuk proporsi makro per video |
| `x_clean.parquet`, `yt_clean.parquet` | korpus per platform |
| `attrition_log.csv` | jumlah baris sebelum/sesudah tiap tahap per platform × kasus |
| `qa_report.md` | status QA, volume per segmen/fase, cakupan, dominasi video, distribusi relevansi, contoh transformasi teks |
| `video_relevance.csv` | tingkat relevansi tiap video kandidat + pola aturan yang cocok (judul dimask) |
| `coverage_x*.csv` | cakupan X per kueri × hari vs counts |
| `emoji_only.csv` | komentar tanpa huruf (sinyal sentimen) |
| `manifest.json` | sha256 tiap file input, versi library, commit git, fingerprint salt (bukan salt-nya), isi config |

### Memakai view & analisis sensitivitas

```python
import pandas as pd
from anmedsos_prep.config import load_config
from anmedsos_prep.corpus import view

cfg = load_config("config/pipeline.yaml")
c = pd.read_parquet("processed/latest/corpus_all.parquet")
stance = view(c, "v_stance", cfg)                          # analisis utama
no_cap = view(c, "v_stance", cfg, exclude_capped=True)     # D12: tanpa 13 video yang kena batas 500 thread
with_sub = view(c, "v_stance", cfg, include_sub=True)      # D14: + sub-kontroversi (Karo saja)
ctx = view(c, "v_stance", cfg, require_context=True)       # D16: reply/quote X yang konteksnya tersedia
```

> `created_at` di Parquet tersimpan tanpa zona waktu, tetapi nilainya **UTC**. Pakai `date_wib` / `day` / `segmen` /
> `phase`, atau `tz_localize("UTC")` sebelum konversi.

---

## 3. Analisis TK-3 (reproduksi)

Bagian ini menjelaskan cara menghasilkan ulang semua tabel dan gambar laporan TK-3 dari `processed/latest/`.
Pipeline TK-2 tidak perlu dijalankan ulang bila folder `processed/` sudah tersedia (dari Drive tim). Dalam kondisi itu,
`HASH_SALT` dan `config/victim_names.txt` juga tidak dibutuhkan.

```mermaid
flowchart LR
    D["processed/latest/<br/>corpus_all + 5 view"]
    N1["01 validasi data"] --> N2["02 deskriptif"]
    D --> N1
    D --> N3["03 topic modeling"]
    D --> N4["04 sentimen"] --> N5["05 stance"]
    D --> N6["06 framing"]
    N3 -- "topic_assignments.csv" --> N5
    N3 -- "topic_assignments.csv" --> N6
    N5 -- "sentiment_stance_for_person4.csv" --> N6
    N6 -- "framing_coordinated_campaign_ids.csv<br/>(sudah di-commit)" --> N4
    N2 & N3 & N5 & N6 --> F["src/report_figures<br/>gambar gabungan laporan"]
```

### 3.1 Lingkungan

| Komponen | Versi yang dipakai | Catatan |
|---|---|---|
| Python | 3.11 (01–03, Windows), 3.14 (04–05, macOS arm64), 3.12 dan 3.9 (06, hasil tabel identik) | `requires-python >= 3.10` |
| Dependensi inti | `pip install -r requirements.lock` lalu `pip install -e .` | pandas, numpy, pyarrow, matplotlib, nbformat |
| Topic modeling | `pip install -e ".[analysis]"` | bertopic, sentence-transformers, umap-learn, hdbscan, gensim, scikit-learn |
| Sentimen & stance | `pip install -r src/sentiment_stance/requirements.txt` | torch 2.15, transformers 5.24, scikit-learn, scipy, statsmodels |
| Framing | `pip install -r src/framing/requirements.txt` | scipy, scikit-learn, seaborn, openpyxl |
| Notebook tanpa UI | `pip install nbconvert` | dipakai untuk semua perintah `jupyter nbconvert` di bawah |

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e ".[analysis]"
pip install -r src/sentiment_stance/requirements.txt -r src/framing/requirements.txt
pip install nbconvert
```

### 3.2 Variabel lingkungan dan file input

| Variabel | Default | Fungsi |
|---|---|---|
| `ANMEDSOS_PROCESSED` | `processed/latest` | folder keluaran pipeline TK-2 yang dibaca semua notebook |
| `P2_TOPIC_CSV` | 05: `outputs/private/topic_assignments.csv`; 06: `outputs/tables/topic_assignments.csv` | topik per `doc_id` dari notebook 03; **set ke `outputs/private/topic_assignments.csv` sebelum menjalankan 06** |
| `P3_LABELS_CSV` | `outputs/tables/sentiment_stance.csv` | label sentimen & stance per `doc_id` dari 04–05; **set ke `outputs/private/sentiment_stance/sentiment_stance_for_person4.csv` sebelum menjalankan 06** |
| `FRAMING_XLSX`, `RECODE_XLSX` | `outputs/private/framing/…` | hasil coding manual framing dan recode reliabilitas |
| `GEMINI_API_KEY` | (tidak ada) | hanya untuk pembanding Gemini; **jangan** ditulis ke file repo |

File berikut berisi teks atau ID per dokumen, sehingga **tidak di-commit**. File ini dibagikan lewat Drive tim dan
diletakkan di `outputs/private/`:

| File | Dibuat oleh | Dipakai oleh |
|---|---|---|
| `topic_assignments.csv`, `topic_review.csv`, cache embedding | 03 (review label manual) | 05, 06 |
| `sentiment_stance/annotation_sample.csv`, `annotation_labels.csv` | `make_sample.py` + anotasi | 04, 05 |
| `sentiment_stance/scores_*.parquet`, `oof_stance_indobertweet.csv` | `predict.py`, `finetune.py` | 04, 05 |
| `sentiment_stance/sentiment_stance_for_person4.csv` | 05 | 06 (bagian 10c) |
| `sentiment_stance/gemini_labels.csv` | `gemini_label.py` | `compare_gemini.py` |
| `sentiment_stance/bot_authors.txt` | hash akun bot AI | uji sensitivitas 04, 05 |
| `framing/framing_coding_sheet_after_coding.xlsx`, `framing_recode_v2_diisi.xlsx` | coding manual | 06 |

### 3.3 Urutan eksekusi

Jalankan dari root repo. Semua notebook disimpan **tanpa output** (nbstripout); jalankan `--clear-output` sebelum commit.

| # | Perintah | Waktu (perkiraan) | Output utama |
|---|---|---|---|
| 1 | `jupyter nbconvert --to notebook --execute --inplace notebooks/01_data_validation.ipynb` | < 1 menit | `outputs/validation/validation_report.md`, `outputs/tables/validation_*.csv` |
| 2 | `jupyter nbconvert --to notebook --execute --inplace notebooks/02_descriptive_analytics.ipynb` | < 1 menit | `outputs/tables/desc_*.csv`, `outputs/figures/fig1–fig5*.png` |
| 3 | `jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 notebooks/03_topic_modeling.ipynb` | 15–20 menit (CPU), lalu review manual dan run ulang | `outputs/tables/topic_*.csv`, `outputs/figures/topic_*.png` |
| 4 | `python src/sentiment_stance/make_sample.py` | detik | sampel anotasi 500 dok (seed 20261201) |
| 5 | `python src/sentiment_stance/predict.py sentiment` lalu `… stance` | ±15 menit per model sentimen, ±60 menit NLI (Apple M1) | skor model per dokumen |
| 6 | `python src/sentiment_stance/finetune.py stance` | ±75 menit (CPU) | IndoBERTweet fine-tune, prediksi out-of-fold |
| 7 | `python src/sentiment_stance/gemini_label.py` lalu `python src/sentiment_stance/compare_gemini.py` | ±10 menit, butuh `GEMINI_API_KEY` | `outputs/tables/llm_vs_local_*.csv` |
| 8 | `python src/sentiment_stance/build_notebooks.py`, lalu eksekusi `04_sentiment_analysis.ipynb` **sebelum** `05_stance_detection.ipynb` | beberapa menit | `outputs/tables/sent_*.csv`, `stance_*.csv`, `outputs/figures/sent_fig*`, `stance_fig*` |
| 9 | set `P2_TOPIC_CSV` dan `P3_LABELS_CSV` (lihat 3.2), lalu `jupyter nbconvert --to notebook --execute --inplace notebooks/06_framing_analysis.ipynb` | < 1 menit | `outputs/tables/framing_*.csv`, `outputs/figures/framing_fig*.png` |
| 10 | `python src/report_figures/make_figures.py` | detik | `outputs/figures/report_d*.png` |

Tiga tahap melibatkan **kerja manual** yang hasilnya disimpan di `outputs/private/`: review label topik (langkah 3),
validasi label rujukan sentimen & stance (setelah langkah 4), dan coding framing pada sampel dari
`python src/framing/make_sample.py` (seed 20261129, sebelum langkah 9). Untuk mereproduksi angka laporan, pakai file
hasil kerja manual tersebut, jangan membuat ulang sampel atau label. Detail tiap alur ada di [src/sentiment_stance/README.md](src/sentiment_stance/README.md) dan
[src/framing/README.md](src/framing/README.md).

**Gerbang review topic modeling (notebook 03).** Run pertama melatih BERTopic dan LDA (embedding di-cache di
`outputs/private/`), menulis `outputs/private/topic_review.csv` (kata kunci, contoh dokumen, dan draf label), lalu
**berhenti** di sel gerbang. Reviewer mengisi `label_final`, `nilai_final` (jelas/samar/noise), `kategori_final`,
`merge_ke`, `relevan_rq`, `is_noise`, dan `catatan_reviewer` setelah membaca contoh dokumen. Run kedua memilih model,
menerapkan label, menghitung prevalensi, dan membuat gambar. Semua parameter beserta alasannya ada di
`config/topic_modeling.yaml`.

### 3.4 Parameter penting

| Analisis | Parameter | Lokasi |
|---|---|---|
| Waktu | 45 hari WIB; segmen S1–S5 = 9 hari; batas Karo 8 Sep 2026 (hari ke-26) | `config/pipeline.yaml` |
| Topic modeling | seed 42; `paraphrase-multilingual-MiniLM-L12-v2`; UMAP `n_neighbors` 5, 5 dim, cosine; HDBSCAN `min_cluster_size` 80, `min_samples` 5, `leaf`; sampel latih 3.000 YouTube Karo + 3 sel lain; outlier dipindah bila cosine ≥ 0,55; LDA k = 5–30 | `config/topic_modeling.yaml` |
| Sentimen | `mdhugol/indonesia-bert-sentiment-classification` (terpilih dari 3 kandidat berdasarkan macro-F1 dev) | `src/sentiment_stance/predict.py` |
| Stance | `indolem/indobertweet-base-uncased` fine-tune 5 epoch, lr 3e-5, batch 8, maks. 128 token, class-weighted CE, CV 5-fold; pembanding NLI `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` | `src/sentiment_stance/finetune.py` |
| Sampel evaluasi | 500 dok berstrata (125 per kasus × platform), dev 150 / test 350, seed 20261201 | `src/sentiment_stance/make_sample.py` |
| Pembanding LLM | `gemini-3.8-flash`, temperature 0, output JSON berskema, 20 dok per panggilan, system instruction = kalimat peran + `outputs/sentiment_stance/pedoman_anotasi.md` | `src/sentiment_stance/gemini_label.py` |
| Framing | 6 strata × 60 dok, pilot 30, recode 40, seed 20261129; Fisher exact + Holm per dimensi; CI Wilson 95% | `src/framing/make_sample.py`, `framing_analysis.py` |

### 3.5 Peta gambar dan tabel laporan

| Laporan | File | Sumber |
|---|---|---|
| Gambar 1.5.1, 3.1.1, 3.2.2 | `report_d1_framework.png`, `report_d2_timeline.png`, `report_d3_methods.png` | `src/report_figures/make_figures.py` |
| Gambar 4.2.1 | `fig2_daily_volume_45d.png` | notebook 02 |
| Gambar 4.3.1 | `topic_prevalence_heatmap.png` | notebook 03 |
| Gambar 4.3.2 | `report_d5_anger_vs_opposition.png` | `make_figures.py` dari `sent_x_stance_crosstab.csv`, `framing_stance_crosstab.csv` |
| Gambar 4.4.1, 4.6.1 | `stance_fig3_karo_trend.png`, `stance_fig1_confusion_matrix.png` | notebook 05 |
| Gambar 4.5.1 | `report_d8_shift_consistency.png` | `make_figures.py` dari `framing_shift_consistency.csv`, `sent_karo_before_after.csv`, `stance_karo_before_after.csv`, `topic_prevalence_karo_before_after.csv` |
| Gambar 4.6.2, 5.1.1 | `report_d7_triangulation.png`, `report_d6_shift.png` | `make_figures.py` (ringkasan angka dari tabel 4.3–4.6) |
| Tabel 3.2.1 | – | `src/sentiment_stance/gemini_label.py`, `outputs/sentiment_stance/anotasi_log.md` |
| Tabel 3.3.2 | `validation_counts_by_view.csv` | notebook 01 (lihat 3.6) |
| Tabel 4.2.1 | `desc_profile_counts.csv`, `desc_accounts_text.csv`, `desc_peaks_decay.csv`, `desc_karo_before_after.csv`, `desc_engagement_comparison.csv` | notebook 02 |
| Tabel 4.3.1 | `sent_dist_case_platform.csv`, `stance_dist_case_platform.csv`, `stance_prop_tests.csv`, `llm_vs_local_proporsi.csv`, `topic_prevalence_case_platform.csv` | notebook 03–05 |
| Tabel 4.4.1 | `framing_sukoharjo_vs_karo.csv`, `framing_before_after_karo.csv`, `stance_karo_before_after.csv`, `topic_prevalence_karo_before_after.csv` | notebook 03, 05, 06 |
| Tabel 4.5.1 | `framing_x_vs_youtube.csv`, `framing_relevan_jenis.csv`, `desc_accounts_text.csv`, `sent_dist_case_platform.csv`, `stance_dist_case_platform.csv`, `topic_prevalence_case_platform.csv` | notebook 02–06 |
| Tabel 4.6.1 | `topic_model_comparison.csv`, `topic_sensitivity.csv`, `sent_model_selection.csv`, `sent_test_metrics.csv`, `stance_model_selection.csv`, `stance_test_metrics.csv`, `llm_vs_local_summary.csv`, `framing_intracoder_kappa.csv` | notebook 03–06 |
| Tabel 4.6.2 | `framing_stance_crosstab.csv`, `framing_topic_convergence.csv`, `stance_by_topic.csv` | notebook 05, 06 |
| Tabel 4.6.3 | `stance_youtube_robustness.csv`, `sent_youtube_robustness.csv`, `topic_prevalence_case_platform_video.csv`, `topic_prevalence_case_platform_nocapped.csv`, `framing_campaign_sensitivity.csv`, `stance_sensitivity_inauthentic.csv` | notebook 03–06 |
| Lampiran A | `outputs/framing/codebook_framing.md` | coding manual |

Semua file tabel ada di `outputs/tables/` dan semua gambar di `outputs/figures/`.

### 3.6 Catatan reproduksibilitas

- **Versi data.** Analisis di laporan memakai run pipeline `20261028T033849Z`. Commit `fba78ea` (30 Nov 2026) kemudian
  menambah aturan relevansi yang membuang 6 tweet X Sukoharjo yang tidak relevan (Kalurahan Sukoharjo di Sleman,
  unggahan humas, katering non-MBG). Karena itu, menjalankan pipeline dari `master` menghasilkan X Sukoharjo 463
  dokumen (bukan 469), dan tabel `validation_*`/`desc_*` yang di-commit sudah memakai angka baru. Untuk angka persis
  laporan, jalankan pipeline pada commit sebelum `fba78ea`, atau ambil tabel 01–02 dari commit `32e2473`. Selisihnya
  hanya pada sel X Sukoharjo dan dibahas sebagai keterbatasan di laporan.
- **Topic modeling lintas OS.** Hasil identik bila dijalankan ulang di lingkungan yang sama (Windows, venv proyek).
  Di Linux/WSL dengan versi paket dan embedding yang sama, UMAP/HDBSCAN menghasilkan 24 topik (bukan 25), sehingga
  review label harus diulang. Gerbang review di notebook 03 menolak file review yang tidak cocok dengan model.
- **Model lokal.** Hash commit setiap model Hugging Face dicatat bersama prediksinya. Inferensi pada GPU/MPS dapat
  berbeda sangat kecil dari CPU.
- **LLM.** Label rujukan sentimen & stance (500 dok) diusulkan oleh Claude Opus 5.5 mengikuti pedoman v1.1, lalu
  divalidasi peneliti; teks prompt per batch tidak diarsipkan, jadi yang dapat direproduksi adalah pedomannya. Pembanding
  Gemini dijalankan dengan skrip (prompt lengkap di `gemini_label.py`), tetapi versi model API dapat berubah sehingga
  hasilnya bisa sedikit berbeda.
- **Konten tidak autentik.** Daftar `doc_id` kampanye terkoordinasi 17 Agustus 2026 ada di
  `outputs/tables/framing_coordinated_campaign_ids.csv`; hash akun bot AI disimpan di `outputs/private/` (tidak di-commit).

---

## Data & etika

- **Hanya konten publik.** Post X publik lewat API resmi; komentar YouTube publik lewat YouTube Data API.
  Tidak ada scraping, login, atau akses akun privat.
- **Minimalisasi data.** X: tanpa data profil akun dan tanpa expansions. YouTube: respons mentah (hanya di laptop
  tim) memuat nama tampilan, tetapi `flatten` hanya meneruskan hash `authorChannelId` ke CSV. Pipeline preprocessing
  membuang `author_id` X setelah di-hash.
- **Pseudonimisasi.** ID akun diganti `sha256(salt + id)[:16]`. Salt hanya ada di environment variable anggota tim;
  manifest hanya mencatat sidik jari `sha256(salt)[:8]`.
- **Perlindungan anak.** Nama korban (siswi di bawah umur) dimask `[KORBAN]` di semua teks dan judul video pada output.
  Pola namanya ada di `config/victim_names.txt`, yang tidak di-commit.
- **LLM eksternal hanya untuk sampel.** Teks 500 dokumen sampel evaluasi dikirim ke Anthropic (usulan label rujukan)
  dan Google (pembanding Gemini). Seluruh korpus diproses lokal dengan model open-source. Kunci API dibaca dari
  environment variable dan tidak pernah di-commit.
- **Tidak ada redistribusi.** Data mentah dan `processed/` dikecualikan lewat `.gitignore`. Untuk replikasi, data
  ditarik ulang dengan kredensial sendiri memakai collector di atas. Post yang sudah dihapus tidak akan ikut.

Keputusan desain (D2–D17), temuan kualitas data, dan keterbatasan lengkap ada di
[preprocessing_plan.md](preprocessing_plan.md).
