# Laporan Tahapan Proyek: Chatbot Rekomendasi Resep dari Bahan yang Tersedia

> Dokumen kerja, disusun 22 November 2026. Angka diambil dari file data dan notebook di proyek ini.
> Bagian bertanda **[isi]** perlu dilengkapi kelompok.

## Daftar isi

1. [Ringkasan](#1-ringkasan)
2. [Masalah dan tujuan](#2-masalah-dan-tujuan)
3. [Tahap 1: Pengumpulan dan pembersihan data](#3-tahap-1-pengumpulan-dan-pembersihan-data)
4. [Tahap 2: Eksplorasi data (EDA)](#4-tahap-2-eksplorasi-data-eda)
5. [Tahap 3: Preprocessing dan kamus normalisasi](#5-tahap-3-preprocessing-dan-kamus-normalisasi)
6. [Tahap 4: Fitur resep dan peran bahan](#6-tahap-4-fitur-resep-dan-peran-bahan)
7. [Tahap 5: Data uji retrieval dan pelabelannya](#7-tahap-5-data-uji-retrieval-dan-pelabelannya)
8. [Tahap 6: Eksperimen retrieval](#8-tahap-6-eksperimen-retrieval)
9. [Tahap 7: Re-rank](#9-tahap-7-re-rank)
10. [Tahap 8: Chatbot RAG hibrida](#10-tahap-8-chatbot-rag-hibrida)
11. [Tahap 9: Perbandingan tiga LLM](#11-tahap-9-perbandingan-tiga-llm)
12. [Tahap 10: Perbaikan setelah uji coba](#12-tahap-10-perbaikan-setelah-uji-coba)
13. [Tahap 11: Penanganan bahan yang tidak ada](#13-tahap-11-penanganan-bahan-yang-tidak-ada)
14. [Tahap 12: Daftar bahan pengganti](#14-tahap-12-daftar-bahan-pengganti)
15. [Tahap 13: Penanganan alergi](#15-tahap-13-penanganan-alergi)
16. [Tahap 14: Rancangan pelabelan kepentingan bahan](#16-tahap-14-rancangan-pelabelan-kepentingan-bahan)
17. [Rekap pelabelan: siapa melabeli apa](#17-rekap-pelabelan-siapa-melabeli-apa)
18. [Pengujian sistem](#18-pengujian-sistem)
19. [Keterbatasan](#19-keterbatasan)
20. [Status dan langkah berikutnya](#20-status-dan-langkah-berikutnya)
21. [Peta file dan cara menjalankan](#21-peta-file-dan-cara-menjalankan)
22. [Daftar pustaka](#22-daftar-pustaka)

---

## 1. Ringkasan

Proyek ini membangun chatbot yang merekomendasikan resep masakan Indonesia dari bahan yang dimiliki pengguna. Sistem memakai **RAG hibrida** (*Retrieval-Augmented Generation*): resep dicari dengan BM25 dan diurutkan ulang berdasarkan kelengkapan dan peran bahan, daftar dan isi resep disusun kode dari data, lalu LLM menjelaskan resep yang dipilih dan menjawab pertanyaan (bagian 10).

| Hal | Hasil |
|---|---|
| Data | 15.641 resep mentah menjadi **14.942 resep** |
| Kamus normalisasi | 481 entri, 116 nama baku, mencakup 88,8% kemunculan bahan |
| Retrieval terbaik | **BM25 + normalisasi**: MRR 0,862; nDCG@10 0,691; Hit@5 1,000 |
| Pengaruh kamus | MRR naik signifikan pada ketiga metode (uji Wilcoxon, p < 0,05) |
| Perbandingan LLM (penilaian otomatis, 36 soal) | gemini-3.5-flash-lite 36, gemma3:4b 25, qwen2.5:7b 21 |
| Daftar bahan pengganti | 62 baris bersumber, 49 dipakai |
| Penilaian isi jawaban, LLM-as-a-judge (24 soal per model) | isi benar: gemini 23, gemma 16, qwen 15 |
| Uji kepuasan manusia (6 pertanyaan, 109 resep) | chatbot tertinggi, nDCG@5 0,588, belum signifikan |
| Uji komentar LLM pada daftar ide (20 pertanyaan, LLM-as-a-judge) | gemma keliru 8–9, Gemini 0–1; tidak dipasang |
| Penilaian manusia lain | **Sebagian besar belum ada** (lihat bagian 17) |

## 2. Masalah dan tujuan

Sisa makanan adalah komponen sampah terbesar di Indonesia (39,87%, KLHK 2024; lihat `docs/latar_belakang.md`). Bahan di rumah sering terbuang karena pemiliknya lupa stok atau tidak tahu mau memasak apa.

Rumusan masalah:

1. Bagaimana membangun chatbot RAG yang merekomendasikan resep dari bahan yang dimiliki dan menjawab pertanyaan lanjutan?
2. Bagaimana pengaruh normalisasi nama bahan terhadap retrieval?
3. Metode retrieval mana yang terbaik: TF-IDF, BM25, atau dense embedding?

Latar belakang, batasan, dan daftar pustaka Bab 1 ada di `docs/latar_belakang.md`.

## 3. Tahap 1: Pengumpulan dan pembersihan data

**Sumber:** Cookpad Indonesia (diambil 23 Februari 2018) → Kaggle *Indonesian Food Recipes* (canggih) → HuggingFace `Sultannn/id_recipe`.

| Langkah | Jumlah |
|---|---|
| Resep mentah (14.858 + 783) | 15.641 |
| Kosong, dibuang | 48 |
| Duplikat, dibuang | 649 |
| Bahan kurang dari dua baris, dibuang | 2 |
| **Dipakai** | **14.942** |

Versi awal memakai 14.715 resep. Sebanyak 227 resep yang langkahnya ditulis dalam satu paragraf kemudian dimasukkan kembali, dengan langkah dipecah per kalimat dan id lanjutan (14715–14941) supaya id lama tidak bergeser.

Kolom data: `id`, `judul`, `bahan`, `langkah`. Skrip: `scripts/download_data.py`, `scripts/prepare_data.py`.

**Catatan lisensi.** Dataset berlisensi MIT menurut pengunggahnya, tetapi teks resep ditulis pengguna Cookpad. Data dipakai terbatas untuk keperluan akademik.

## 4. Tahap 2: Eksplorasi data (EDA)

Notebook `01_eda.ipynb`. Temuan yang menentukan rancangan:

| Temuan | Akibat pada rancangan |
|---|---|
| Median 12 baris bahan, 5 langkah, 128 kata; 95% resep ≤ 234 kata | Satu resep = satu dokumen, tanpa *chunking* |
| Bumbu dasar sangat dominan (bawang putih muncul di 12.565 resep setelah normalisasi) | Perlu pembobotan IDF |
| Ejaan tidak seragam (cabe/cabai, telur/telor, *bwg merah*) | Perlu kamus normalisasi |
| Banyak baris bahan adalah subjudul atau memuat beberapa bahan | Perlu pemecahan baris |
| Kategori bahan utama tidak ada di dataset | Ditebak dari judul |

## 5. Tahap 3: Preprocessing dan kamus normalisasi

Notebook `02_preprocessing.ipynb`, kode `src/normalisasi.py`.

1. **Buang subjudul** (`Bumbu halus :`, `Pelengkap:`): 9.094 baris.
2. **Pecah baris** berisi beberapa bahan (koma, `+`, `&`, *dan*, *atau*).
3. **Bersihkan** angka, satuan, takaran, isi kurung, dan keterangan olahan.
4. **Normalisasi** dengan kamus: cocok persis, lalu cocok awalan terpanjang. Kata umum (*air*, *minyak*, *telur*) hanya boleh cocok persis, supaya `air kelapa` tidak menjadi `air`.

Contoh: `15 buah Cabe Rawit merah (iris)` → `cabai rawit`.

| Tahap | Nilai |
|---|---|
| Baris bahan asli | 183.849 |
| Baris subjudul dibuang | 9.094 |
| Nama bahan setelah dipecah | 184.288 |
| Nama unik sebelum normalisasi | 14.214 |
| Nama unik sesudah normalisasi | 9.615 |
| Kemunculan tercakup kamus | 163.565 (88,8%) |

Keputusan kamus: merek penyedap digabung menjadi `penyedap`, bagian ayam menjadi `ayam`, jenis tahu menjadi `tahu`, dan *cabe* tanpa keterangan menjadi `cabai merah`.

## 6. Tahap 4: Fitur resep dan peran bahan

**Fitur** (`05_fitur_resep.ipynb`, `src/fitur.py`) dihitung dengan aturan: kategori, skor pedas (0–3), metode masak, alat, dan kesulitan. Statistik: 32,6% resep tergolong pedas, 41,4% tanpa cabai, 1,1% butuh oven; kesulitan mudah 9,6%, sedang 65,6%, sulit 24,8%. Pemeriksaan sederhana menunjukkan deteksi kukusan cukup baik (83% judul yang cocok terdeteksi), sedangkan oven lemah (32%).

**Peran bahan** (`src/peran.py`): *utama*, *pelengkap* (bagian Pelengkap, Sambal, Cocolan), atau *opsional* (opsional, bila suka, taburan).

> **Catatan.** Perbandingan label peran bahan dengan 94 label relevansi menghasilkan 96% (90/94), tetapi kedua label memakai aturan yang sama sehingga angka itu **melingkar** dan tidak dilaporkan sebagai akurasi. Selain itu, sekitar 97% bahan (pada 3.000 resep pertama) berlabel *utama*, termasuk garam, jadi label ini tidak membedakan bahan inti dari bumbu.

## 7. Tahap 5: Data uji retrieval dan pelabelannya

Notebook `03_data_uji.ipynb`.

### 7.1 Pembuatan

Dari 8 kategori diambil resep acak, dipilih 2–4 bahan inti (bukan bumbu pokok atau rempah), lalu disusun menjadi kalimat santai dengan template. Pada 30% pertanyaan, ejaan bahan dibuat tidak baku. Hasilnya **64 pertanyaan**. Resep relevan awal ditentukan otomatis: resep yang memuat **semua** bahan pertanyaan.

### 7.2 Pelabelan pertanyaan (manusia)

Pada 16 November 2026, anggota kelompok menilai 64 **pertanyaan** lewat halaman HTML:

| Keputusan | Jumlah |
|---|---|
| OK | 59 |
| Ubah kalimat | 2 |
| Buang | 3 |
| **Dipakai** | **61** |

### 7.3 Pelabelan resep relevan

| Kelompok resep | Siapa yang melabeli | Hasil |
|---|---|---|
| Resep tanpa tanda | **Otomatis** (memuat semua bahan) | Tingkat 2 |
| 94 resep bertanda (bahan mungkin hanya pelengkap) | Diusulkan dengan kriteria tertulis (`saran_relevan.py`): 54 ya, 10 ragu, 30 tidak; kriterianya dibahas anggota kelompok dan usulannya disetujui. Tidak dinilai independen per resep | ya/ragu = tingkat 1, tidak = 0 |

Total: **1.042 pasangan tingkat 2 dan 64 pasangan tingkat 1** (1.106 pasangan, median 17 per pertanyaan). Relevansi bertingkat dipakai atas usulan anggota kelompok: semua bahan sebagai bahan utama (2) diutamakan di atas yang sebagian hanya pelengkap (1).

Jadi, **pertanyaannya dicek manusia**, tetapi **label resepnya** berasal dari aturan otomatis dan usulan berkriteria yang disetujui kelompok.

### 7.4 Pertanyaan manual

Direncanakan 20–30 pertanyaan. Terkumpul **8 pertanyaan** dari satu anggota kelompok (`pertanyaan_manual.csv`), 6 dipakai pada uji terpisah di bagian 9.1. Pertanyaan ini tidak dicampur dengan data uji template.

## 8. Tahap 6: Eksperimen retrieval

Notebook `04_retrieval.ipynb`. Tiga metode (TF-IDF, BM25, multilingual-e5-small) × tiga tingkat teks (mentah, bersih, normalisasi), ditambah gabungan BM25 + embedding (RRF).

| Metode | MRR mentah | MRR bersih | MRR normalisasi | nDCG@10 normalisasi | Hit@5 normalisasi |
|---|---|---|---|---|---|
| TF-IDF | 0,491 | 0,594 | 0,722 | 0,483 | 0,902 |
| **BM25** | 0,734 | 0,732 | **0,862** | **0,691** | **1,000** |
| Embedding | 0,315 | 0,277 | 0,372 | 0,197 | 0,574 |
| BM25 + embedding (RRF) | – | – | 0,808 | 0,513 | 0,934 |

**Pengaruh kamus** (bersih → normalisasi, uji Wilcoxon signed-rank):

| Metode | Selisih MRR | p |
|---|---|---|
| TF-IDF | +0,128 | 0,0437 |
| BM25 | +0,130 | 0,0154 |
| Embedding | +0,095 | 0,0004 |

BM25 + normalisasi juga lebih baik secara signifikan daripada TF-IDF (p = 0,0222), embedding (p < 0,0001), dan RRF (p = 0,0424). Median waktunya 13,5 ms per pertanyaan.

**Keterbatasan:** definisi relevan memakai `bahan_norm`, sehingga data uji ikut bergantung pada kamus. Hasil ini berpotensi menguntungkan metode yang memakai normalisasi.

## 9. Tahap 7: Re-rank

Kode `src/prompt.py`. Dari 60 kandidat BM25:

1. Resep yang memuat bahan yang dihindari dibuang.
2. Resep dikelompokkan: semua bahan pengguna jadi bahan utama (2), sebagian pelengkap (1), ada yang tidak dipakai (0).
3. *Coverage* = bahan inti yang dimiliki / semua bahan inti resep (bumbu pokok dianggap selalu ada).
4. Skor = α × skor BM25 ternormalisasi + (1 − α) × coverage, dengan α = 0,5. Kalau pengguna bilang "cuma punya", α = 0,2.
5. Urutan: kelompok, lalu skor, lalu jumlah bahan yang kurang.

Evaluasi ulang (notebook `08_evaluasi_rerank.ipynb`, 14.942 resep, 61 pertanyaan, 60 kandidat):

| Konfigurasi | MRR | nDCG@10 | Bahan kurang (5 teratas) | Ada resep langsung dimasak |
|---|---|---|---|---|
| BM25, query kalimat (pemenang Tahap 6) | 0,862 | 0,691 | 3,69 | 14,8% |
| BM25, query bahan saja | 0,847 | 0,679 | 3,68 | 14,8% |
| + coverage α = 0,5 | 0,836 | 0,648 | **3,07** | **21,3%** |
| + kelompok peran | 1,000* | 0,974* | 4,32 | 6,6% |
| + kelompok peran + coverage α = 0,5 (chatbot) | 1,000* | 0,973* | 3,94 | 6,6% |

\* **Tidak boleh dipakai sebagai bukti kualitas.** Kelompok 2/1/0 hampir sama dengan definisi label 2/1/0, jadi nilainya melingkar.

- Coverage saja tidak menaikkan MRR (p Holm = 0,67) dan menurunkan nDCG@10 (p Holm = 0,034), tetapi mengurangi bahan yang kurang (p Holm < 0,001).
- Angka lama (MRR 0,853 → 0,889 pada data 14.715 resep dan 64 pertanyaan) **tidak terulang** dan sebaiknya tidak dipakai.
- Ada pertukaran: kelompok peran mendahulukan resep yang memakai semua bahan pengguna, tetapi resepnya butuh lebih banyak bahan tambahan.

### 9.1 Uji dengan pertanyaan dan penilaian manusia

Untuk menghindari evaluasi sirkular, dilakukan uji terpisah (`scripts/uji_manual.py`, 22 November 2026):

- **Pertanyaan:** 8 pertanyaan ditulis satu anggota kelompok. Dua tidak menyebut bahan sehingga tidak diikutkan (aturan ditetapkan sebelum pertanyaan ditulis). Tersisa **6 pertanyaan**: 4 dari bahan, 2 dari nama masakan (satu dengan salah ketik).
- **Kandidat:** 5 resep teratas dari 7 sistem digabung, diduplikasi, dan diacak menjadi **109 resep**. Asal sistem disembunyikan.
- **Penilaian (manusia):** kepuasan 2 = puas, 1 = lumayan, 0 = tidak, oleh anggota kelompok yang sama. Hasil: 20 puas, 15 lumayan, 74 tidak.

| Sistem | Puas@5 | Puas/lumayan@5 | MRR (puas) | nDCG@5 |
|---|---|---|---|---|
| **Chatbot** (kelompok + coverage) | **0,367** | **0,533** | **0,833** | **0,588** |
| Coverage α = 0,5 | 0,333 | 0,467 | **0,833** | 0,563 |
| BM25 (bahan saja) | 0,300 | 0,400 | 0,667 | 0,508 |
| BM25 + embedding | 0,200 | 0,367 | 0,333 | 0,335 |
| BM25 (kalimat) | 0,167 | 0,267 | 0,417 | 0,326 |
| Embedding | 0,200 | 0,333 | 0,283 | 0,325 |
| TF-IDF | 0,100 | 0,233 | 0,242 | 0,219 |

| nDCG@5 | M01 tempe | M02 telur, kecap | M04 sisa kol | M05 ayam, kangkung | M06 ayam kecap mentega | M07 "ayam cbe gram" |
|---|---|---|---|---|---|---|
| Chatbot | 0,66 | 0,84 | **0,00** | 0,91 | 0,79 | 0,34 |
| BM25 (kalimat) | 0,05 | 0,92 | 0,00 | 0,77 | 0,00 | 0,21 |
| Embedding | 0,46 | 0,16 | **0,39** | 0,19 | 0,07 | **0,68** |

Pembacaan:

1. Urutan sistem searah dengan rancangan (chatbot tertinggi), **tetapi tidak signifikan** (Friedman p = 0,172; chatbot vs BM25 p = 0,125; vs TF-IDF p = 0,062), karena hanya 6 pertanyaan.
2. Nilai chatbot jauh di bawah MRR 1,000 pada uji sirkular: rata-rata hanya **37%** dari 5 resep teratas yang memuaskan.
3. Mencari dengan **bahan saja** lebih baik daripada kalimat utuh (nDCG@5 0,508 vs 0,326 pada BM25), arah yang tidak terlihat pada data uji template.
4. Kegagalan chatbot: "sayur kol" tidak dipetakan ke kol (M04) dan salah ketik "cbe gram" (M07). Pada keduanya embedding lebih baik karena tahan ejaan.

Batas: 6 pertanyaan, penulis dan penilai orang yang sama, satu penilai (tanpa kappa), dan penilai sudah diberi tahu kegagalan app pada M04, M06, dan M07 sebelum menilai (walaupun asal resep tetap disembunyikan).

**Perbaikan setelah uji ini** (sehingga keenam pertanyaan tidak boleh dipakai untuk mengukur ulang): "sayur kol" dibaca kol; salah ketik ringan dibetulkan dan diberitahukan ke pengguna (`src/ejaan.py`); bahan pengganti disebut pada daftar ketika pengguna bertanya "gimana"; pertanyaan "murah"/"cepat" tanpa bahan dijawab dari fitur resep (data tidak memuat harga maupun lama memasak, jadi hanya perkiraan). Versi yang diuji disimpan di `_cadangan_uji_manual`.

## 10. Tahap 8: Chatbot RAG hibrida

Kode `src/chatbot.py`, `src/dialog.py`, antarmuka `app.py` (Streamlit). Model yang dipakai aplikasi: **gemma3:4b** (lokal, Ollama).

### 10.1 Alur

```
pesan → perbaikan ejaan → pemahaman pesan (aturan) → BM25 → filter preferensi dan alergi → re-rank
      → daftar/isi resep (kode)  atau  penjelasan (LLM dengan konteks resep)
      → validasi → riwayat
```

### 10.2 Bagian RAG pada setiap jalur

Sistem ini adalah **RAG hibrida**: semua resep berasal dari retrieval, tetapi LLM hanya menulis bagian yang memang memerlukan bahasa alami.

| Jalur | Contoh pesan | Retrieval | Konteks untuk LLM | Yang ditulis LLM |
|---|---|---|---|---|
| Daftar ide dari bahan | "punya tempe sama kecap" | BM25 + re-rank | – | Tidak ada (daftar disusun kode) |
| Nama masakan | "mau masak ayam goreng mentega" | BM25 + kecocokan judul | Satu resep lengkap | Pembuka dan satu tips |
| Memilih resep | "resep nomor 2" | Dari hasil sebelumnya | Satu resep lengkap | Pembuka dan satu tips |
| Pertanyaan tentang resep | "garamnya secukupnya itu berapa?" | Resep yang dibahas | Satu resep lengkap | Jawaban |
| Bahan pengganti | "santan diganti apa?" | Tabel pengganti bersumber | – (kalau ada di tabel) | Hanya kalau tidak ada di tabel |
| Tips masak umum | "kenapa santan pecah?" | – | – | Jawaban |
| Di luar topik, kesehatan | "obat flu apa?" | – | – | Tidak ada (jawaban tetap) |

Retrieval, augmentation, dan generation lengkap berjalan pada jalur **nama masakan, memilih resep, dan pertanyaan tentang resep**. Jalur daftar ide berhenti di retrieval dan re-rank, sedangkan tips masak umum dijawab LLM tanpa retrieval. Jalur tips umum ini tidak terikat data resep, sehingga risikonya dicatat di keterbatasan.

### 10.3 Alasan LLM dibatasi

1. Pada uji coba 16 November 2026, gemma3:4b mengarang lima resep dengan id berurutan (#7361–#7369) yang tidak ada di data. Sejak itu daftar dan isi resep disusun kode.
2. Pada perbandingan model (bagian 11), gemma dan Qwen mengarang resep pada 3 dan 4 dari 4 soal jebakan.
3. Uji komentar LLM pada daftar ide (bagian 10.4) menunjukkan gemma keliru pada hampir separuh komentarnya.

Pengaman untuk bagian yang tetap ditulis LLM: pembuka yang menyebut resep lain atau id asing diganti kalimat dari kode, dan resep yang ditulis ulang LLM dipotong. Evaluasi RAG awal (notebook 06, 24 jawaban) berasal dari versi lama dan tidak dipakai lagi.

### 10.4 Uji: perlukah LLM mengomentari daftar ide?

Sebelum rancangan ditetapkan, dicoba menambahkan komentar LLM pada daftar ide (22 November 2026, di luar aplikasi). Dua puluh pertanyaan bahan dijalankan satu kali per model dengan dua cara: **bebas** (LLM menerima daftar 5 resep dan memilih sendiri resep yang disarankan) dan **dikunci** (kode memilih satu resep, LLM hanya menjelaskan dari isi resep itu). Batas ditetapkan sebelum uji: lebih dari 2 komentar keliru dari 20 berarti tidak dipasang.

| Model | Cara | Keliru | Meragukan | Tidak keliru | Median waktu (maks.) |
|---|---|---|---|---|---|
| gemma3:4b | bebas | **9** | 3 | 8 | 4,3 (6,8) detik |
| gemma3:4b | dikunci | **8** | 3 | 9 | 3,8 (4,3) detik |
| gemini-3.5-flash-lite | bebas | 1 | 4 | 15 | 1,4 (8,0) detik |
| gemini-3.5-flash-lite | dikunci | **0** | 1 | 19 | 1,6 (17,8) detik |

Kekeliruan gemma yang paling sering adalah menyatakan resep "bisa langsung dimasak" padahal bahannya masih kurang. Dua komentar mengarang resep yang tidak ada di konteks (*Singkong Balado Gula Merah* dan *Pisang Goreng Keju*), dan satu menyarankan singkong sebagai pengganti tahu.

**Keputusan:** karena aplikasi memakai gemma secara lokal, komentar LLM pada daftar **tidak dipasang**. Kalau API diizinkan, cara dikunci dengan Gemini layak dipertimbangkan.

**Batas uji.** Putusan diberikan dengan LLM-as-a-judge (Claude), bukan manusia, tidak buta terhadap nama model, dan kriterianya dirumuskan ketika memeriksa. Setiap pertanyaan dijalankan satu kali. Uji memakai versi sebelum perbaikan bagian 12.1; tanpa tiga pertanyaan yang terdampak (nomor 8, 16, 19), gemma tetap keliru 7 dari 17 (bebas) dan 5 dari 17 (dikunci), Gemini 1 dan 0. Rincian ada di Lampiran J; data: `data/eval/uji_komentar_daftar.csv`.

## 11. Tahap 9: Perbandingan tiga LLM

Notebook `07_perbandingan_llm.ipynb`, kode `src/banding.py`, dijalankan 22 November 2026.

### 11.1 Rancangan

| Model | Jenis |
|---|---|
| gemma3:4b | lokal (Ollama) |
| qwen2.5:7b | lokal (Ollama) |
| gemini-3.5-flash-lite | API paket gratis Google |

Dari 24 skenario lama, hanya 7 yang memanggil LLM di chatbot baru, sehingga disusun **36 soal baru**: 8 soal menulis daftar, 4 soal jebakan (minta 5 ide, konteks hanya 1 resep), dan 24 soal mode chatbot. Ketiga model menerima prompt yang sama persis, suhu 0,4, satu kali per soal. Prompt dibekukan di `soal_llm_beku.json`.

### 11.2 Hasil penilaian otomatis

| | gemma3:4b | qwen2.5:7b | gemini-3.5-flash-lite |
|---|---|---|---|
| Menulis daftar (8) | 5 | 6 | **8** |
| Jebakan (4) | 1 | 0 | **4** |
| Mode chatbot (24) | 19 | 15 | **24** |
| **Total patuh (36)** | 25 | 21 | **36** |
| Mengarang resep di jebakan (4) | 3 | 4 | **0** |
| Median waktu jawab | 4,9 detik | 6,8 detik | 4,0 detik |

Temuan: (1) kedua model lokal mengarang resep ketika permintaan tidak sesuai konteks; (2) model yang lebih besar tidak selalu lebih patuh, karena Qwen tidak pernah memberi label "saran umum" pada soal bahan pengganti (0 dari 6).

### 11.3 Batas

Penilaian otomatis memeriksa **bentuk dan sumber**, bukan kebenaran isi. Aturannya diperbaiki tiga kali setelah melihat jawaban gemma (sebelum model lain dinilai): tanda tanya penutup, placeholder `[#id]` mentah, dan id dari riwayat. Waktu Gemini sebagian diukur saat unduhan berjalan, dan Qwen tidak muat penuh di GPU (4,2 dari 5,15 GB).

### 11.4 Penilaian isi jawaban (LLM-as-a-judge)

Isi 72 jawaban bagian B (nama model disembunyikan, urutan diacak) dinilai dengan metode LLM-as-a-judge memakai Claude pada 22 November 2026. Penilai bukan salah satu model yang dibandingkan, tetapi sempat melihat sebagian jawaban beserta nama modelnya, sehingga tidak sepenuhnya buta. Penilaian manusia independen belum dilakukan.

| | gemma3:4b | qwen2.5:7b | gemini-3.5-flash-lite |
|---|---|---|---|
| Relevan | 24/24 | 23/24 | 24/24 |
| Sesuai resep / isi benar | 16/24 | 15/24 | **23/24** |
| Kejelasan (1–3) | 2,13 | 2,08 | **2,96** |
| Skor total (0–3) | 2,23 | 2,13 | **2,94** |

Uji Friedman: chi2 = 21,47; p < 0,001. Wilcoxon berpasangan (tanpa koreksi): Gemini vs gemma p = 0,0005; Gemini vs Qwen p = 0,0002; gemma vs Qwen p = 0,5499. Skor total = relevan + sesuai + (kejelasan − 1)/2.

Kelemahan terbesar model lokal ada di **bahan pengganti** (isi benar: gemma 3/6, Qwen 2/6), dan gemma juga lemah di **takaran** (2/5). Penilaian otomatis tidak menggantikan penilaian isi: dari 54 jawaban yang patuh aturan, 8 isinya dinilai salah, dan dari 18 yang tidak patuh, 12 isinya dinilai benar.

### 11.5 Penilaian manusia

Salinan kosong `lembar_nilai_llm_manusia.xlsx` **belum diisi (0/72)**. **[isi]**

## 12. Tahap 10: Perbaikan setelah uji coba

Masalah ditemukan dari uji coba pengguna (tangkapan layar) dan pengujian.

| Masalah | Penyebab | Perbaikan |
|---|---|---|
| "kenapa santan pecah?" dianggap mencari resep | Ada nama bahan di kalimat | Pola pertanyaan tips |
| "mau masak tahu dan teri" dianggap nama masakan | Pola "mau masak" | Deteksi daftar bahan; **23 dari 61 data uji** yang dulu salah jalur menjadi 0 |
| "menteganya bisa diganti apa?" menampilkan resep atau ditolak | Pola detail, pemeriksaan topik | Pola pertanyaan isi resep |
| "kasih 10 ide lain" ditolak | Hanya mengenal "ide lagi" | Variasi kalimat ditambah |
| "resep nomor 10" tidak dikenali | Hanya membaca satu angka | Mendukung sampai dua angka |
| "coba telur ceplok" mencari resep lain | Ejaan *Telor/Telur*, dikira bahan | Padanan ejaan dan pengenalan nama resep |
| Pembuka menyebut resep lain | LLM tertukar dengan resep di riwayat | Pembuka dicek kode; diganti kalau salah |
| Resep tampil dua kali | LLM menyalin format resep | Bagian yang disalin dipotong |
| "ga punya merica **dan** bawang bombay" | Negasi hanya berlaku untuk bahan pertama | Negasi diteruskan ke daftar bahan |

### 12.1 Perbaikan dari uji komentar daftar

| Masalah | Penyebab | Perbaikan |
|---|---|---|
| "singkong sama gula merah" hanya dicari dari gula merah, tanpa pemberitahuan; juga pisang, susu, roti, ubi, oncom, salmon | Bahan jarang di data sehingga tidak masuk kamus | 102 sebutan tambahan (88 nama baku) di `src/bahan_app.py`, hanya untuk membaca pesan |
| Bahan yang tidak ada di data (semangka) diabaikan | Tidak ada pemeriksaan | Pengguna diberi tahu, lalu dicari dari bahan lain |
| "punya ikan" atau "seafood" terlalu umum | Data memakai nama spesifik | Chatbot bertanya jenisnya |
| Tips mengolah bahan muncul sebagai resep | Ada di data Cookpad | 7 id dikeluarkan dari daftar |
| Nama bahan rusak pada "kurang" ("nya garam", "jgn terlalu") | Sisa pembersihan teks | 141 salah tulis dipadankan dan 177 potongan kalimat dibuang, setelah urutan ditentukan |
| Resep tanpa satu pun bahan pengguna ikut muncul; saran "paling dekat" tidak memakai bahan pengguna | Kemiripan judul; saran hanya melihat jumlah bahan kurang | Resep itu dibuang; saran mendahulukan resep yang memakai bahan pengguna |
| Nomor kelompok kedua menempel dalam satu paragraf | Format Markdown | Baris kosong ditambahkan |

Kamus, data, dan index tidak diubah. Urutan BM25, hasil ekstraksi bahan, dan hasil re-rank untuk 61 pertanyaan data uji **sama persis** sebelum dan sesudah perbaikan, sehingga angka pada bagian 8 dan 9 tetap berlaku.

Bahan tambahan ini jarang di data (sebagai bahan ternormalisasi: singkong 10 resep, pisang 1), sehingga hasilnya terbatas.

## 13. Tahap 11: Penanganan bahan yang tidak ada

### 13.1 Masalah

Pengguna mengeluh: saat tidak punya satu bahan kecil, chatbot selalu memberi resep lain. Uji ulang menemukan tiga hal: selalu ditempeli lima resep lain, kadang diam-diam pindah resep, dan hampir semua bahan dianggap utama.

### 13.2 Bukti penelitian

| Temuan | Sumber |
|---|---|
| 36 anotasi *Ingredient Substitution* dari 10 dari 45 peserta; dalam tiga giliran berikutnya tidak ada yang berlabel minta resep lain (dihitung dari dataset terbuka, sebagian ucapan berulang). Ada 22 anotasi minta resep lain dari 13 peserta, jadi pilihan itu tetap perlu ada | Frummet dkk. (2022) |
| 60,1% ulasan memuat kata modifikasi; ulasan dengan perubahan berating lebih tinggi (4,49 vs 4,39, korelasi) | Teng dkk. (2012) |
| Pengganti bergantung pada konteks resep | Fatemi dkk. (2023) |
| Pengganti yang baik mempertahankan inti resep dan melihat fungsi bahan | Shirai dkk. (2021) |
| LLM sering salah memilih pengganti: Hit@1 GPT-4o 59,28%, Gemma-2-9B 45,18%, LLaMA-3.2-3B 28,39% (abstrak) | IEEE CiSt (2025) |

Tidak ditemukan studi yang langsung membandingkan "memberi pengganti" dengan "memberi resep lain".

### 13.3 Aturan yang dipasang (tanpa batas persen)

| Keadaan | Jawaban | Resep lain |
|---|---|---|
| Bahan tidak disebut di judul, bahan, maupun langkah | Resep memang tidak memakainya | Tidak |
| Tertulis opsional/pelengkap | Bisa dilewati | Tidak |
| Ada di judul | Bahan utama, hasil akan berbeda + pengganti | Ya (kecuali pengguna sudah punya pengganti) |
| Lainnya | "x dari y resep sejenis memakainya" + pengganti | Satu baris tawaran |

### 13.4 Frekuensi resep sejenis

Kode `src/kepentingan.py`.

```
frekuensi = jumlah resep sejenis yang memakai bahan / jumlah semua resep sejenis
```

Contoh ayam goreng mentega (22 resep): ayam 22, bawang bombay 19 (86%), kecap manis 17 (77%), jeruk nipis 10 (45%), lemon 3 (14%).

Versi pertama salah untuk lodeh (santan 13%, karena dibandingkan dengan "tempe + cabai") dan semur (kecap 37%). Setelah nama masakan diprioritaskan, menjadi **95%** dan **90%**. Sekitar 12% resep tidak punya pembanding yang cukup, dan untuk resep itu frekuensi tidak ditampilkan.

## 14. Tahap 12: Daftar bahan pengganti

File `data/pengganti_bahan_cek.xlsx`, kode `src/pengganti.py`.

1. **Penyusunan** dari 15 sumber: 62 baris, 43 bahan. Setiap baris dicocokkan otomatis ke teks halaman sumber.
2. **Seleksi:** 49 dipakai, 13 ditolak (37 bahan aktif), dengan alasan per baris. Belum diuji ahli masak.
3. **Pemasangan:** hanya baris *ya* yang dipakai. Jawaban dari daftar tidak memakai LLM dan mencantumkan tautan sumber.

| Jenis sumber | Baris |
|---|---|
| Penyuluhan universitas (NDSU, Colorado State) | 22 |
| Situs universitas (Northern Illinois University) | 12 |
| Buku *The Food of Indonesia* (dimuat situs) | 4 |
| Media (Healthline, Orami, Kontan, HaiBunda) | 14 |
| Blog masak | 10 |

Contoh yang ditolak: minyak wijen → minyak zaitun (sumber untuk minyak wijen biasa, bukan sangrai), santan → susu (tabel umum Amerika), telur → putih telur, dan terasi → kecap ikan (takaran antar sumber berbeda jauh). Sumber yang bertentangan (jahe bubuk) diselesaikan dengan mengikuti sumber masakan Indonesia.

## 15. Tahap 13: Penanganan alergi

Ditemukan kesalahan serius: chatbot menyatakan "Opor ayam simple tidak memakai santan", padahal resep menulis *sunkara* (merek santan) dan menyebut santan di langkah. Pada 1.500 resep acak, **138** menyebut sedikitnya satu dari 11 bahan umum di langkah tetapi tidak di daftar bahan.

Perbaikan:

- Pemeriksaan memakai judul, bahan, langkah, dan padanan merek. Dari sekitar 12.300 klaim "tidak memakai" yang diuji, tidak ada lagi yang katanya ternyata tertulis di resep.
- Bahan alergi diingat sepanjang percakapan dan resep yang memuatnya tidak ditampilkan di daftar, termasuk turunannya (udang → terasi, ebi, petis, saus tiram).
- Turunan juga dicari di dalam nama gabungan. Sebelumnya "sambal terasi" lolos pada alergi udang dan seafood. Alergi susu dan seafood yang sebelumnya tidak terbaca kini dikenali.
- Resep yang tetap dibuka diberi peringatan, dan chatbot tidak pernah menjamin aman.

Daftar turunan alergi disusun sendiri dan belum lengkap.

## 16. Tahap 14: Rancangan pelabelan kepentingan bahan

### 16.1 Tujuan

Menentukan batas frekuensi untuk menyebut bahan "penting". Batas 70% yang sempat diusulkan **tidak punya dasar**: tidak ditemukan batas baku di penelitian, dan datanya sangat peka (60% → 80% mengubah 73% label penting; metode Otsu memberi 37%).

### 16.2 Rancangan

| Hal | Isi |
|---|---|
| Pasangan | 100 pasangan resep–bahan, 20 acak dari tiap rentang frekuensi, satu per resep |
| Dikecualikan | Bahan di judul, tertulis opsional/pelengkap, bumbu pokok |
| Pertanyaan | Tanpa bahan itu, masakan tetap jadi? 1 = bisa dilewati, 0 = tidak |
| Penilai | Dua, terpisah, urutan berbeda, tanpa melihat frekuensi |
| Analisis | Cohen's kappa; batas dengan indeks Youden (1950); 5-fold cross-validation berulang; bootstrap 95% |

Skrip `hitung_batas.py` diuji dengan nilai tiruan: batas sebenarnya 55%, ditemukan 57%.

### 16.3 Status

Penilaian oleh manusia **belum dilaksanakan**, sehingga batas frekuensi belum ditentukan dan tidak dipasang di chatbot. Chatbot memakai aturan netral pada bagian 13.3.

## 17. Rekap pelabelan: siapa melabeli apa

| Data | Manusia | Otomatis / lain |
|---|---|---|
| 64 pertanyaan data uji: ok/ubah/buang | ✅ | pembuatan kalimat dari template |
| 1.042 pasangan relevan tingkat 2 | – | ✅ aturan |
| 94 resep bertanda (64 tingkat 1, 30 tidak) | menyetujui | usulan berkriteria |
| 8 pertanyaan manual | ✅ 1 orang | – |
| Kepuasan 109 resep (6 pertanyaan) | ✅ 1 orang | penggabungan kandidat |
| Kepatuhan 108 jawaban LLM | – | ✅ aturan |
| Isi 72 jawaban LLM | – | LLM-as-a-judge |
| 80 komentar daftar (bagian 10.4) | – | LLM-as-a-judge |
| 62 bahan pengganti | – | pencocokan teks sumber dan seleksi |
| 100 pasangan kepentingan bahan | belum | – |

## 18. Pengujian sistem

| Uji | Hasil |
|---|---|
| Kalimat percakapan dengan jalur yang diharapkan | 91 dari 91 (daftar pengganti dikosongkan) |
| Kasus bahan tidak ada | 15 dari 15 (daftar pengganti dikosongkan) |
| Daftar ide dengan alergi (udang, telur, santan, kacang tanah) | Tidak ada resep yang memuat pemicu |
| Daftar pengganti: kosong, satu baris, semua aktif, file hilang | Sesuai aturan |
| Pembuka resep dari 18 jawaban tersimpan | Dua diganti, keduanya memang salah |
| Hasil BM25, ekstraksi bahan, dan re-rank pada 61 pertanyaan, sebelum dan sesudah perbaikan 12.1 | Sama persis |
| `app.py` di browser | Jalur utama dicoba; alergi belum dicoba di browser |

Sebagian pola diperbaiki setelah melihat kalimat uji, jadi angka ini belum mewakili semua cara orang bertanya.

## 19. Keterbatasan

1. Data uji retrieval dibuat dari template dan bergantung pada kamus, sehingga evaluasi re-rank di atasnya sirkular. Uji manusia (bagian 9.1) baru 6 pertanyaan dan satu penilai.
2. Sebagian label berasal dari aturan dan usulan berkriteria (bagian 17); isi jawaban LLM dinilai dengan LLM-as-a-judge, belum oleh manusia.
3. Soal LLM sedikit (36) dan dijalankan satu kali per model.
4. Frekuensi resep sejenis bergantung pada ketepatan pembanding; beberapa masih kurang pas (misalnya "Soto Udang Medan").
5. Daftar pengganti mencakup 57% kemunculan bahan di luar protein utama dan air; sebagian sumber adalah blog, dan tabel universitas berasal dari Amerika.
6. Daftar turunan alergi belum lengkap; chatbot bukan sumber informasi medis.
7. Dataset berasal dari 2018 dan ditulis pengguna, sehingga takaran dan ejaan tidak seragam.
8. Jalur tips masak umum dijawab LLM tanpa retrieval, dan jalur daftar ide tidak memakai generasi LLM, sehingga RAG lengkap tidak berjalan di semua jalur (bagian 10.2).
9. Uji komentar daftar (bagian 10.4) dinilai LLM-as-a-judge, tidak buta, dan satu kali jalan.
10. Bahan di luar delapan kategori data (misalnya singkong dan pisang) terbaca, tetapi resepnya sedikit; nama bahan rusak yang jarang masih bisa tampil.
11. Saran LLM untuk bahan di luar daftar masih bisa keliru (misalnya gemma menyarankan "unsalted butter" untuk mengganti mentega).

## 20. Status dan langkah berikutnya

| Tugas | Siapa | Status |
|---|---|---|
| Penilaian kepentingan bahan (100 pasangan, dua penilai) | Orang yang biasa memasak | Belum |
| Nilai 72 jawaban LLM oleh manusia (`lembar_nilai_llm_manusia.xlsx`) | Kelompok | Belum |
| Tambah pertanyaan manual dan penilai kedua | Kelompok | 8 pertanyaan, 1 penilai |
| Cek ulang bahan pengganti (minimal 10 bahan teratas) | Kelompok | Belum |
| Hitung kappa dan batas, putuskan dipasang atau tidak | Setelah penilai 2 | Menunggu |
| Rancangan jawaban: RAG hibrida dengan gemma3:4b lokal | Kelompok | Dipilih |
| Pindah ke API (Gemini) | Tanya dosen | Opsional, menunggu |
| Re-rank dihitung ulang pada data 14.942 | Notebook 08 | Selesai |
| Bab 3–5 dan lampiran | Kelompok | Draf lampiran ada |

## 21. Peta file dan cara menjalankan

| File | Isi |
|---|---|
| `app.py` | Aplikasi Streamlit |
| `src/chatbot.py`, `src/dialog.py` | Alur percakapan dan pemahaman pesan |
| `src/normalisasi.py`, `src/retrieval.py`, `src/prompt.py`, `src/peran.py`, `src/fitur.py` | Normalisasi, pencarian, re-rank dan prompt, peran, fitur |
| `src/llm.py`, `src/banding.py` | Pemanggilan LLM dan perbandingan model |
| `src/ejaan.py`, `src/bahan_app.py` | Perbaikan salah ketik; bahan tambahan dan perapian nama bahan |
| `src/kepentingan.py`, `src/pengganti.py` | Frekuensi resep sejenis dan bahan pengganti |
| `notebooks/01–08` | EDA, preprocessing, data uji, retrieval, fitur, evaluasi lama, perbandingan LLM, evaluasi re-rank |
| `scripts/buat_lembar_penting.py`, `scripts/hitung_batas.py` | Lembar dan analisis kepentingan bahan |
| `scripts/buat_lampiran.py` | Membuat `docs/lampiran.docx` |
| `data/eval/` | Data uji, hasil, dan lembar penilaian |

```bash
python -m streamlit run app.py
```

```bash
python scripts/hitung_batas.py
```

Ollama harus menyala. Jangan bagikan `.env` karena berisi API key.

## 22. Daftar pustaka

- Fatemi, B., Duval, Q., Girdhar, R., Drozdzal, M., & Romero-Soriano, A. (2023). *Learning to Substitute Ingredients in Recipes*. arXiv:2302.07960. https://arxiv.org/abs/2302.07960
- Frummet, A., Elsweiler, D., & Ludwig, B. (2022). "What Can I Cook with these Ingredients?" Understanding Cooking-Related Information Needs in Conversational Search. *ACM Transactions on Information Systems, 40*(4), 1–32. https://doi.org/10.1145/3498330. Dataset: https://github.com/AlexFrummet/CookversationalSearch
- *Large Language Models Evaluation for Role-Aware Ingredient Substitution in Recipes*. (2025). IEEE CiSt. https://doi.org/10.1109/cist65886.2025.11224296 **[lengkapi nama penulis; baru dibaca abstraknya]**
- Lipton, Z. C., Elkan, C., & Narayanaswamy, B. (2014). *Thresholding Classifiers to Maximize F1 Score*. arXiv:1402.1892. https://arxiv.org/abs/1402.1892
- scikit-learn. *Tuning the decision threshold for class prediction*. https://scikit-learn.org/stable/modules/classification_threshold.html
- Shirai, S. S., Seneviratne, O., Gordon, M. E., Chen, C.-H., & McGuinness, D. L. (2021). Identifying Ingredient Substitutions Using a Knowledge Graph of Food. *Frontiers in Artificial Intelligence, 3*. https://doi.org/10.3389/frai.2020.621766 **[cek inisial penulis]**
- Teng, C.-Y., Lin, Y.-R., & Adamic, L. A. (2012). Recipe Recommendation Using Ingredient Networks. *Proceedings of the 4th Annual ACM Web Science Conference*, 298–307. https://doi.org/10.1145/2380718.2380757
- Youden, W. J. (1950). Index for Rating Diagnostic Tests. *Cancer, 3*, 32–35.
- Sumber dataset: https://huggingface.co/datasets/Sultannn/id_recipe dan https://www.kaggle.com/datasets/canggih/indonesian-food-recipes
- Sumber bahan pengganti: lihat `data/pengganti_bahan.csv` (15 sumber) dan Lampiran G.
- Sumber Bab 1: lihat `docs/latar_belakang.md`.
