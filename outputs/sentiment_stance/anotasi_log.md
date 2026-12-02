# Log anotasi sentimen & stance (Person 3)

## Siapa dan bagaimana

| Peran | Pelaksana | Cakupan | Catatan |
|---|---|---|---|
| Annotator utama | **LLM (Claude Opus 5.5, Anthropic)**, diarahkan oleh Person 3 | 500 dokumen (dev 150 + test 350) | Anotasi berbantuan LLM, bukan anotasi manual manusia. Keputusan ini diambil Person 3 karena keterbatasan waktu; dinyatakan dalam pernyataan penggunaan AI laporan. |
| Annotator kedua (validasi manusia) | Satu anggota tim | 100 dokumen test (25 per kasus × platform) | Lembar `annotator2_sheet.xlsx` (private). Dipakai untuk Cohen's κ manusia vs LLM. |

- Anotasi dilakukan **buta**: label diberikan sebelum skor model mana pun dibaca, dan tanpa melihat topik
  (Person 2) atau kode framing (Person 4).
- Input yang dibaca annotator: `text_clean`, ditambah teks induk/kutipan untuk dokumen `context_required`
  (format `Membalas: <induk> | Komentar: <teks>`, induk dipotong 400 karakter).
- Pedoman: `pedoman_anotasi.md` v1.1. Aturan kasus sulit 1–6 berasal dari panduan Person 3; aturan 7–11
  (kritik korupsi, "evaluasi total" vs "hentikan sementara", larangan pribadi, pembelaan politik, pertanyaan
  retoris) ditetapkan **sebelum** anotasi penuh. Tidak ada pilot terpisah yang dianalisis.
- Dokumen yang diragukan ditandai `ragu = 1` (59 dari 500 = 11,8%), terutama: klaim "sabotase" tanpa pembelaan
  eksplisit (dilabeli support), keluhan "program belum sampai ke daerah kami" (support), dan sindiran yang
  menyiratkan penolakan tanpa kata "hentikan" (oppose).

## Distribusi label (500 dokumen, tidak dibobot)

| Tugas | Kelas | n |
|---|---|---|
| Sentimen | negative / neutral / positive | 298 / 174 / 28 |
| Stance | oppose / neutral / support | 70 / 383 / 47 |

Kelas positive (sentimen) dan support (stance) langka, sehingga F1 per kelas untuk keduanya punya ketidakpastian
besar; laporkan bersama interval bootstrap.

## Isu privasi yang ditemukan saat anotasi

Beberapa teks berita/X masih memuat **nama lengkap korban atau keluarga** yang tidak tertangkap oleh masking
`[KORBAN]` (varian penulisan nama). Tidak ada nama yang disalin ke file mana pun di repo. Disarankan Person 1
menambah varian nama ke `config/victim_names.txt` (lokal).

## Pembanding LLM via API (2 Desember 2026)

500 dokumen sampel yang sama dilabeli juga oleh `gemini-3.8-flash` (Google) lewat API, dengan pedoman v1.1 sebagai
prompt (zero-shot, temperature 0), sebagai pembanding model lokal (`gemini_label.py`, `compare_gemini.py`;
tabel agregat `outputs/tables/llm_vs_local_*.csv`). Artinya, teks 500 dokumen ini **juga telah dikirim ke Google**.
Korpus lengkap tidak dikirim. Label Gemini tidak dipakai sebagai gold maupun untuk distribusi korpus.
