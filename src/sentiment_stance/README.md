# Sentimen & Stance (TK-3, Person 3): RQ1 dan bagian sentimen/stance RQ3

Klasifikasi **sentimen** (nada emosional: positive / negative / neutral) dan **stance** terhadap *keberlanjutan program
MBG* (support / oppose / neutral) untuk membandingkan Sukoharjo vs Karo (RQ1) dan X vs YouTube (RQ3), termasuk
perubahan waktu di Karo dan pertanyaan kunci: apakah kritik terhadap insiden juga berarti menolak program?

Semua path relatif terhadap root repo. Semua model untuk korpus dijalankan **lokal**. Hanya teks 500 dokumen sampel
evaluasi yang dikirim ke API eksternal, yaitu Gemini sebagai pembanding (`gemini_label.py`, butuh `GEMINI_API_KEY`).

## File

| Path | Isi | Di-commit |
|---|---|---|
| `src/sentiment_stance/common.py` | Path, konstanta, pemuatan view, input stance dengan konteks balasan, CI Wilson, bobot video, penanda konten tidak autentik | ya |
| `src/sentiment_stance/make_sample.py` | Sampel anotasi berstrata 500 dok (dev 150 / test 350) + lembar annotator kedua | ya |
| `src/sentiment_stance/predict.py` | Inferensi 3 model sentimen pretrained + zero-shot NLI stance | ya |
| `src/sentiment_stance/finetune.py` | Fine-tune IndoBERTweet (stance) dengan CV 5-fold + model akhir | ya |
| `src/sentiment_stance/evaluate.py` | Metrik per kelas, macro-F1, bootstrap CI, confusion matrix, Cohen's κ | ya |
| `src/sentiment_stance/analysis.py` | Distribusi, ketahanan YouTube, waktu Karo, tabel silang, triangulasi topik, sensitivitas | ya |
| `src/sentiment_stance/build_notebooks.py` | Membuat ulang notebook 04 dan 05 | ya |
| `notebooks/04_sentiment_analysis.ipynb`, `05_stance_detection.ipynb` | Notebook analisis (disimpan tanpa output, nbstripout) | ya |
| `outputs/sentiment_stance/pedoman_anotasi.md` | Pedoman anotasi v1.1 (contoh berupa parafrase) | ya |
| `outputs/sentiment_stance/sampling_log.md`, `anotasi_log.md` | Desain sampel (angka saja) dan catatan proses anotasi | ya |
| `outputs/tables/sent_*.csv`, `stance_*.csv`, `sent_x_stance_crosstab.csv` | Tabel agregat (tanpa teks / doc_id) | ya |
| `outputs/figures/sent_fig*.png`, `stance_fig*.png` | Gambar untuk laporan | ya |
| `outputs/private/sentiment_stance/` | Sampel + teks, label anotasi, skor model per doc_id, `sentiment_stance.csv`, `sentiment_stance_for_person4.csv` | **tidak** (Drive tim) |

## Menjalankan

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .                                   # dependensi pipeline (pyproject.toml)
pip install -r src/sentiment_stance/requirements.txt
export ANMEDSOS_PROCESSED=/path/ke/processed/latest   # default: processed/latest di root repo
```

1. **Sampel anotasi** (opsional; seed 20261201 membuat sampel identik): `python src/sentiment_stance/make_sample.py`
2. **Anotasi**: isi `outputs/private/sentiment_stance/annotation_labels.csv` (kolom `doc_id, sentiment_gold, stance_gold,
   usul_pengganti, butuh_konteks, ragu`) mengikuti pedoman. Annotator kedua mengisi `annotator2_sheet.xlsx` lalu
   menyimpannya sebagai `annotator2_sheet_filled.xlsx`.
3. **Inferensi** (Apple M1, MPS: ± 15 menit per model sentimen, ± 60 menit NLI):
   `python src/sentiment_stance/predict.py sentiment` lalu `python src/sentiment_stance/predict.py stance`
4. **Fine-tune stance** (CPU, ± 75 menit; bisa dilanjutkan bila terhenti): `python src/sentiment_stance/finetune.py stance`
5. **Notebook**:
   ```bash
   python src/sentiment_stance/build_notebooks.py
   cd notebooks
   jupyter nbconvert --to notebook --execute --inplace 04_sentiment_analysis.ipynb   # 04 dulu: 05 memakai label sentimen
   jupyter nbconvert --to notebook --execute --inplace 05_stance_detection.ipynb
   jupyter nbconvert --clear-output --inplace 04_sentiment_analysis.ipynb 05_stance_detection.ipynb   # sebelum commit
   ```
6. File label untuk Person 4: `outputs/private/sentiment_stance/sentiment_stance_for_person4.csv`
   (`doc_id, sentiment, sentiment_conf, stance, stance_conf`; semua dokumen `v_stance`). Jangan buka-simpan di Excel.

Input tambahan (tidak di-commit di branch ini): `outputs/private/topic_assignments.csv` (Person 2; atau `$P2_TOPIC_CSV`),
`outputs/tables/framing_coordinated_campaign_ids.csv` (di-commit di branch Person 4), dan
`outputs/private/sentiment_stance/bot_authors.txt` (hash akun bot AI, satu per baris; hash akun tidak di-commit).

## Keputusan analisis

| Parameter | Nilai |
|---|---|
| Populasi | sentimen: `v_sentiment` (23.180); stance: `v_stance` (21.737) |
| Teks | `text_clean`; stance memakai `Membalas: <induk> \| Komentar: <teks>` untuk balasan/kutipan |
| Sampel evaluasi | 125 per kasus × platform; proporsional per segmen; maks. 2 komentar/video; +10 dok `kw_lanjutkan` per strata; bobot inklusi disimpan |
| Split | dev 150 (pilih model/ambang), test 350 (angka akhir) |
| Kandidat sentimen | `w11wo/indonesian-roberta-base-sentiment-classifier`, `mdhugol/indonesia-bert-sentiment-classification`, `cardiffnlp/twitter-xlm-roberta-base-sentiment` |
| Kandidat stance | zero-shot NLI `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (ambang di dev); `indolem/indobertweet-base-uncased` fine-tune (5 epoch, lr 3e-5, batch 8, maks. 128 token, class-weighted CE, CV 5-fold); baseline kata kunci |
| Metrik | P/R/F1 per kelas, macro-F1 + bootstrap 95% CI, F1 tertimbang populasi, per strata, confusion matrix, Cohen's κ |
| Distribusi | proporsi dokumen + CI Wilson 95%; sel < 30 ditandai; uji dua proporsi + Holm |
| Ketahanan | YouTube makro per video dan tanpa 13 video capped; X Karo tanpa kampanye 17 Agu 2026 + bot AI; proporsi anotasi vs model per kelompok |
| Seed | 20261201 |
