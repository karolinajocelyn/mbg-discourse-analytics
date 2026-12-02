# Pedoman Anotasi Sentimen & Stance (TK-3, Person 3) — v1.1

Versi publik. Semua contoh di bawah adalah **parafrase/rekaan**, bukan kutipan dari data.

## 0. Unit dan input

- Unit anotasi = satu dokumen (`doc_id`) dari `v_stance`.
- Teks yang dibaca: `text_clean` (emoji, kapital, dan tanda baca masih utuh).
- Bila dokumen adalah balasan atau kutipan (`context_required = True`), teks induk (`parent_text_clean`) atau teks
  kutipan (`quoted_text_clean`) ditampilkan sebagai **Membalas:** / **Mengutip:**. Konteks hanya dipakai untuk
  memahami komentar; **yang dilabeli selalu sikap penulis komentar**, bukan sikap teks induk.
- Anotasi dilakukan **buta**: annotator tidak melihat prediksi model, topik, atau kode framing.
- Satu label per tugas. Bila ragu antara dua kelas, pilih yang paling didukung oleh kata-kata eksplisit di teks,
  dan isi kolom `ragu = 1`.

## 1. Sentimen (emosi/valensi teks)

Sentimen menilai **nada emosional teks**, terlepas dari sasarannya.

| Kelas | Definisi | Contoh (parafrase) |
|---|---|---|
| `positive` | Nada senang, bersyukur, memuji, optimis, atau dukungan yang hangat | "Alhamdulillah anaknya sudah pulih"; "Mantap, tindakan tegas begini yang ditunggu" |
| `negative` | Nada marah, kecewa, sedih, takut, mengejek/sarkas, menghina, mengeluh | "Kasihan anak-anak jadi korban"; "Program racun gratis lagi, hebat ya" (sarkas) |
| `neutral` | Informasional/faktual tanpa nada emosi yang jelas: berita, pertanyaan polos, laporan angka | "Sebanyak 40 siswa dirawat di puskesmas"; "Ini di sekolah mana?" |

Aturan:

1. **Doa untuk korban** ("semoga cepat sembuh", "semoga lekas pulih") → `positive` bila hanya doa/harapan;
   `negative` bila disertai kemarahan atau kesedihan eksplisit ("kasihan", "tega", "kurang ajar").
2. **Sarkasme dan plesetan** ("makan beracun gratis", "prestasi luar biasa, keracunan lagi") → `negative`.
3. **Berita dengan kata negatif** ("keracunan", "korban") tetapi kalimatnya faktual → `neutral`.
   Judul berita yang memakai kata sensasional atau tanda seru tetap `neutral` kecuali ada penilaian penulis.
4. **Tuntutan keras** ("tangkap", "penjarakan", "bubarkan") → `negative` (kemarahan).
5. **Pujian terhadap penindakan** ("bagus, BGN tegas menjatuhkan sanksi") → `positive`.
6. Emoji yang jelas (😡, 😭, 🤬 → negative; 👍, 🙏 + doa → positive) boleh menjadi penentu bila teksnya netral.
7. Teks campuran (sedih + harapan program diperbaiki) → pilih nada **dominan**; bila seimbang, `negative`
   bila ada kata emosi negatif eksplisit.

## 2. Stance (sikap terhadap keberlanjutan program MBG)

Sasaran stance adalah **keberlanjutan program MBG**, bukan insiden, pejabat, BGN, atau SPPG tertentu.

| Kelas | Definisi operasional | Contoh (parafrase) |
|---|---|---|
| `support` | Ingin MBG tetap berjalan: "lanjut tapi perbaiki/awasi", membela program, menyalahkan oknum/sabotase sambil membela program, memuji manfaat program | "Programnya bagus, pelaksananya yang asal"; "Lanjutkan, tapi dapurnya diawasi"; "Jangan dihentikan, kasihan anak yang butuh" |
| `oppose` | Ingin program dihentikan, dibubarkan, ditutup, ditunda, diganti total (mis. uang tunai/bekal), atau mengajak sekolah/orang tua menolak | "Stop MBG"; "Bubarkan saja"; "Mending uangnya kasih ke orang tua"; "Sekolah tolak saja MBG" |
| `neutral` | Tidak menyatakan sikap terhadap keberlanjutan: berita, doa, pertanyaan, kemarahan pada insiden/pejabat **tanpa** tuntutan soal program | Berita jumlah korban; "Semoga cepat sembuh"; "Tangkap kepala SPPG-nya" |

### Kasus sulit (aturan yang ditetapkan sebelum anotasi)

1. **Marah + tuntut hukum tanpa sikap program** ("penjarakan pengelola dapur") → `neutral` (atribusi tanggung
   jawab, bukan stance).
2. **Plesetan "Makan(an) Beracun Gratis"** → `oppose` **hanya** bila disertai tuntutan berhenti/tolak; plesetan
   saja → `neutral`. (Sentimennya tetap `negative`.)
3. **"Suruh pejabat/anak pejabat makan MBG dulu"** → sindiran, `neutral` kecuali ada tuntutan berhenti.
4. **"Ganti jadi uang tunai / bawa bekal / kembalikan ke kantin"** → `oppose` (menolak bentuk program sekarang).
   Isi subkode `usul_pengganti = 1`.
5. **Pujian penindakan** ("bagus BGN siapkan sanksi maksimal") → `support` (membela program lewat penegakan).
6. **Balasan pendek** ("setuju", "betul", "nah ini") → nilai dari induknya: bila induk menuntut MBG
   dihentikan → `oppose`; bila induk membela program → `support`; tanpa induk atau induk tidak bersikap → `neutral`.
7. **Kritik korupsi/anggaran** ("proyek bancakan", "uangnya dikorupsi") → `neutral` bila hanya kritik; `oppose`
   bila disertai "hentikan"/"tidak usah ada"/"buang-buang uang, bubarkan".
8. **"Evaluasi total" / "tinjau ulang"** tanpa kata henti/tunda → `neutral` (ambigu terhadap keberlanjutan).
   **"Hentikan sementara sampai dievaluasi" / "tunda dulu"** → `oppose` (menuntut program berhenti).
9. **"Larang anak saya makan MBG"** (keputusan pribadi) → `oppose` (penolakan partisipasi).
10. **Pembelaan politik umum** ("dasar kadrun, program presiden kok dijelek-jelekkan") → `support`.
11. **Pertanyaan retoris** ("masih mau dilanjutkan program begini?") → `oppose`.

## 3. Kolom anotasi

| Kolom | Nilai |
|---|---|
| `sentiment_gold` | `positive` / `negative` / `neutral` |
| `stance_gold` | `support` / `oppose` / `neutral` |
| `usul_pengganti` | 1 bila stance `oppose` karena usul pengganti (uang tunai, bekal, kantin); selain itu 0 |
| `butuh_konteks` | 1 bila label stance bergantung pada teks induk |
| `ragu` | 1 bila annotator ragu |
| `catatan` | opsional, kategori kesalahan/kasus sulit (tanpa menyalin teks) |

## 4. Prosedur

1. Pilot 30 dokumen (dari set *dev*) → evaluasi pedoman → revisi aturan (v1.0 → v1.1; perubahan dicatat di
   `anotasi_log.md`).
2. Anotasi penuh: set *dev* (untuk memilih model & ambang) dan set *test* (hanya untuk angka akhir).
3. Reliabilitas: anotator manusia kedua (anggota tim) melabeli 100 dokumen dari set *test* secara buta → Cohen's κ
   per tugas. Target κ ≥ 0,60. Ketidaksepakatan dibahas; hasil diskusi menjadi label emas.
