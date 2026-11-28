# Laporan Validasi Dataset TK-3

Dihasilkan otomatis oleh `notebooks/01_data_validation.ipynb`.

- Sumber: `processed/latest/` (run `20261028T033849Z`, QA pipeline TK-2: LULUS)
- Korpus: 34,619 dokumen, 109 kolom
- Hasil cek: **52 PASS · 6 WARN · 0 FAIL**
- Definisi "lima fase": segmen S1–S5 (9 hari/segmen); `phase` 3 tingkat sebagai pelengkap

## Jumlah dokumen per view

| platform | kasus | corpus_all | v_volume | v_sentiment | v_stance | v_topic | v_rq2 |
|---|---|---|---|---|---|---|---|
| x | karo | 1596 | 1517 | 1438 | 1438 | 1438 | 941 |
| x | sukoharjo | 554 | 469 | 422 | 422 | 422 | 347 |
| youtube | karo | 30889 | 20306 | 19991 | 18675 | 11887 | 9981 |
| youtube | sukoharjo | 1580 | 1341 | 1329 | 1202 | 1199 | 525 |
| total |  | 34619 | 23633 | 23180 | 21737 | 14946 | 11794 |

## Rekonsiliasi attrition

| platform | kasus | mentah | dibuang_tahap_keras | korpus | v_volume | rekonsiliasi | pct_mentah_ke_v_volume |
|---|---|---|---|---|---|---|---|
| x | karo | 1770 | 174 | 1596 | 1517 | True | 85.7 |
| x | sukoharjo | 661 | 107 | 554 | 469 | True | 71.0 |
| youtube | karo | 31150 | 261 | 30889 | 20306 | True | 65.2 |
| youtube | sukoharjo | 1798 | 218 | 1580 | 1341 | True | 74.6 |

## Temuan & isu kualitas data (WARN/FAIL)

| bagian | cek | status | detail |
|---|---|---|---|
| 1 Struktur | created_at menyimpan zona waktu | WARN | tz-naive di Parquet; nilainya UTC (lihat bagian 6) — dokumentasikan untuk tim |
| 2 Jumlah | ketimpangan volume antarkasus (pakai proporsi, bukan jumlah absolut) | WARN | x: karo/sukoharjo = 3.2×; youtube: karo/sukoharjo = 15.1× |
| 3 Missing | konteks reply/quote tersedia ≥ 90% | WARN | {('x', 'karo'): 0.963, ('x', 'sukoharjo'): 0.808, ('youtube', 'karo'): 0.999, ('youtube', 'sukoharjo'): 1.0} |
| 4 Duplikat | teks pendek (< 4 token) yang berulang di v_stance | WARN | 322 baris / 56 teks unik, semua < 4 token (66% slogan mis. 'stop mbg'); sengaja dipertahankan (dup_min_tokens = 4) |
| 5 Invalid | komentar YouTube tidak mendahului video terbit | WARN | 57 komentar (premiere/upload ulang) |
| 8 Kesiapan RQ | setiap sel platform × kasus × segmen di v_stance ≥ 30 dokumen | WARN | sel tipis: {('x', 'karo', 'S2'): 20, ('x', 'sukoharjo', 'S2'): 0, ('x', 'sukoharjo', 'S3'): 5, ('x', 'sukoharjo', 'S4'): 0, ('x', 'sukoharjo', 'S5'): 6, ('youtube', 'sukoharjo', 'S4'): 20, ('youtube', 'sukoharjo', 'S5'): 13} |

## Catatan untuk Persons 2–4

1. `created_at` di Parquet tz-naive tetapi bernilai **UTC**. Gunakan `date_wib`, `day`, `segmen`, `phase`, atau
   `tz_localize("UTC")` sebelum konversi.
2. Bandingkan antarkasus dengan **proporsi**, bukan jumlah absolut (YouTube Karo ≈ 15× Sukoharjo).
3. Sel Sukoharjo pada S2–S5 tipis; gunakan `phase` atau gabungan segmen untuk Sukoharjo.
4. YouTube: laporkan juga proporsi makro per video (`video_weight`) dan sensitivitas tanpa 13 video capped
   (`view(..., exclude_capped=True)`).
5. `after_health_report` hanya terisi untuk Karo (NA untuk Sukoharjo, by design).

## Daftar lengkap cek

| bagian | cek | status | detail |
|---|---|---|---|
| 1 Struktur | semua kolom kamus data ada | PASS | 109 kolom |
| 1 Struktur | tidak ada kolom di luar kamus data | PASS | [] |
| 1 Struktur | manifest: QA pipeline TK-2 lulus | PASS | 20261028T033849Z |
| 1 Struktur | kolom ID akun asli tidak ada | PASS |  |
| 1 Struktur | created_at bertipe datetime | PASS | datetime64[us] |
| 1 Struktur | created_at menyimpan zona waktu | WARN | tz-naive di Parquet; nilainya UTC (lihat bagian 6) — dokumentasikan untuk tim |
| 2 Jumlah | v_volume.parquet == flag in_v_volume | PASS |  |
| 2 Jumlah | v_sentiment.parquet == flag in_v_sentiment | PASS |  |
| 2 Jumlah | v_stance.parquet == flag in_v_stance | PASS |  |
| 2 Jumlah | v_topic.parquet == flag in_v_topic | PASS |  |
| 2 Jumlah | v_rq2.parquet == flag in_v_rq2 | PASS |  |
| 2 Jumlah | view bersarang: v_volume ⊃ v_sentiment ⊃ v_stance ⊃ v_topic, v_rq2 | PASS |  |
| 2 Jumlah | tidak ada sel platform × kasus kosong di view mana pun | PASS |  |
| 2 Jumlah | ketimpangan volume antarkasus (pakai proporsi, bukan jumlah absolut) | WARN | x: karo/sukoharjo = 3.2×; youtube: karo/sukoharjo = 15.1× |
| 3 Missing | tidak ada missing tak terduga pada kolom yang berlaku | PASS |  |
| 3 Missing | teks inti (text_clean, text_topic) lengkap | PASS |  |
| 3 Missing | konteks reply/quote tersedia ≥ 90% | WARN | {('x', 'karo'): 0.963, ('x', 'sukoharjo'): 0.808, ('youtube', 'karo'): 0.999, ('youtube', 'sukoharjo'): 1.0} |
| 4 Duplikat | doc_id unik | PASS | 0 ganda |
| 4 Duplikat | (platform, source_id) unik | PASS |  |
| 4 Duplikat | doc_id unik di v_rq2 | PASS |  |
| 4 Duplikat | doc_id unik di v_sentiment | PASS |  |
| 4 Duplikat | doc_id unik di v_stance | PASS |  |
| 4 Duplikat | doc_id unik di v_topic | PASS |  |
| 4 Duplikat | doc_id unik di v_volume | PASS |  |
| 4 Duplikat | tidak ada teks ganda ≥ 4 token di v_stance | PASS | 0 baris |
| 4 Duplikat | teks pendek (< 4 token) yang berulang di v_stance | WARN | 322 baris / 56 teks unik, semua < 4 token (66% slogan mis. 'stop mbg'); sengaja dipertahankan (dup_min_tokens = 4) |
| 5 Invalid | metrik engagement tidak negatif | PASS | {'like_count': 0, 'reply_count': 0, 'retweet_count': 0, 'quote_count': 0, 'impression_count': 0, 'engagement': 0} |
| 5 Invalid | engagement = jumlah komponen (X: like+RT+quote+reply; YT: like+reply) | PASS |  |
| 5 Invalid | text_clean tidak kosong | PASS |  |
| 5 Invalid | platform & kasus bernilai sah | PASS |  |
| 5 Invalid | doc_type sesuai platform | PASS |  |
| 5 Invalid | spam tidak masuk view mana pun | PASS |  |
| 5 Invalid | YouTube: reply punya induk di korpus mentah | PASS |  |
| 5 Invalid | komentar YouTube tidak mendahului video terbit | WARN | 57 komentar (premiere/upload ulang) |
| 5 Invalid | YouTube in-scope hanya dari video inti/inti_hari_awal | PASS |  |
| 5 Invalid | daftar 13 video kena batas 500 thread tetap sama (D12) | PASS | 13 video |
| 6 Waktu | date_wib = created_at + 7 jam | PASS |  |
| 6 Waktu | hour_wib konsisten | PASS |  |
| 6 Waktu | days_since_incident konsisten (toleransi 1 detik) | PASS |  |
| 6 Waktu | day konsisten & di dalam window 0–44 | PASS |  |
| 6 Waktu | segmen S1–S5 konsisten dengan day | PASS |  |
| 6 Waktu | phase konsisten dengan day | PASS |  |
| 6 Waktu | after_health_report Karo ⇔ waktu ≥ 2026-09-08 00:00 WIB | PASS |  |
| 6 Waktu | after_health_report kosong untuk Sukoharjo | PASS |  |
| 6 Waktu | laporan kesehatan Karo = hari ke-26 | PASS |  |
| 7 Attrition | attrition rekonsiliasi dengan korpus | PASS |  |
| 7 Attrition | attrition 'v_volume' = ukuran view | PASS |  |
| 7 Attrition | attrition 'v_sentiment' = ukuran view | PASS |  |
| 7 Attrition | attrition 'v_stance' = ukuran view | PASS |  |
| 7 Attrition | attrition 'v_topic' = ukuran view | PASS |  |
| 7 Attrition | attrition 'v_rq2' = ukuran view | PASS |  |
| 8 Kesiapan RQ | RQ1 tema/sentimen/stance: v_sentiment punya kolom & 4 sel terisi | PASS | sel terkecil x × sukoharjo = 422 |
| 8 Kesiapan RQ | RQ1 tema/sentimen/stance: v_stance punya kolom & 4 sel terisi | PASS | sel terkecil x × sukoharjo = 422 |
| 8 Kesiapan RQ | RQ1 tema/sentimen/stance: v_topic punya kolom & 4 sel terisi | PASS | sel terkecil x × sukoharjo = 422 |
| 8 Kesiapan RQ | RQ2 atribusi & tuntutan: v_rq2 punya kolom & 4 sel terisi | PASS | sel terkecil x × sukoharjo = 347 |
| 8 Kesiapan RQ | RQ3 X vs YouTube: v_stance punya kolom & 4 sel terisi | PASS | sel terkecil x × sukoharjo = 422 |
| 8 Kesiapan RQ | RQ2: Karo punya data sebelum & sesudah 8 Sep di kedua platform | PASS | {('x', False): 492, ('x', True): 449, ('youtube', False): 3742, ('youtube', True): 6239} |
| 8 Kesiapan RQ | setiap sel platform × kasus × segmen di v_stance ≥ 30 dokumen | WARN | sel tipis: {('x', 'karo', 'S2'): 20, ('x', 'sukoharjo', 'S2'): 0, ('x', 'sukoharjo', 'S3'): 5, ('x', 'sukoharjo', 'S4'): 0, ('x', 'sukoharjo', 'S5'): 6, ('youtube', 'sukoharjo', 'S4'): 20, ('youtube', 'sukoharjo', 'S5'): 13} |
