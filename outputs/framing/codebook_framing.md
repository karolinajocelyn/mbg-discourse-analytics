# Codebook & Annotation Guidelines — Framing Analysis (RQ2)

Versi: **v1.0 (setelah pilot)** · 29 Nov 2026 · Coder: Person 4
Sumber data: `processed/latest/views/v_rq2.parquet` (TK-2)

> Status: final untuk coding utama. Perubahan dari v0.1 berasal dari pilot 30 dokumen (lihat **Log perubahan** di akhir dokumen). Jangan ubah codebook selama coding utama berlangsung.

---

## 1. Tujuan dan unit analisis

Codebook ini menjawab RQ2: *bagaimana atribusi tanggung jawab, penyebab yang diyakini, dan tuntutan publik berubah dari kasus Sukoharjo ke Karo, termasuk sebelum dan sesudah laporan dampak kesehatan (8 September 2026)?*

- **Unit analisis:** satu dokumen, yaitu satu tweet (X) atau satu komentar/balasan (YouTube).
- **Teks yang dikode:** kolom `teks` (= `text_clean`). Mention sudah menjadi `@user` dan nama korban menjadi `[KORBAN]`.
- **Konteks:** kolom `konteks` (teks induk yang dibalas atau dikutip) dan `judul_video` boleh dibaca **hanya untuk memahami rujukan** (mis. "dia", "mereka", "itu"). Label diberikan untuk isi dokumen itu sendiri, bukan isi konteksnya.

## 2. Ringkasan dimensi dan kode

Setiap dokumen dikode pada 6 kolom. Isi kolom dengan **kode huruf besar** persis seperti di tabel. Di Excel, kolom-kolom ini sudah punya dropdown.

| Kolom | Pertanyaan | Kode |
|---|---|---|
| `relevan` | Apakah dokumen membahas insiden keracunan MBG atau program MBG terkait insiden? | `YA`, `TIDAK` |
| `jenis` | Siapa yang "bersuara"? | `OPINI`, `BERITA`, `INFO` |
| `resp_utama` (+`resp_lain`) | Siapa yang disalahkan atau dituntut bertanggung jawab/bertindak? | `BGN`, `SPPG`, `PUSAT`, `PEMDA`, `SEKOLAH`, `APARAT`, `LAIN`, `NONE` |
| `sebab` | Apa penyebab insiden yang diyakini penulis? | `PANGAN`, `DISTRIBUSI`, `PENGAWASAN`, `OPERASIONAL`, `KORUPSI`, `DESAIN`, `LAIN`, `NONE` |
| `tuntutan_utama` (+`tuntutan_lain`) | Apa yang diminta atau dituntut penulis? | `INVESTIGASI`, `KOMPENSASI`, `EVALUASI`, `AKUNTABILITAS`, `HENTIKAN`, `LANJUTKAN`, `LAIN`, `NONE` |
| `frame` | Di level mana kegagalan diletakkan? | `INDIVIDU`, `INSTITUSI`, `SISTEMIK`, `NONE` |

Kolom `resp_lain` dan `tuntutan_lain` boleh berisi lebih dari satu kode, dipisah `|` (mis. `BGN|SPPG`). Kolom `alasan` diisi **kata pemicu**: salin 2–6 kata dari teks yang menjadi dasar kode (mis. `BGN bayar dong`, `oknum ... untung bnyak`). Tambahkan `(konteks)` bila rujukan diambil dari judul video atau teks induk. Wajib untuk setiap dokumen yang punya minimal satu kode selain `NONE`.

## 3. Aturan umum

0. **Uji tunjuk-kata (v1.0).** Untuk setiap dimensi, tanyakan: *"Kata mana di teks yang menunjukkan kode ini?"* Bila tidak bisa menunjuk kata, kodenya `NONE`. **`NONE` adalah jawaban yang normal dan sering**, bukan tanda coding yang kurang. Komentar "Hentikan MBG!" punya tuntutan (`HENTIKAN`), tetapi tidak punya pihak (`NONE`) dan tidak punya sebab (`NONE`). Jangan mengisi `PUSAT` atau `DESAIN` hanya karena "program MBG milik pemerintah".
1. **Kode yang tertulis, bukan yang diduga.** Label harus didukung kata atau frasa di teks. Jangan menyimpulkan dari opini politik penulis yang tidak tertulis.
1a. **Pembicara ≠ pihak yang disalahkan (v1.0).** Pihak yang *berbicara, menjelaskan, menyelidiki, melapor, atau membantah* tidak dikode sebagai atribusi. "Investigasi BGN", "Kepala BGN laporkan ke Prabowo", "BGN membantah…", "Gubernur meminta…" → BGN/PUSAT/PEMDA **bukan** `resp`. Yang dikode adalah pihak yang **disalahkan oleh** pernyataan itu. Contoh: "Kepala BGN: keracunan karena kesalahan teknis SPPG" → `SPPG`.
1b. **Tuntutan harus eksplisit (v1.0).** Tuntutan dikode hanya bila ada kata kerja permintaan/perintah ("usut", "tangkap", "ganti rugi", "stop", "harus…", "minta…") atau pertanyaan retoris yang jelas menuntut ("kapan diusut?", "berani menutup SPPG?"). Keluhan atau kebutuhan tanpa permintaan ("kesulitan menanggung biaya") → `NONE`. Jangan menambahkan `EVALUASI` atau `INVESTIGASI` karena "pasti itu yang diinginkan".
2. **Sarkasme dan pertanyaan retoris dikode menurut maksudnya** bila maksud itu jelas. "Kpn lah mbg ini di stop..." = tuntutan `HENTIKAN`. "Yg punya warung MBG pasti mendukung MBG lanjut" = sindiran, **bukan** `LANJUTKAN`.
3. **Menyebut ≠ menyalahkan.** Nama pihak yang hanya disebut (mis. "Kepala BGN menjelaskan…") tidak otomatis menjadi atribusi. Atribusi butuh unsur menyalahkan, mengecam, menuntut, atau menilai lalai/gagal.
4. **Kata kunci ≠ kode.** Dokumen masuk sampel karena cocok dengan kata kunci RQ2, tetapi kata kunci bisa salah tangkap (mis. "dosa ditanggung pemimpin" cocok dengan pola kompensasi). Kode berdasarkan makna.
5. **Satu label utama per dimensi.** Bila ada beberapa, label utama adalah yang (a) menjadi inti kalimat tuntutan/kecaman terkuat. Bila setara, ambil (b) yang disebut pertama. Sisanya masuk `*_lain`.
6. **`relevan = TIDAK` ⇒ semua kolom lain `NONE`**, dan `jenis` tetap diisi.
7. **Ragu?** Pilih kode yang paling eksplisit didukung teks, lalu tulis `?` diikuti alternatifnya di kolom `catatan` (mis. `? PENGAWASAN`). Dokumen bertanda `?` dibahas saat revisi codebook.
8. Singkatan, bahasa daerah, dan typo ditafsirkan bila maknanya jelas. Bila tidak bisa dipahami, beri `relevan = TIDAK` dan tulis `tidak terbaca` di `catatan`.

## 4. Definisi kode

### 4.1 `jenis`: jenis teks

| Kode | Definisi |
|---|---|
| `OPINI` | Penulis menyatakan penilaian, kecaman, tuntutan, dukungan, atau pertanyaan retoris. **Ini yang dimaksud "suara publik".** |
| `BERITA` | Judul, ringkasan berita, rilis, atau kutipan pernyataan pejabat tanpa penilaian penulis sendiri. Biasanya ada nama media, hashtag media, atau gaya judul. |
| `INFO` | Pertanyaan informasi, kesaksian, atau laporan pengalaman tanpa penilaian jelas. |

Untuk `BERITA`, kode atribusi, sebab, dan tuntutan **sebagaimana dinyatakan dalam teks berita** (siapa pun yang menyatakannya). Analisis utama memisahkan `OPINI` dari `BERITA`.

**Urutan keputusan `jenis` (v1.0):**
1. Ada penilaian, kecaman, sindiran, tuntutan, atau pertanyaan retoris dari penulis sendiri? → `OPINI` (termasuk tweet panjang bergaya "thread opini" walau mengutip fakta).
2. Bila tidak: apakah gayanya laporan media (judul, orang ketiga, nama/hashtag media, "via @user", kutipan pejabat, laporan tentang keluarga korban)? → `BERITA`.
3. Sisanya (pertanyaan pribadi, kesaksian, info singkat) → `INFO`. `INFO` seharusnya jarang.

`jenis` selalu diisi, juga bila `relevan = TIDAK`. Tidak ada kode `NONE` untuk `jenis`.

### 4.2 `resp`: atribusi tanggung jawab

Pihak yang **disalahkan, dinilai lalai/gagal, atau dituntut bertanggung jawab/bertindak**.

| Kode | Termasuk | Catatan batas |
|---|---|---|
| `BGN` | Badan Gizi Nasional, Kepala BGN (Dadan, Sudaryono), BGN wilayah, SPPI (staf BGN) | "SPPI BGN korup" → `BGN` |
| `SPPG` | Dapur/SPPG, kepala SPPG, mitra/yayasan/pemilik dapur, vendor, katering, juru masak, petugas dapur/pengantar | **Menggabungkan kategori PDF "SPPG" dan "penyedia makanan"**, karena dalam skema MBG penyedia adalah mitra yang mengoperasikan SPPG dan komentar hampir tidak pernah membedakan keduanya. |
| `PUSAT` | Pemerintah pusat, negara, presiden/Prabowo, Gibran, menteri, DPR, istana, "yang punya program", "pemerintah" tanpa keterangan | "pemerintah" generik → `PUSAT` |
| `PEMDA` | Bupati, pemkab, dinas kesehatan, gubernur, "pemerintah daerah" | |
| `SEKOLAH` | Sekolah, kepala sekolah, guru, komite sekolah | Termasuk bila sekolah **dituntut bertindak** (mis. menolak MBG). |
| `APARAT` | Polisi, TNI, Polri, batalion, "aparat" sebagai pemilik dapur atau sebagai pihak yang tidak memproses hukum | Ditambahkan dari data: berulang di komentar Karo. |
| `LAIN` | Orang tua, korban, media, politisi/partai lain, "pejabat" yang perannya tidak jelas | Tulis pihaknya di `catatan`. |
| `NONE` | Tidak ada pihak yang disalahkan atau dituntut | |

### 4.3 `sebab`: penyebab yang diyakini

| Kode | Definisi | Batas dengan kode lain |
|---|---|---|
| `PANGAN` | Kondisi makanan dan higiene pengolahan: basi, mentah/tidak matang, bakteri, bau, menu tak layak, dapur tidak higienis, "racun di makanan" | Masalah **di dalam dapur/makanan**. |
| `DISTRIBUSI` | Waktu masak-ke-saji terlalu lama, dimasak dini hari, penyimpanan, pengiriman, wadah | |
| `PENGAWASAN` | Lemahnya kontrol eksternal: SOP tidak ditegakkan, tidak ada uji lab/BPOM/sertifikasi, sanksi tidak dijatuhkan sehingga kasus berulang | Bila yang dikritik adalah **pengawas**, pilih `PENGAWASAN`; bila **pelaksana**, pilih `OPERASIONAL`. |
| `OPERASIONAL` | Kelalaian atau ketidakmampuan pelaksana: SDM tidak kompeten, kapasitas porsi berlebih, terburu-buru, salah kelola | |
| `KORUPSI` | Korupsi, anggaran disunat, mark-up, "proyek/cuan", konflik kepentingan (dapur milik aparat/pejabat/politisi), kepentingan politik (pilpres) | Ditambahkan dari data (kata kunci `kw_korupsi` muncul di 1.320 dokumen v_rq2). |
| `DESAIN` | Program dirancang buruk atau dipaksakan: konsep kurang matang, terlalu besar/terpusat, "anak jadi kelinci percobaan" | Dari kritik "kategori lainnya" yang paling sering. |
| `LAIN` | Sebab lain, mis. konspirasi/sabotase, takdir | Tulis di `catatan`. |
| `NONE` | Tidak ada penyebab yang dinyatakan | Sekadar "keracunan lagi" tanpa sebab → `NONE`. |

**Prioritas `sebab` (v1.0):**
- Bila teks menyebut kondisi makanan ("ayam kurang matang", "ikan mau busuk"), pilih `PANGAN`, **kecuali** penulis menyebut motif di baliknya ("demi untung", "harga murah", "dikorupsi"); dalam hal itu pilih `KORUPSI`.
- `OPERASIONAL` hanya bila teks menyebut kelalaian/ketidakmampuan pelaksana ("lalai", "kesalahan teknis", "ugal-ugalan pengelolaan", "SDM asal-asalan").
- `KORUPSI` mencakup motif mencari untung, kepentingan politik ("proyek politik", "modal 2029"), dan konflik kepentingan (dapur milik TNI/polisi/pejabat).
- Teori sabotase/konspirasi ("pengelolanya pembenci Prabowo") → `LAIN`.

### 4.4 `tuntutan`: tuntutan publik

| Kode | Definisi | Batas dengan kode lain |
|---|---|---|
| `INVESTIGASI` | Usut, selidiki, lapor polisi, proses hukum, tangkap, tetapkan tersangka, pidana, bawa ke pengadilan | Jalur **hukum/penegak hukum**. |
| `KOMPENSASI` | Ganti rugi, biaya pengobatan ditanggung, santunan, jaminan masa depan korban | |
| `EVALUASI` | Evaluasi/audit, perbaikan SOP, perketat pengawasan, uji cicip sebelum dibagikan, moratorium **sementara** untuk perbaikan, ganti skema (voucher, kantin, uang tunai) | "Dievaluasi; kalau tidak berhasil, hentikan" → utama `EVALUASI`, lain `HENTIKAN`. |
| `AKUNTABILITAS` | Minta tanggung jawab, minta maaf, mundur, copot/pecat pejabat, sanksi administratif | Sanksi **jabatan/moral** → `AKUNTABILITAS`; sanksi **pidana** → `INVESTIGASI`. |
| `HENTIKAN` | Hentikan/stop/bubarkan MBG secara permanen atau tanpa syarat, tolak MBG, jangan beri anak makan MBG | |
| `LANJUTKAN` | Program diteruskan/didukung | "Lanjutkan tapi perbaiki" → utama `EVALUASI`, lain `LANJUTKAN`. |
| `LAIN` | Tuntutan lain, mis. "pejabat makan dulu", doa/kutukan, revolusi | Tulis di `catatan`. |
| `NONE` | Tidak ada tuntutan | |

`HENTIKAN` dan `LANJUTKAN` beririsan dengan **stance** (Person 3). Di sini keduanya dikode sebagai *tuntutan yang dinyatakan*, bukan sikap umum.

### 4.5 `frame`: level kegagalan (crisis framing)

| Kode | Definisi | Penanda |
|---|---|---|
| `INDIVIDU` | Kegagalan oknum atau satu dapur/petugas tertentu; insiden dianggap kasus terpisah | "oknum", "petugas dapur yang berkaitan", "kepala SPPG lalai" |
| `INSTITUSI` | Kegagalan lembaga tertentu (BGN, SPPG sebagai lembaga, dinkes) menjalankan tugas; program masih dianggap bisa diperbaiki | "BGN gagal mengawasi", "SPPG-nya diabaikan, tidak ditindak" |
| `SISTEMIK` | Masalah pada program, kebijakan, atau negara secara keseluruhan; kasus dianggap berulang di mana-mana atau struktural | "dari atas sampai bawah", "bubarkan program", "negara harus tanggung jawab", "proyek pilpres" |
| `NONE` | Tidak ada pembingkaian kegagalan yang bisa ditentukan | |

**Penanda tegas (v1.0):**
- Kata "oknum", atau satu dapur/petugas yang mengaku salah, → `INDIVIDU`, walaupun lembaganya disebut.
- "Puncak gunung es", "terjadi lagi/berulang", "tidak pernah ada tersangka", "program ini…", atau ajakan menghentikan/memboikot seluruh program → `SISTEMIK`.
- Judul berita yang hanya melaporkan kejadian → `NONE`.

`frame` **tidak diturunkan otomatis** dari kode lain. Kecenderungannya memang ada (mis. `HENTIKAN` sering `SISTEMIK`), tetapi tetap baca teksnya.

## 5. Contoh berlabel dari data

Contoh diambil dari `v_rq2`. **Versi publik:** kutipan teks dihapus sesuai kebijakan tim (tidak meredistribusi konten unggahan); teks lengkap dapat dilihat lewat `doc_id` di `processed/` atau di `outputs/private/framing/codebook_framing.md` (lokal).

| # | doc_id | jenis | resp | sebab | tuntutan | frame |
|---|---|---|---|---|---|---|
| 1 | `yt_Ugw48O9DXO0qJjTLsEJ4AaABAg` | OPINI | BGN | NONE | KOMPENSASI | INSTITUSI |
| 2 | `yt_Ugy9d9uVXidAyv5sfj54AaABAg` | OPINI | SPPG | NONE | INVESTIGASI | INDIVIDU |
| 3 | `yt_UgwvKZisreJgLeGLeLF4AaABAg` | OPINI | APARAT | KORUPSI | NONE | SISTEMIK |
| 4 | `yt_UgxQv2a-GZQaBG6tMqV4AaABAg` | OPINI | PUSAT | KORUPSI | HENTIKAN | SISTEMIK |
| 5 | `yt_UgxSaEEA9FiFyF1Ny6B4AaABAg` | OPINI | PUSAT (lain: BGN) | NONE | AKUNTABILITAS | SISTEMIK |
| 6 | `yt_UgzgFo3audKg6KZ-_rZ4AaABAg` | OPINI | PUSAT (lain: BGN\|SPPG) | NONE | INVESTIGASI (lain: AKUNTABILITAS) | SISTEMIK |
| 7 | `yt_Ugxq3jHYXKw8Xno79E54AaABAg` | OPINI | SPPG | PANGAN | INVESTIGASI | INSTITUSI |
| 8 | `x_1879875161270439995` | OPINI | NONE | DESAIN | EVALUASI (lain: HENTIKAN) | SISTEMIK |
| 9 | `yt_UgxAYdr1VKqrMMPRWdt4AaABAg` | OPINI | SPPG | NONE | EVALUASI | INSTITUSI |
| 10 | `yt_Ugx10bJsPenWxAzEwHN4AaABAg` | OPINI | SEKOLAH | NONE | HENTIKAN | NONE |
| 11 | `yt_UgyBhmUCd13ty5NYMRh4AaABAg` | OPINI | NONE | NONE | LANJUTKAN | NONE |
| 12 | `yt_UgwkHh39HGyLA34JrY94AaABAg` | OPINI | SPPG | KORUPSI | NONE | SISTEMIK |
| 13 | `yt_UgxKxcBHpdfh-TjKs6h4AaABAg` | OPINI | PUSAT | NONE | NONE | NONE |
| 14 | `x_1880567490214035661` | BERITA | NONE | NONE | NONE | NONE |
| 15 | `x_2089783838079897892` | BERITA | SPPG | OPERASIONAL | INVESTIGASI (lain: AKUNTABILITAS) | INDIVIDU |
| 16 | `yt_UgyDZr8fk9NjNvMn73J4AaABAg` | OPINI | PEMDA | NONE | NONE | NONE |

**Contoh tambahan dari pilot (v1.0):**

| # | doc_id | jenis | resp | sebab | tuntutan | frame | Pelajaran |
|---|---|---|---|---|---|---|---|
| 17 | `yt_UgxqQH19KSErI9swTdR4AaABAg` | OPINI | NONE | NONE | HENTIKAN | SISTEMIK | Aturan 0: tanpa pihak/sebab |
| 18 | `x_2089183142443880471` | BERITA | NONE | NONE | NONE | NONE | Aturan 1a: BGN menyelidiki |
| 19 | `x_2097530333176709460` | BERITA | NONE | NONE | NONE | NONE | Aturan 1a: BGN membantah |
| 20 | `yt_UgwKxbqoQ-IcaotXSY14AaABAg` | OPINI | SPPG | KORUPSI | NONE | INDIVIDU | "oknum" → INDIVIDU |
| 21 | `x_2089045010041995538` | OPINI | BGN | OPERASIONAL | NONE | SISTEMIK | "gunung es" → SISTEMIK |
| 22 | `x_1880445307101802506` | BERITA | SPPG | PANGAN | NONE | INDIVIDU | Prioritas sebab: PANGAN |
| 23 | `x_2097171131124047906` | BERITA | NONE | NONE | NONE | NONE | Aturan 1b: keluhan ≠ tuntutan |

Contoh 16 adalah kecaman atas **ucapan** bupati, bukan atas penyebab insiden. Kode `PEMDA` tetap dipakai karena bupati dinilai gagal bersikap. Tulis `kecaman ucapan` di `catatan`. Bila pola ini sering muncul, pertimbangkan subkode saat revisi.

## 6. Prosedur coding

1. **Pilot (30 dokumen, sheet `pilot`).** Kode semua dokumen, lalu catat (a) kode yang sering diragukan, (b) pihak/sebab/tuntutan yang sering jatuh ke `LAIN`. Kategori `LAIN` yang muncul ≥ 3 kali dipertimbangkan menjadi kode baru. Perbarui codebook ke v1.0 dan isi **Log perubahan**.
2. **Coding utama (360 dokumen, sheet `coding`).** Gunakan codebook v1.0. Kerjakan per blok 60 dokumen, istirahat di antara blok. Urutan baris sudah diacak, jadi jangan mengurutkan ulang selama coding.
3. **Reliabilitas intra-coder (40 dokumen, file lokal `outputs/private/framing/framing_recode_v2_diisi.xlsx`).** Dalam sesi terpisah setelah coding utama, kode ulang 40 dokumen acak berstrata **tanpa melihat** label pertama dan tanpa menyalin dari file lain. Hitung Cohen's κ per dimensi antara coding pertama dan kedua. Ini pengganti inter-coder agreement karena coder hanya satu orang. Laporkan sebagai keterbatasan.
4. Jangan mengubah label di sheet `coding` setelah melihat hasil `recode`. Disagreement dilaporkan apa adanya, lalu dibahas di laporan.

## 7. Log perubahan

| Versi | Tanggal | Perubahan | Alasan / bukti pilot |
|---|---|---|---|
| v0.1 | 29 Nov 2026 | Draf awal dari kategori PDF TK-3. Tambahan: `APARAT`, `KORUPSI`, `DESAIN`, `HENTIKAN`, `LANJUTKAN`, kolom `jenis`. Gabungan: SPPG + penyedia makanan. | Inspeksi contoh `v_rq2` per kata kunci. |
| v1.0 | 29 Nov 2026 | Tambah aturan 0 (uji tunjuk-kata; NONE itu normal), 1a (pembicara ≠ pihak disalahkan), 1b (tuntutan harus eksplisit); urutan keputusan `jenis`; prioritas `sebab`; penanda tegas `frame`; `alasan` = kata pemicu; 7 contoh tambahan. **Tidak ada kode baru**: `LAIN` hanya 2 kali di pilot, dan keduanya seharusnya `NONE`. | Pilot 30 dokumen vs coder kedua: kesepakatan resp 10/30 (κ 0,24), sebab 8/30 (κ 0,20), tuntutan 15/30 (κ 0,39), frame 19/30 (κ 0,48), jenis 24/30. Dari 68 ketidaksepakatan pada resp/sebab/tuntutan/frame (2 di antaranya sel kosong), 47 berupa kode yang diisi padahal teks tidak menyebutnya (saran: `NONE`), terutama `PUSAT` (7), `DESAIN` (7), `OPERASIONAL` (5). Detail per dokumen (berisi teks): `outputs/private/framing/pilot_review.md` (lokal). |
| v1.0 (catatan penerapan) | 29 Nov 2026 | Tidak mengubah kode. Keputusan yang diterapkan konsisten selama coding utama: (a) berita tentang **tindakan sanksi** BGN terhadap SPPG/pejabat (copot, pecat, tutup dapur) dikode resp = pihak yang disanksi, tuntutan `AKUNTABILITAS` (8 dokumen, semua `BERITA`); (b) keluhan sinis "tidak ada tersangka" tanpa permintaan → `NONE` (aturan 1b), sedangkan pertanyaan menuntut ("tersangkanya siapa?") → `INVESTIGASI`; (c) balasan bot AI di X dikode `BERITA` dan dikeluarkan dari analysis set. | Pemeriksaan hasil coding utama (360 dokumen). |
