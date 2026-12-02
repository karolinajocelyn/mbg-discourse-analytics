# Topic Modeling TK-3 (Person 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Topik diskusi MBG dari `v_topic` (14.946 dokumen) dengan BERTopic (utama) dan LDA (pembanding), dilabeli
manual oleh Person 2, lalu dibandingkan antarkasus, antarplatform, dan antarwaktu (Karo).

**Architecture:** Logika yang bisa dites ada di paket kecil `src/topic_modeling/` (data, metrik, model, review,
plot). `notebooks/03_topic_modeling.ipynb` hanya merangkai fungsi-fungsi itu. Notebook punya **gerbang review**:
bagian 1 menulis draf label, lalu berhenti sampai Person 2 mengisi `label_final`; bagian 2 memakai label final.
Semua parameter ada di `config/topic_modeling.yaml`.

**Tech Stack:** Python 3.11 (`.venv`), pandas 3, BERTopic, sentence-transformers (CPU), UMAP, HDBSCAN, gensim,
matplotlib, pytest, nbconvert.

**Spec:** `docs/superpowers/specs/2026-11-29-topic-modeling-design.md`

## Global Constraints

- Branch `tk3/person2-topic-modeling`; commit kecil per task, pesan Bahasa Indonesia, diakhiri
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Seed **42** di semua komponen acak (sampel, UMAP, LDA).
- Sumber data: `processed/latest/views/v_topic.parquet`; teks embedding `text_clean`, teks kata/LDA `text_topic`.
- **Tidak ada teks dokumen dan tidak ada `doc_id` di file yang di-commit.** Semua yang per dokumen atau berisi
  kutipan masuk `outputs/private/` (sudah di-gitignore). Yang di-commit: `outputs/tables/topic_*.csv` (agregat),
  `outputs/figures/topic_*.png`, kode, config, notebook (output di-strip oleh nbstripout).
- Waktu: pakai `segmen`/`day`/`after_health_report`, jangan `created_at` (tz-naive, UTC).
- Perbandingan selalu dengan proporsi, tidak dengan jumlah absolut.
- Dependensi baru hanya di grup opsional `analysis` di `pyproject.toml`.
- Penamaan tabel `outputs/tables/topic_*.csv`, gambar `outputs/figures/topic_*.png`.

## Review Focus

1. **Sel kosong**: X Sukoharjo tidak punya dokumen di S2/S4. Topik tanpa dokumen di suatu kelompok harus muncul
   sebagai share 0, tidak hilang/NaN. → test `test_prevalence_fills_missing_topics_with_zero` (Task 3).
2. **Cache embedding basi**: kalau `v_topic` berubah (run TK-2 baru), cache lama tidak boleh dipakai diam-diam.
   → test `test_embed_cache_recomputes_when_doc_ids_change` (Task 4).
3. **Review belum selesai**: bagian 2 notebook jalan dengan `label_final` kosong atau `nilai_final` salah ketik.
   Harus gagal dengan pesan yang menyebut nomor topiknya. → `test_load_review_rejects_blank_and_invalid` (Task 6).
4. **Bobot video setelah filter**: proporsi tanpa video capped harus menghitung ulang `video_weight` di subset,
   bukan memakai bobot lama. → `test_video_weights_recomputed_on_subset` (Task 3).
5. **Topik final sedikit**: setelah merge bisa < 5 topik, UMAP 2D untuk peta antartopik gagal.
   → `test_intertopic_coords_few_topics_uses_pca` (Task 7).

---

## File Structure

| File | Tanggung jawab |
|---|---|
| `config/topic_modeling.yaml` | semua parameter (Task 1) |
| `src/topic_modeling/__init__.py` | kosong |
| `src/topic_modeling/config.py` | muat + validasi config |
| `src/topic_modeling/data.py` | muat `v_topic`, sampel latih, bobot video, cek lokasi |
| `src/topic_modeling/metrics.py` | diversity, coherence, prevalence, bersama/dominan, ARI |
| `src/topic_modeling/bertopic_model.py` | cache embedding, bangun/latih BERTopic, outlier |
| `src/topic_modeling/lda_model.py` | latih LDA, kata teratas, penugasan |
| `src/topic_modeling/review.py` | tabel review, gerbang label, merge |
| `src/topic_modeling/plots.py` | semua gambar |
| `tests/test_topic_*.py` | satu file per modul |
| `notebooks/03_topic_modeling.ipynb` | rangkaian analisis |
| `README.md` | bagian cara menjalankan topic modeling |
| `reports/03_topic_modeling.md` | draf laporan (lokal, gitignored) |

---

### Task 1: Dependensi, kerangka paket, config

**Files:**
- Modify: `pyproject.toml` (tambah grup `analysis`)
- Create: `config/topic_modeling.yaml`, `src/topic_modeling/__init__.py`, `src/topic_modeling/config.py`
- Test: `tests/test_topic_config.py`

**Interfaces:**
- Produces: `load_topic_config(path: str | Path = "config/topic_modeling.yaml") -> dict`; melempar `ValueError`
  bila kunci wajib hilang.

- [ ] **Step 1: Tambah grup opsional di `pyproject.toml`**

```toml
analysis = ["bertopic>=0.16", "sentence-transformers>=3.0", "umap-learn>=0.5", "hdbscan>=0.8.33",
            "gensim>=4.3", "scikit-learn>=1.4", "matplotlib>=3.8", "nbconvert>=7", "ipykernel>=6"]
```

- [ ] **Step 2: Pasang dan cek import**

Run: `.venv/Scripts/python.exe -m pip install -e ".[analysis]"` lalu
`.venv/Scripts/python.exe -c "import bertopic, gensim, umap, hdbscan, sentence_transformers, pandas; print(pandas.__version__)"`
Expected: tercetak `3.x` tanpa error. Kalau resolver menurunkan pandas ke < 3 atau gensim gagal build di
Python 3.11/numpy 2, **berhenti dan laporkan** (jangan ubah constraint `pandas>=3.0` proyek).

- [ ] **Step 3: Tulis `config/topic_modeling.yaml`**

```yaml
seed: 42
data: {processed_dir: processed/latest, view: v_topic}
fit_sample: {yt_karo_n: 3000, stratify: segmen}
embedding:
  model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
  batch_size: 64
  cache: outputs/private/topic_embeddings.npz
umap: {n_neighbors: 15, n_components: 5, min_dist: 0.0, metric: cosine}
hdbscan: {min_cluster_size: 30, metric: euclidean, cluster_selection_method: eom, prediction_data: true}
vectorizer: {ngram_range: [1, 2], min_df: 5}
extra_stopwords: [mbg, makan, gizi, gratis, program, karo, sukoharjo, berastagi]
location_terms: [karo, sukoharjo, berastagi]
outliers: {strategy: embeddings, threshold: 0.3}
lda: {k_grid: [5, 10, 15, 20, 25, 30], passes: 10, no_below: 5, no_above: 0.5}
evaluation: {topn_coherence: 10, topk_diversity: 25, n_examples: 5}
sensitivity: {n_neighbors: [5, 15], min_cluster_size: [15, 30]}
comparison: {shared_min: 0.03, dominant_pp: 0.05, dominant_ratio: 2.0, thin_cell: 30}
anti_goal: {case_share: 0.90, location_share: 0.50, min_flagged_to_mask: 3}
paths: {tables: outputs/tables, figures: outputs/figures, private: outputs/private}
```

(`extra_stopwords` dan `location_terms` boleh ditambah di Task 8 berdasarkan document frequency; setiap tambahan
dicatat di file ini.)

- [ ] **Step 4: Tulis test gagal**

```python
def test_load_topic_config_reads_repo_file():
    cfg = load_topic_config(REPO / "config/topic_modeling.yaml")
    assert cfg["seed"] == 42 and cfg["fit_sample"]["yt_karo_n"] == 3000
    assert cfg["hdbscan"]["min_cluster_size"] == 30

def test_load_topic_config_missing_key(tmp_path):
    p = tmp_path / "c.yaml"; p.write_text("seed: 42\n")
    with pytest.raises(ValueError, match="umap"):
        load_topic_config(p)
```

- [ ] **Step 5: Jalankan, pastikan gagal** — `.venv/Scripts/python.exe -m pytest tests/test_topic_config.py -v` → FAIL (ImportError).

- [ ] **Step 6: Implementasi `load_topic_config`** — `yaml.safe_load`; kunci wajib = semua kunci tingkat atas di
  yaml di atas; pesan error menyebut kunci yang hilang.

- [ ] **Step 7: Jalankan test** → PASS.

- [ ] **Step 8: Commit** `pyproject.toml config/topic_modeling.yaml src/topic_modeling tests/test_topic_config.py`
  — "Tambah kerangka & config topic modeling".

---

### Task 2: Data — muat, sampel latih, bobot video, cek lokasi

**Files:**
- Create: `src/topic_modeling/data.py`
- Test: `tests/test_topic_data.py`

**Interfaces:**
- Produces:
  - `load_v_topic(cfg: dict) -> pd.DataFrame` — baca `<processed_dir>/views/<view>.parquet`, index reset, urut `doc_id`.
  - `fit_sample_mask(df, n_yt_karo: int, stratify: str, seed: int) -> pd.Series[bool]` — True untuk semua dokumen
    selain `(platform=="youtube") & (kasus=="karo")`; di sel itu tepat `n_yt_karo` dokumen, dialokasikan
    proporsional per `stratify` (largest remainder), acak dengan `seed`.
  - `location_flags(df, topic_col: str, text_col: str, terms: list[str], case_share: float, location_share: float) -> pd.DataFrame`
    — satu baris per topik (tanpa -1): `topic, n, top_case, top_case_share, location_share, flagged`. Pencocokan
    istilah: kata utuh, tidak peka huruf besar.

- [ ] **Step 1: Test gagal**

```python
def _df():
    rows = [("youtube","karo","S1")]*60 + [("youtube","karo","S2")]*40 + [("x","karo","S1")]*7 + [("youtube","sukoharjo","S1")]*5
    return pd.DataFrame(rows, columns=["platform","kasus","segmen"]).assign(doc_id=lambda d: [f"d{i}" for i in range(len(d))])

def test_fit_sample_mask_sizes_and_strata():
    d = _df(); m = fit_sample_mask(d, 10, "segmen", 42)
    ytk = (d.platform=="youtube") & (d.kasus=="karo")
    assert m[ytk].sum() == 10
    assert d[m & ytk].segmen.value_counts().to_dict() == {"S1": 6, "S2": 4}
    assert m[~ytk].all()

def test_fit_sample_mask_deterministic():
    d = _df(); assert fit_sample_mask(d, 10, "segmen", 42).equals(fit_sample_mask(d, 10, "segmen", 42))

def test_location_flags():
    d = pd.DataFrame({"topic":[0]*10+[1]*10, "kasus":["karo"]*10+["karo"]*5+["sukoharjo"]*5,
                      "text_clean":["Berastagi lagi"]*6+["anak sakit"]*4+["x"]*10})
    f = location_flags(d, "topic", "text_clean", ["berastagi"], 0.9, 0.5).set_index("topic")
    assert bool(f.loc[0,"flagged"]) and f.loc[0,"location_share"] == 0.6
    assert not bool(f.loc[1,"flagged"])
```

- [ ] **Step 2: Jalankan** → FAIL. **Step 3: Implementasi** tiga fungsi. **Step 4: Jalankan** → PASS.
- [ ] **Step 5: Commit** — "Tambah pemuatan data & sampel latih topic modeling".

---

### Task 3: Metrik — diversity, coherence, prevalence, bersama/dominan

**Files:**
- Create: `src/topic_modeling/metrics.py`
- Test: `tests/test_topic_metrics.py`

**Interfaces:**
- Produces:
  - `topic_diversity(topics: list[list[str]], topk: int) -> float` — kata unik di `topk` teratas semua topik / (n_topik × topk).
  - `coherence(topics: list[list[str]], texts: list[list[str]], measure: str, topn: int) -> float` — gensim
    `CoherenceModel` (`"c_v"` atau `"c_npmi"`), dictionary dari `texts`. Kata yang mengandung spasi (bigram) atau
    tidak ada di dictionary dibuang dulu, lalu ambil `topn` pertama; topik dengan < 2 kata tersisa dilewati.
  - `video_weights(df) -> pd.Series` — `1 / jumlah dokumen per video_id` untuk YouTube, NaN untuk X, dihitung pada `df` yang diberikan.
  - `prevalence(df, group_cols: list[str], topic_col: str = "topic", weight_col: str | None = None) -> pd.DataFrame`
    — format panjang `group_cols + [topic_col, "n", "share"]`; grid lengkap (setiap topik yang ada di `df` × setiap
    kelompok yang ada), share 0 untuk kombinasi kosong; bila `weight_col` diberikan, share = jumlah bobot / total bobot kelompok.
  - `shared_dominant(prev, by: list[str], shared_min: float, dominant_pp: float, dominant_ratio: float, topic_col="topic") -> pd.DataFrame`
    — dari output `prevalence` yang punya kolom `kasus`; satu baris per `by` × topik: `share_karo, share_sukoharjo,
    diff_pp` (karo−sukoharjo, satuan proporsi), `ratio` (lebih besar/lebih kecil, `inf` bila pembagi 0),
    `status` ∈ {`bersama`, `dominan_karo`, `dominan_sukoharjo`, `lainnya`}. `bersama` bila kedua share ≥ `shared_min`
    dan bukan dominan; dominan bila |diff| ≥ `dominant_pp` dan ratio ≥ `dominant_ratio`.
  - `assignment_ari(a, b) -> float` — `sklearn.metrics.adjusted_rand_score`.

- [ ] **Step 1: Test gagal**

```python
def test_topic_diversity():
    assert topic_diversity([["a","b"],["b","c"]], topk=2) == 0.75

def test_coherence_drops_unknown_and_bigrams():
    texts = [["racun","anak"],["racun","sekolah"],["anak","sekolah"]]*5
    v = coherence([["racun","anak","zzz","racun anak"]], texts, "c_npmi", topn=10)
    assert -1.0 <= v <= 1.0

def test_prevalence_fills_missing_topics_with_zero():
    d = pd.DataFrame({"kasus":["karo","karo","sukoharjo"], "topic":[0,1,0]})
    p = prevalence(d, ["kasus"]).set_index(["kasus","topic"])
    assert p.loc[("sukoharjo",1),"share"] == 0 and p.loc[("karo",0),"share"] == 0.5

def test_prevalence_weighted():
    d = pd.DataFrame({"g":["a"]*3, "topic":[0,0,1], "w":[0.25,0.25,1.0]})
    assert prevalence(d, ["g"], weight_col="w").set_index("topic").loc[1,"share"] == pytest.approx(2/3)

def test_video_weights_recomputed_on_subset():
    d = pd.DataFrame({"platform":["youtube"]*3+["x"], "video_id":["v1","v1","v2",None]})
    w = video_weights(d.iloc[[0,2,3]])
    assert list(w.iloc[:2]) == [1.0, 1.0] and pd.isna(w.iloc[2])

def test_shared_dominant_status():
    prev = pd.DataFrame({"platform":["x"]*4, "kasus":["karo","sukoharjo"]*2, "topic":[0,0,1,1],
                         "n":[1]*4, "share":[0.10,0.09,0.20,0.02]})
    s = shared_dominant(prev, ["platform"], 0.03, 0.05, 2.0).set_index("topic")
    assert s.loc[0,"status"] == "bersama" and s.loc[1,"status"] == "dominan_karo"
```

- [ ] **Step 2: Jalankan** → FAIL. **Step 3: Implementasi.** **Step 4: Jalankan** → PASS.
- [ ] **Step 5: Commit** — "Tambah metrik evaluasi & prevalensi topik".

---

### Task 4: BERTopic — cache embedding, bangun model, latih, outlier

**Files:**
- Create: `src/topic_modeling/bertopic_model.py`
- Test: `tests/test_topic_bertopic.py`

**Interfaces:**
- Consumes: config Task 1.
- Produces:
  - `embed_corpus(texts: list[str], doc_ids: list[str], model_name: str, cache_path: str | Path, batch_size: int = 64, encoder=None) -> np.ndarray`
    — cache `.npz` berisi `embeddings` dan `doc_ids`; dipakai hanya bila `doc_ids` sama persis (urutan juga), selain
    itu hitung ulang dan timpa. `encoder` opsional (objek dengan `.encode(list[str], batch_size=..., show_progress_bar=...)`)
    untuk test; default `SentenceTransformer(model_name)`.
  - `build_bertopic(cfg: dict, n_neighbors: int | None = None, min_cluster_size: int | None = None) -> BERTopic`
    — UMAP/HDBSCAN dari cfg (override opsional untuk sensitivitas, `random_state=cfg["seed"]`),
    `CountVectorizer(ngram_range, min_df, stop_words=cfg["extra_stopwords"])`, `calculate_probabilities=False`.
  - `fit_and_assign(model, docs: list[str], embeddings: np.ndarray, fit_mask: np.ndarray) -> np.ndarray`
    — `model.fit(docs[fit], embeddings[fit])`, lalu `model.transform(docs, embeddings)`; kembalikan topik semua dokumen.
    `docs` = `text_topic`.
  - `reduce_outliers(model, docs, topics, embeddings, threshold: float) -> np.ndarray` — `model.reduce_outliers(..., strategy="embeddings", threshold=threshold)`.
  - `topic_words(model, topn: int) -> dict[int, list[str]]` — tanpa topik -1.

- [ ] **Step 1: Test gagal** (pakai encoder palsu, tidak mengunduh model)

```python
class FakeEnc:
    def __init__(self): self.calls = 0
    def encode(self, texts, batch_size=64, show_progress_bar=False):
        self.calls += 1; return np.ones((len(texts), 4), dtype="float32")

def test_embed_cache_hit(tmp_path):
    enc = FakeEnc(); p = tmp_path / "e.npz"
    embed_corpus(["a","b"], ["d1","d2"], "m", p, encoder=enc)
    embed_corpus(["a","b"], ["d1","d2"], "m", p, encoder=enc)
    assert enc.calls == 1

def test_embed_cache_recomputes_when_doc_ids_change(tmp_path):
    enc = FakeEnc(); p = tmp_path / "e.npz"
    embed_corpus(["a","b"], ["d1","d2"], "m", p, encoder=enc)
    e = embed_corpus(["a","b","c"], ["d1","d2","d3"], "m", p, encoder=enc)
    assert enc.calls == 2 and e.shape == (3, 4)

def test_build_bertopic_overrides():
    cfg = load_topic_config(REPO / "config/topic_modeling.yaml")
    m = build_bertopic(cfg, n_neighbors=5, min_cluster_size=15)
    assert m.umap_model.n_neighbors == 5 and m.hdbscan_model.min_cluster_size == 15
```

- [ ] **Step 2: Jalankan** → FAIL. **Step 3: Implementasi.** **Step 4: Jalankan** → PASS.
- [ ] **Step 5: Commit** — "Tambah pembungkus BERTopic & cache embedding".

---

### Task 5: LDA pembanding

**Files:**
- Create: `src/topic_modeling/lda_model.py`
- Test: `tests/test_topic_lda.py`

**Interfaces:**
- Produces:
  - `tokenize(texts: list[str], stopwords: list[str]) -> list[list[str]]` — split spasi, buang `stopwords`.
  - `fit_lda(tokens: list[list[str]], k: int, passes: int, no_below: int, no_above: float, seed: int) -> tuple[LdaModel, Dictionary]`
  - `lda_top_words(model, topn: int) -> dict[int, list[str]]`
  - `lda_assign(model, dictionary, tokens) -> np.ndarray` — argmax distribusi topik; `-1` bila bag-of-words kosong.

- [ ] **Step 1: Test gagal**

```python
TOK = [["racun","anak","sekolah"],["racun","anak"],["anggaran","korupsi","dana"],["dana","korupsi"]]*10

def test_fit_lda_and_assign():
    m, dic = fit_lda(TOK, k=2, passes=5, no_below=1, no_above=1.0, seed=42)
    a = lda_assign(m, dic, TOK + [[]])
    assert a.shape == (41,) and a[-1] == -1 and set(a[:-1]) <= {0, 1}
    assert all(len(w) == 3 for w in lda_top_words(m, 3).values())

def test_tokenize_drops_stopwords():
    assert tokenize(["mbg racun anak"], ["mbg"]) == [["racun","anak"]]
```

- [ ] **Step 2–4:** FAIL → implementasi → PASS.
- [ ] **Step 5: Commit** — "Tambah LDA pembanding".

---

### Task 6: Review — tabel draf, gerbang label, merge

**Files:**
- Create: `src/topic_modeling/review.py`
- Test: `tests/test_topic_review.py`

**Interfaces:**
- Produces:
  - `REVIEW_COLUMNS = ["model","topic","n","keywords","contoh","label_draf","kategori_draf","nilai_draf","label_final","kategori_final","nilai_final","merge_ke","relevan_rq","is_noise","catatan_reviewer"]`
  - `NILAI = {"jelas","samar","noise"}`
  - `make_review_table(model_name: str, words: dict[int, list[str]], sizes: dict[int, int], examples: dict[int, list[str]]) -> pd.DataFrame`
    — satu baris per topik; `keywords` = 10 kata digabung `", "`; `contoh` = contoh digabung `" ||| "`; kolom draf/final kosong.
  - `load_review(path, model_name: str | None = None) -> pd.DataFrame` — `ValueError` bila ada `label_final` kosong
    atau `nilai_final` ∉ `NILAI` (pesan menyebut model + nomor topik); `merge_ke` kosong → `<NA>` (Int64).
  - `label_rate(review: pd.DataFrame) -> float` — proporsi `nilai_final == "jelas"`.
  - `apply_merges(topics: pd.Series, review: pd.DataFrame) -> pd.Series` — ganti topik yang punya `merge_ke` dengan
    tujuannya (satu tingkat; rantai A→B→C diselesaikan sampai akhir); -1 tetap -1.
  - `public_topic_info(review) -> pd.DataFrame` — tanpa kolom `contoh` (untuk `outputs/tables/topic_info.csv`).

- [ ] **Step 1: Test gagal**

```python
def _rev(**over):
    r = make_review_table("bertopic", {0:["a"],1:["b"]}, {0:5,1:3}, {0:["t"],1:["u"]})
    r["label_final"] = ["Kondisi korban","Anggaran"]; r["nilai_final"] = ["jelas","samar"]
    for k, v in over.items(): r[k] = v
    return r

def test_load_review_rejects_blank_and_invalid(tmp_path):
    p = tmp_path / "r.csv"
    _rev(label_final=["Kondisi korban", ""]).to_csv(p, index=False)
    with pytest.raises(ValueError, match="bertopic.*1"): load_review(p)
    _rev(nilai_final=["jelas","Jelas!"]).to_csv(p, index=False)
    with pytest.raises(ValueError, match="1"): load_review(p)

def test_label_rate_and_merges(tmp_path):
    p = tmp_path / "r.csv"; _rev(merge_ke=[None, 0]).to_csv(p, index=False)
    r = load_review(p)
    assert label_rate(r) == 0.5
    assert apply_merges(pd.Series([0,1,-1]), r).tolist() == [0,0,-1]
    assert "contoh" not in public_topic_info(r).columns
```

- [ ] **Step 2–4:** FAIL → implementasi → PASS.
- [ ] **Step 5: Commit** — "Tambah gerbang review label topik".

---

### Task 7: Plot

**Files:**
- Create: `src/topic_modeling/plots.py`
- Test: `tests/test_topic_plots.py`

**Interfaces:**
- Produces (semua menyimpan PNG 200 dpi ke `path` dan mengembalikan `path`; label sumbu & judul Bahasa Indonesia;
  pakai label topik final, bukan nomor):
  - `intertopic_coords(topic_embs: np.ndarray, seed: int) -> np.ndarray` — 2D; UMAP (`n_neighbors=min(15, n-1)`) bila n ≥ 5, PCA bila n < 5.
  - `plot_intertopic(coords, sizes, labels, path)`
  - `plot_keywords(words: dict[int, list[tuple[str, float]]], labels: dict[int, str], path, topn=8)` — grid bar per topik.
  - `plot_prevalence_heatmap(prev, row="label", cols=["kasus","platform"], path)` — anotasi persen.
  - `plot_shared_dominant(sd, labels, path)` — bar berpasangan Karo vs Sukoharjo per platform, warna per `status`.
  - `plot_trends(prev_karo_seg, path, thin: set[tuple[str, str]])` — garis per topik, panel per platform; titik
    pada (platform, segmen) di `thin` digambar berongga + catatan "n < 30".
  - `plot_before_after(prev_ba, path)` — bar sebelum vs sesudah 8 Sep, panel per platform.
  - `plot_model_comparison(cmp, path)` — 4 metrik (c_v, NPMI, diversity, % jelas) × 2 model.

- [ ] **Step 1: Test gagal**

```python
def test_intertopic_coords_few_topics_uses_pca():
    c = intertopic_coords(np.random.default_rng(0).normal(size=(3, 8)), 42)
    assert c.shape == (3, 2)

def test_heatmap_and_comparison_write_files(tmp_path):
    prev = pd.DataFrame({"label":["A","A","B","B"], "kasus":["karo","sukoharjo"]*2,
                         "platform":["x"]*4, "share":[.5,.2,.5,.8]})
    assert Path(plot_prevalence_heatmap(prev, "label", ["kasus","platform"], tmp_path/"h.png")).exists()
    cmp = pd.DataFrame({"model":["bertopic","lda"], "c_v":[.5,.4], "c_npmi":[.05,.01], "diversity":[.8,.6], "pct_jelas":[.7,.4]})
    assert Path(plot_model_comparison(cmp, tmp_path/"m.png")).exists()
```

- [ ] **Step 2–4:** FAIL → implementasi (backend `Agg`) → PASS.
- [ ] **Step 5: Commit** — "Tambah fungsi visualisasi topik".

---

### Task 8: Notebook bagian 1 — korpus, model, evaluasi otomatis, draf review

**Files:**
- Create: `notebooks/03_topic_modeling.ipynb`
- Modify: `config/topic_modeling.yaml` (stopword/lokasi tambahan bila ada)

**Interfaces:**
- Consumes: semua fungsi Task 1–7.
- Produces (dipakai Task 9–10):
  - `outputs/private/topic_review.csv` (BERTopic + LDA dalam satu file, kolom `model`)
  - `outputs/private/topic_assignments_raw.parquet`: `doc_id, platform, kasus, segmen, after_health_report, video_id, video_thread_capped, in_fit_sample, topic_raw_bertopic, topic_bertopic, topic_lda`
  - `outputs/private/topic_representative_docs.csv`
  - `outputs/private/bertopic_model/` (`model.save(..., serialization="safetensors", save_ctfidf=True)`)
  - `outputs/tables/topic_corpus_summary.csv`, `topic_lda_k_sweep.csv`, `topic_sensitivity.csv`, `topic_location_check.csv`, `topic_outliers.csv`

Sel notebook (markdown pendek di atas tiap bagian menjelaskan *kenapa*, untuk dipakai di laporan):

- [ ] **Step 1: Setup & korpus** — muat config + `v_topic`; tabel ukuran per sel, kuantil `n_tokens`, % < 4 token
  → `topic_corpus_summary.csv`. Hitung document frequency token `text_topic`; cetak 30 token dengan DF tertinggi dan
  30 token terbanyak per sel. Token dengan DF > 0.3 di korpus yang bukan kata bermakna tema ditambahkan ke
  `extra_stopwords` di config (catat alasannya di markdown).
- [ ] **Step 2: Sampel latih** — `fit_sample_mask`; cetak ukuran per sel (harus YT Karo = 3000, lainnya penuh).
- [ ] **Step 3: Embedding** — `embed_corpus` pada `text_clean` seluruh korpus (≈5–15 menit CPU pertama kali).
- [ ] **Step 4: BERTopic utama** — `build_bertopic(cfg)` → `fit_and_assign` → `reduce_outliers(threshold=0.3)`;
  `topic_outliers.csv` (% outlier per sel sebelum/sesudah). Simpan model.
- [ ] **Step 5: Cek lokasi (anti-goal)** — `location_flags` → `topic_location_check.csv`. Bila jumlah `flagged` ≥ 3:
  masking `location_terms` di `text_clean` jadi `[LOKASI]`, ubah `embedding.cache` ke `topic_embeddings_masked.npz`,
  ulangi Step 3–5, dan tulis keputusannya di markdown.
- [ ] **Step 6: Sensitivitas parameter** — 4 konfigurasi grid (`n_neighbors` × `min_cluster_size`), embedding yang sama:
  `n_topik`, `% outlier` (sebelum reduksi), `c_v`, `c_npmi`, `diversity`, `ARI` vs konfigurasi utama → `topic_sensitivity.csv`.
- [ ] **Step 7: LDA** — `tokenize(text_topic, extra_stopwords)`; sweep `k_grid` pada sampel latih, c_v per k
  → `topic_lda_k_sweep.csv`; pilih k c_v tertinggi; latih juga k = jumlah topik BERTopic; simpan penugasan LDA
  (k terbaik) ke seluruh korpus.
- [ ] **Step 8: Draf review** — per topik kedua model: 10 kata, ukuran, 5 contoh (`get_representative_docs` +
  acak seed 42 dari `text_clean` untuk BERTopic; 5 dokumen dengan probabilitas topik tertinggi untuk LDA)
  → `make_review_table` → `topic_review.csv`; contoh → `topic_representative_docs.csv`. Simpan
  `topic_assignments_raw.parquet`.
- [ ] **Step 9: Gerbang** — sel yang memanggil `load_review(private/"topic_review.csv")`. Pada run pertama sel ini
  **harus gagal** dengan pesan label kosong; semua sel setelahnya berada di bawah judul "Bagian 2".
- [ ] **Step 10: Jalankan headless sampai gerbang**

Run: `.venv/Scripts/python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 notebooks/03_topic_modeling.ipynb`
Expected: berhenti dengan `ValueError` dari `load_review` (label kosong); semua file Produces di atas ada.
Cek `git status`: tidak ada file di `outputs/private/` yang ter-track.

- [ ] **Step 11: Commit** notebook + config + 5 tabel agregat — "Notebook topic modeling bagian 1: model & draf review".

---

### Task 9: Draf label (Claude) lalu review Person 2 — **checkpoint manusia**

**Files:**
- Modify: `outputs/private/topic_review.csv`

- [ ] **Step 1: Isi draf** — untuk tiap baris (BERTopic dan LDA), baca `keywords` + `contoh`, isi `label_draf`
  (≤ 5 kata Bahasa Indonesia), `kategori_draf` (salah satu: keamanan/kualitas makanan, kondisi korban, tanggung jawab
  penyelenggara, pengawasan/evaluasi, kompensasi, dukungan/kritik MBG, lainnya), `nilai_draf` (jelas/samar/noise),
  dan usulan `merge_ke` hanya untuk BERTopic bila dua topik jelas satu tema. Kolom `_final` **dibiarkan kosong**.
- [ ] **Step 2: Serahkan ke Person 2** — kirim ringkasan: jumlah topik per model, topik bertanda lokasi, usulan
  merge, dan instruksi: buka `outputs/private/topic_review.csv`, baca contoh, isi `label_final`, `kategori_final`,
  `nilai_final`, `relevan_rq`, `is_noise`, `catatan_reviewer`, setujui/ubah `merge_ke`. **Tunggu sampai Person 2
  bilang selesai.**
- [ ] **Step 3: Validasi** — `load_review` lolos untuk kedua model. Tidak ada commit (file privat).

---

### Task 10: Notebook bagian 2 — pemilihan model, perbandingan, gambar

**Files:**
- Modify: `notebooks/03_topic_modeling.ipynb`

**Interfaces:**
- Consumes: output Task 8, review final Task 9.
- Produces:
  - `outputs/tables/topic_model_comparison.csv` (`model, n_topik, c_v, c_npmi, diversity, pct_jelas`)
  - `outputs/tables/topic_info.csv` (`public_topic_info`, model terpilih, setelah merge)
  - `outputs/tables/topic_merges.csv` (`dari, ke, alasan` dari `catatan_reviewer`)
  - `outputs/tables/topic_prevalence_case_platform.csv`, `topic_prevalence_case_platform_video.csv`,
    `topic_prevalence_case_platform_nocapped.csv`, `topic_shared_dominant.csv`,
    `topic_prevalence_karo_segmen.csv`, `topic_prevalence_karo_before_after.csv`
  - `outputs/private/topic_assignments.csv` (`doc_id, platform, kasus, segmen, after_health_report, in_fit_sample, topic_raw, topic, label`) — untuk Person 3/4 via Drive
  - 7 gambar `outputs/figures/topic_*.png` (nama di spec §4.8)

- [ ] **Step 1: Perbandingan model** — c_v, c_npmi (topn 10), diversity (topk 25) untuk tiga baris: `bertopic`,
  `lda_kbest`, `lda_kmatch` (k = jumlah topik BERTopic); `pct_jelas` dari `label_rate` untuk `bertopic` dan
  `lda_kbest` (yang direview), NaN untuk `lda_kmatch` → `topic_model_comparison.csv` + `plot_model_comparison`. Pemenang = `pct_jelas` lebih tinggi; seri → c_v
  lebih tinggi. Kolom topik pemenang dipakai di langkah berikut; markdown menuliskan hasilnya.
- [ ] **Step 2: Topik final** — `apply_merges`; label dari `label_final`; `topic_info.csv`, `topic_merges.csv`,
  `topic_assignments.csv` (privat).
- [ ] **Step 3: Prevalensi** — `prevalence` per `["kasus","platform"]`; versi berbobot (`video_weights` pada
  subset YouTube); versi tanpa `video_thread_capped` (bobot dihitung ulang di subset); `shared_dominant` per
  `["platform"]`.
- [ ] **Step 4: Waktu Karo** — prevalence Karo per `["platform","segmen"]` (sel < `thin_cell` ditandai) dan per
  `["platform","after_health_report"]`.
- [ ] **Step 5: Gambar** — 7 gambar. Peta antartopik: embedding rata-rata per topik final → `intertopic_coords`.
  Kata kunci: c-TF-IDF dari `model.get_topic` (BERTopic) atau bobot kata (LDA). Topik `is_noise` ditampilkan
  abu-abu/di bagian bawah di heatmap, tidak dibuang.
- [ ] **Step 6: Ringkasan temuan** — sel markdown akhir: 3–5 temuan utama per RQ1/RQ3 yang dikutip dari tabel,
  plus keterbatasan (Sukoharjo hanya fase awal, sel tipis, video capped, sampel latih).
- [ ] **Step 7: Jalankan ulang penuh** — perintah nbconvert Task 8 Step 10. Expected: selesai tanpa error; semua
  file Produces ada; `git status` tidak menampilkan file privat.
- [ ] **Step 8: Commit** notebook + `outputs/tables/topic_*.csv` + `outputs/figures/topic_*.png` —
  "Notebook topic modeling bagian 2: perbandingan & visualisasi".

---

### Task 11: README dan draf laporan

**Files:**
- Modify: `README.md` (bagian TK-3: Topic modeling)
- Create: `reports/03_topic_modeling.md` (lokal, gitignored)

- [ ] **Step 1: README** — tambah: pasang `pip install -e ".[analysis]"`, urutan jalan (bagian 1 → isi
  `outputs/private/topic_review.csv` → jalankan penuh), daftar output, catatan bahwa file per dokumen ada di
  `outputs/private/` dan tidak di-commit, waktu jalan perkiraan di CPU.
- [ ] **Step 2: Draf laporan** — "Topic Modeling: Metodologi dan Hasil" untuk laporan ACM (pembaca: dosen/penilai),
  ± 600–900 kata, Bahasa Indonesia akademik: justifikasi metode (teks pendek, code-mixing, definisi topik konsisten),
  parameter + alasan, prosedur evaluasi (coherence, diversity, % bisa dilabeli, sensitivitas, cek lokasi), hasil
  per RQ1/RQ3 dengan rujukan nama tabel/gambar dan caption usulan, keterbatasan, dan pernyataan penggunaan AI untuk
  draf label (difinalkan manual oleh Person 2). Angka hanya dari tabel `outputs/tables/topic_*.csv`.
- [ ] **Step 3: Test penuh** — `.venv/Scripts/python.exe -m pytest -q` → semua PASS (termasuk test TK-2 lama).
- [ ] **Step 4: Commit** README — "Dokumentasikan cara menjalankan topic modeling".
