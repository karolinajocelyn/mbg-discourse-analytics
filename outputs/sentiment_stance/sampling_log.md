# Log sampling anotasi sentimen & stance (Person 3)

- Populasi: `v_stance` (21,737 dokumen). Seed: 20261201. Skrip: `src/sentiment_stance/make_sample.py`.
- 125 dokumen per kasus x platform (alokasi sama), termasuk pengayaan 10 dokumen ber-kata kunci `kw_lanjutkan` per kelompok; sisanya proporsional per segmen.
- YouTube: maks. 2 komentar per video per kelompok.
- Bobot inklusi (`w_incl` = populasi sub-strata / sampel sub-strata) dipakai untuk metrik tertimbang populasi.
- Split: dev 150 / test 350; 100 dokumen test (25 per kelompok) dianotasi ulang oleh annotator kedua.

## Per kelompok

| group             |   populasi |   sampel |   dev |   test |   pengayaan_kw_lanjutkan |   annotator2 |   butuh_konteks |
|:------------------|-----------:|---------:|------:|-------:|-------------------------:|-------------:|----------------:|
| karo_x            |       1438 |      125 |    37 |     88 |                       10 |           25 |              35 |
| karo_youtube      |      18675 |      125 |    38 |     87 |                        6 |           25 |              12 |
| sukoharjo_x       |        422 |      125 |    37 |     88 |                        2 |           25 |              56 |
| sukoharjo_youtube |       1202 |      125 |    38 |     87 |                        0 |           25 |              13 |

## YouTube: video unik dalam sampel

| group             |   video_unik |
|:------------------|-------------:|
| karo_youtube      |          104 |
| sukoharjo_youtube |           75 |

## Per kelompok x segmen

| group             | segmen   |   populasi |   sampel |
|:------------------|:---------|-----------:|---------:|
| karo_x            | S1       |        579 |       49 |
| karo_x            | S2       |         20 |        2 |
| karo_x            | S3       |        289 |       25 |
| karo_x            | S4       |        445 |       41 |
| karo_x            | S5       |        105 |        8 |
| karo_youtube      | S1       |       6646 |       43 |
| karo_youtube      | S2       |        313 |        2 |
| karo_youtube      | S3       |       2300 |       16 |
| karo_youtube      | S4       |       8911 |       61 |
| karo_youtube      | S5       |        505 |        3 |
| sukoharjo_x       | S1       |        411 |      121 |
| sukoharjo_x       | S3       |          5 |        2 |
| sukoharjo_x       | S5       |          6 |        2 |
| sukoharjo_youtube | S1       |       1039 |      118 |
| sukoharjo_youtube | S2       |         96 |        3 |
| sukoharjo_youtube | S3       |         34 |        2 |
| sukoharjo_youtube | S4       |         20 |        2 |
| sukoharjo_youtube | S5       |         13 |        0 |
