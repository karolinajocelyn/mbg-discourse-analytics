# Log sampling: framing coding (RQ2)

- Populasi: `v_rq2` TK-2 (11,794 dokumen): in_scope_main, bukan spam, dup_keep, bukan emoji-only/low-content, dan mengandung minimal satu kata kunci RQ2 (`config/keywords_rq2.yaml`).
- Strata: kasus x platform x periode. Periode Karo: sebelum (13 Agu-7 Sep 2026) / sesudah (8-26 Sep 2026) laporan dampak kesehatan, kolom `after_health_report` (WIB). Sukoharjo: satu periode.
- Ukuran: 60 dokumen per strata (alokasi sama, bukan proporsional) agar tiap kelompok bisa dibandingkan; proporsi dihitung **di dalam** strata.
- Di dalam strata: alokasi proporsional per segmen S1-S5 (9 hari per segmen).
- YouTube: maks. 2 komentar per video per strata, untuk meredam dominasi beberapa video (mis. 5 video = 49% komentar Sukoharjo).
- Pilot: 5 per strata (30), diambil lebih dulu dan **tidak** masuk sampel utama/analisis.
- Recode intra-coder: 40 dokumen acak berstrata dari sampel utama.
- Seed: 20261129. Skrip: `src/framing/make_sample.py`.

## Ringkasan per strata

| strata               |   populasi |   sampel_utama |
|:---------------------|-----------:|---------------:|
| karo_x_sebelum       |        492 |             60 |
| karo_x_sesudah       |        449 |             60 |
| karo_youtube_sebelum |       3742 |             60 |
| karo_youtube_sesudah |       6239 |             60 |
| sukoharjo_x          |        347 |             60 |
| sukoharjo_youtube    |        525 |             60 |

## YouTube: jumlah video dalam sampel utama

| strata               |   video_unik |   dokumen |
|:---------------------|-------------:|----------:|
| karo_youtube_sebelum |           36 |        60 |
| karo_youtube_sesudah |           39 |        60 |
| sukoharjo_youtube    |           40 |        60 |

## Rincian per strata x segmen

| strata               | segmen   |   populasi |   sampel_utama |
|:---------------------|:---------|-----------:|---------------:|
| karo_x_sebelum       | S1       |        443 |             54 |
| karo_x_sebelum       | S2       |          9 |              1 |
| karo_x_sebelum       | S3       |         40 |              5 |
| karo_x_sesudah       | S3       |        121 |             16 |
| karo_x_sesudah       | S4       |        252 |             34 |
| karo_x_sesudah       | S5       |         76 |             10 |
| karo_youtube_sebelum | S1       |       3531 |             54 |
| karo_youtube_sebelum | S2       |        178 |              4 |
| karo_youtube_sebelum | S3       |         33 |              2 |
| karo_youtube_sesudah | S3       |       1207 |             15 |
| karo_youtube_sesudah | S4       |       4769 |             43 |
| karo_youtube_sesudah | S5       |        263 |              2 |
| sukoharjo_x          | S1       |        340 |             59 |
| sukoharjo_x          | S3       |          2 |              0 |
| sukoharjo_x          | S5       |          5 |              1 |
| sukoharjo_youtube    | S1       |        452 |             57 |
| sukoharjo_youtube    | S2       |         40 |              1 |
| sukoharjo_youtube    | S3       |         15 |              1 |
| sukoharjo_youtube    | S4       |          9 |              1 |
| sukoharjo_youtube    | S5       |          9 |              0 |

## Catatan keterbatasan

- Populasi terfilter kata kunci: dokumen yang membahas atribusi tanpa kata kunci tidak terwakili.
- Sampel berbobot sama per strata, sehingga gabungan lintas strata tidak mewakili volume asli. Untuk angka gabungan, bobot = populasi_strata / sampel_strata.
- Sukoharjo terkonsentrasi di S1 (X: 340 dari 347 dokumen), jadi perbandingan antar-segmen Sukoharjo tidak informatif.
- 13 video Karo kena batas 500 thread (D12 TK-2); cakupan X dibatasi endpoint counts.
