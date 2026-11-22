# Rancangan Sistem — Chatbot Rekomendasi Resep (RAG)

> Lanjutan dari `docs/latar_belakang.md` (Bab 1). Dokumen ini bisa menjadi dasar **Bab 3 Metodologi** dan slide progress 2.
> Status: **draf**. Bagian bertanda ⚠️ masih menunggu keputusan kelompok atau dosen.

---

## 1. Gambaran umum

Pengguna mengetik bahan yang dimiliki dalam bahasa sehari-hari. Sistem memahami bahan apa saja yang disebut, mencari resep nyata yang paling cocok dari 14.942 resep, lalu LLM menyusun jawaban percakapan. Setelah itu pengguna bisa bertanya lanjut tentang resep yang ditampilkan.

Prinsip rancangan:

1. **Bagian NLP bisa diukur.** Ekstraksi bahan, normalisasi, dan retrieval dikerjakan dengan metode yang bisa dievaluasi (Recall@k, MRR). LLM hanya dipakai di tahap akhir untuk menyusun jawaban.
2. **Jawaban berdasar data (grounded).** LLM hanya boleh merekomendasikan resep yang diberikan oleh retrieval, dan setiap resep wajib disebut dengan id-nya supaya bisa dicek otomatis.
3. **Fokus pada "dari bahan yang tersedia".** Hasil pencarian diurutkan ulang berdasarkan seberapa banyak bahan resep yang sudah dimiliki pengguna, dan bahan yang kurang ditampilkan.
4. **Tidak terikat satu LLM.** Pemanggilan LLM dibungkus satu fungsi, jadi bisa memakai API atau model lokal (⚠️ menunggu jawaban dosen).

---

## 2. Arsitektur

Sistem terdiri dari dua alur: **offline** (dijalankan sekali untuk menyiapkan data dan index) dan **online** (setiap kali pengguna mengirim pesan).

### 2.1 Alur offline

```
recipes.csv (14.942 resep)
   │
   ▼
[1] Preprocessing bahan ──── kamus_bahan.csv (varian → baku)
   │  buang subjudul, pecah baris, buang takaran/satuan/olahan, normalisasi
   ▼
[2] Ekstraksi fitur resep
   │  kategori, skor_pedas, metode, alat, kesulitan
   ▼
recipes_clean.csv  (+ kolom bahan_norm dan fitur)
   │
   ▼
[3] Bangun index retrieval
      TF-IDF · BM25 · Dense embedding (multilingual-e5)
      disimpan di data/index/
```

### 2.2 Alur online (per pesan)

```
Pesan pengguna
   │
   ▼
[A] Pemahaman pesan (rule-based + kamus)
   │  • normalisasi teks (gak→tidak, bwg→bawang, ...)
   │  • deteksi intent: CARI_RESEP / TANYA_LANJUT / LAINNYA / DI_LUAR_CAKUPAN / UMUM
   │  • ekstraksi bahan dimiliki + bahan dihindari + preferensi
   ▼
[B] Update state percakapan  (bahan, preferensi, resep terakhir, resep dipilih)
   │
   ├── CARI_RESEP / LAINNYA ──► [C] Retrieval top-20 ─► [D] Filter + re-rank coverage ─► top-5
   │
   ├── TANYA_LANJUT ─────────► ambil resep yang dirujuk ("yang kedua", nama resep) dari state
   │
   └── DI_LUAR_CAKUPAN ──────► jawaban penolakan sopan (tanpa retrieval)
   │
   ▼
[E] Susun prompt (instruksi + konteks resep + riwayat singkat)
   │
   ▼
[F] LLM menyusun jawaban (*)
   │
   ▼
[G] Validasi: semua id resep yang disebut harus ada di konteks
   │
   ▼
Jawaban + kartu resep di antarmuka
```

> (*) Ini rancangan awal. Pada implementasi akhir (RAG hibrida), daftar ide dan isi resep disusun kode dari data, dan LLM hanya menulis pembuka resep serta jawaban pertanyaan. Alasan dan hasil ujinya ada di `laporan_bersih.md` bagian 10.

---

## 3. Komponen

### 3.1 Preprocessing dan normalisasi bahan (Tugas 1)

Mengubah satu baris bahan menjadi nama bahan baku.

| Langkah | Contoh |
|---|---|
| Buang subjudul (diakhiri `:`) | `Bahan Bumbu :` → *(dibuang)* |
| Pecah baris berisi banyak bahan | `garam, gula, lada` → `garam` · `gula` · `lada` |
| Huruf kecil, buang isi kurung, angka, satuan, takaran | `15 buah Cabe Rawit merah (iris)` → `cabe rawit merah iris` |
| Buang keterangan olahan | `cabe rawit merah iris` → `cabe rawit merah` |
| Normalisasi dengan kamus (cocokkan frasa terpanjang dulu) | `cabe rawit merah` → `cabai rawit` |

Titik awal: fungsi `bersihkan_bahan()` di notebook EDA bagian 5. Saat ini fungsi itu hanya mengambil bahan pertama sebelum koma (`s.split(",")[0]`), jadi perlu diubah supaya baris seperti `garam, gula, lada` dipecah menjadi tiga bahan.

**Kamus `data/kamus_bahan.csv`** (kolom `varian,baku`), mulai dari 150–200 bahan terbanyak:

```
varian,baku
cabe rawit,cabai rawit
cengek,cabai rawit
lombok rawit,cabai rawit
telor,telur
telor ayam,telur
bwg merah,bawang merah
bamer,bawang merah
red onion,bawang merah
beef,daging sapi
```

**Penting:** fungsi normalisasi yang sama dipakai untuk **dokumen dan pertanyaan pengguna**. Kalau hanya dokumen yang dinormalisasi, query "cabe" tetap tidak cocok dengan dokumen "cabai".

**Representasi bahan untuk TF-IDF/BM25:** bahan multi-kata digabung menjadi satu token (`bawang_merah`, `cabai_rawit`). Tanpa ini, "bawang merah" pecah menjadi "bawang" dan "merah", sehingga "merah" ikut cocok dengan "cabai merah". Ini bisa dijadikan variasi eksperimen tambahan.

### 3.2 Fitur resep (Tugas 4)

Dihitung dari teks resep supaya hasil bisa disaring sesuai preferensi.

| Fitur | Cara menghitung | Dipakai untuk |
|---|---|---|
| `kategori` | kata kunci di judul (sudah ada di EDA bagian 4) | filter "mau masak ayam" |
| `skor_pedas` | jumlah cabai di bahan (0 = tidak ada, 1 = sedikit, 2 = sedang, 3 = banyak) | preferensi "gak pedas" |
| `metode` | kata kunci di langkah: goreng, rebus, tumis, kukus, bakar, panggang | "yang gak digoreng" |
| `alat` | oven, kukusan, panci presto, blender | "gak punya oven" |
| `kesulitan` | dari jumlah bahan dan langkah (mudah / sedang / sulit) | "yang simpel aja" |

### 3.3 Pemahaman pesan pengguna

Dikerjakan **rule-based dengan kamus**, bukan LLM, supaya hasilnya bisa diuji dan tetap jalan tanpa internet.

**a. Normalisasi teks.** Kamus slang kecil: `gak/ga/nggak/ndak → tidak`, `pake → pakai`, `sama → dan`, `bwg → bawang`, `udh → sudah`.

**b. Ekstraksi bahan.** Cocokkan n-gram (1–3 kata) pada pesan dengan daftar varian dan nama baku di kamus, frasa terpanjang dulu ("cabe rawit" diproses sebelum "cabe").

**c. Negasi → bahan dihindari.** Kata pemicu dalam jarak 3 kata sebelum bahan: `tanpa`, `tidak pakai`, `tidak suka`, `alergi`, `selain`.
`"ada ayam sama telur, tapi alergi udang"` → dimiliki: `ayam, telur`; dihindari: `udang`.

**d. Preferensi.**

| Pola | Preferensi |
|---|---|
| `tidak pedas`, `jangan pedas` | `skor_pedas ≤ 1` |
| `tidak punya oven`, `tanpa oven` | buang resep dengan `alat = oven` |
| `simpel`, `cepat`, `gampang` | `kesulitan = mudah` |
| `pedas`, `yang pedes` | urutkan `skor_pedas` tinggi lebih dulu |

**e. Deteksi intent** (dicek berurutan):

| Intent | Ciri | Contoh |
|---|---|---|
| `DI_LUAR_CAKUPAN` | kalori, gizi, diet, diabetes, kolesterol | "resep ini aman buat diabetes?" |
| `TANYA_LANJUT` | merujuk resep terakhir: urutan (`yang kedua`, `nomor 3`), nama resep, atau kata `caranya`, `langkah`, `pengganti`, `berapa lama` | "yang kedua gimana caranya?" |
| `LAINNYA` | `yang lain`, `ada lagi`, `selain itu` | "ada yang lain?" |
| `CARI_RESEP` | ada bahan yang terdeteksi | "aku punya tempe sama kecap" |
| `UMUM` | selain di atas | "halo", "makasih" |

**f. Bahan baru vs tambahan.** Pesan dengan kata `juga`, `tambah`, `ada juga` **menambah** bahan di state. Selain itu, bahan di pesan baru **menggantikan** bahan sebelumnya. Pengguna juga bisa mengubah daftar bahan langsung di sidebar.

### 3.4 Retrieval (Tugas 3)

Tiga metode dengan antarmuka yang sama: `search(query, k) → [(id, skor)]`.

| Metode | Implementasi | Catatan |
|---|---|---|
| TF-IDF | `TfidfVectorizer` + cosine similarity | bumbu dasar otomatis berbobot kecil karena IDF |
| BM25 | `rank_bm25.BM25Okapi` | parameter awal `k1=1.5`, `b=0.75` |
| Dense embedding | `intfloat/multilingual-e5-small` (atau `-base`) | awalan `"query: "` untuk pertanyaan dan `"passage: "` untuk dokumen; batas ±512 token, cukup karena 95% resep ≤ 234 kata |

**Teks yang di-index:**
- untuk TF-IDF/BM25: `judul + bahan_norm` (variasi: `+ langkah`)
- untuk embedding: `judul + bahan` (teks asli, variasi: dengan `bahan_norm`)

**Query yang dikirim ke retrieval:** daftar bahan hasil ekstraksi yang sudah dinormalisasi (untuk TF-IDF/BM25), atau kalimat asli pengguna (untuk embedding). Kedua cara bisa dibandingkan.

**Opsional, hybrid:** gabungkan BM25 dan embedding dengan *Reciprocal Rank Fusion*:
`skor_RRF(d) = Σ 1 / (60 + peringkat_d)`. Cukup jadi satu baris tambahan di tabel eksperimen.

### 3.5 Filter dan re-rank berdasarkan bahan yang dimiliki

Retrieval mengambil 20 kandidat, lalu:

1. **Filter.** Buang resep yang mengandung bahan dihindari atau melanggar preferensi (pedas, alat).
2. **Hitung coverage.** Bahan pokok dapur dianggap selalu tersedia dan tidak dihitung.
   ```
   bahan_inti  = bahan_norm resep − BAHAN_POKOK
   cocok       = bahan_inti ∩ bahan_pengguna
   kurang      = bahan_inti − bahan_pengguna
   coverage    = |cocok| / |bahan_inti|
   ```
3. **Skor akhir.** `skor = α · skor_retrieval_ternormalisasi + (1 − α) · coverage`. Nilai α dipilih dari data uji (mulai dari 0,5).
4. Ambil **top-5** untuk konteks LLM.

`BAHAN_POKOK` (bisa diubah pengguna di sidebar): air, garam, gula, minyak goreng, merica/lada, penyedap/kaldu bubuk, bawang merah, bawang putih.

Contoh hasil yang ditampilkan: **Tempe orek kecap** · cocok 3 dari 4 bahan inti · kurang: *cabai merah*.

### 3.6 State percakapan

```json
{
  "bahan_dimiliki": ["tempe", "kecap manis", "cabai rawit"],
  "bahan_dihindari": ["udang"],
  "preferensi": {"pedas_maks": null, "tanpa_alat": ["oven"], "kesulitan": null},
  "bahan_pokok": ["air", "garam", "gula", "minyak goreng", "bawang merah", "bawang putih"],
  "resep_terakhir": [812, 2045, 3310, 77, 1290],
  "resep_sudah_ditampilkan": [812, 2045, 3310, 77, 1290],
  "resep_dipilih": 2045,
  "riwayat": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
}
```

- `resep_terakhir` dipakai untuk menerjemahkan rujukan seperti "yang kedua" → `2045`.
- `resep_sudah_ditampilkan` dipakai intent `LAINNYA` supaya resep yang sama tidak muncul lagi.
- Riwayat yang dikirim ke LLM dibatasi 6 pesan terakhir supaya prompt tidak terlalu panjang.

### 3.7 Prompt LLM

**Instruksi sistem:**

```
Kamu asisten masak yang membantu pengguna memasak dari bahan yang mereka punya.
Aturan:
1. Rekomendasikan HANYA resep yang ada di bagian KONTEKS. Jangan mengarang resep lain.
2. Setiap kali menyebut resep, tulis id-nya dalam format [#id], misalnya "Tempe orek kecap [#812]".
3. Sebutkan bahan yang kurang untuk setiap resep yang direkomendasikan.
4. Kalau tidak ada resep di konteks yang cocok, katakan terus terang.
5. Untuk pertanyaan yang jawabannya tidak ada di konteks (mis. bahan pengganti), boleh menjawab
   dari pengetahuan umum, tetapi awali dengan "Ini saran umum, bukan dari resep:".
6. Jangan memberi informasi gizi atau saran kesehatan.
7. Jawab dalam bahasa Indonesia yang santai dan ringkas.
```

**Konteks untuk `CARI_RESEP` / `LAINNYA`** (sekitar 1.500 token untuk 5 resep):

```
KONTEKS
Bahan pengguna: tempe, kecap manis, cabai rawit
Preferensi: tidak pakai oven

[#812] Tempe orek kecap
Cocok: tempe, kecap manis, cabai rawit | Kurang: cabai merah
Bahan: 1 papan tempe | 3 sdm kecap manis | 5 cabai rawit | 2 cabai merah | ...
Langkah singkat: Potong tempe dan goreng. Tumis bumbu ... (2 langkah pertama)

[#2045] ...
```

**Konteks untuk `TANYA_LANJUT`:** satu resep yang dirujuk, dengan **semua** bahan dan langkah lengkap.

**Validasi jawaban:** ambil semua `[#id]` dari jawaban dengan regex. Kalau ada id yang tidak ada di konteks, jawaban ditandai *tidak grounded* (dicatat untuk evaluasi, dan di aplikasi bisa diminta ulang sekali).

### 3.8 Pilihan LLM ⚠️

Pemanggilan dibungkus satu fungsi `generate(pesan) → teks` di `src/llm.py`, dan pilihannya diatur lewat file `.env`.

| | API (mis. Claude Haiku 5.5, Gemini Flash) | Lokal lewat Ollama (mis. Qwen2.5 7B, Gemma 2 9B) |
|---|---|---|
| Kualitas bahasa Indonesia | lebih baik | cukup, tetapi lebih sering keluar dari instruksi |
| Biaya | berbayar per token (kecil untuk demo) | gratis |
| Kebutuhan perangkat | tidak ada | RAM ±8–16 GB, lebih lambat tanpa GPU |
| Risiko saat demo | butuh internet | jalan offline |

Kunci API disimpan di `.env` dan **tidak** dimasukkan ke zip atau repositori.

### 3.9 Antarmuka (Streamlit, Tugas 5)

```
┌──────────────────────┬──────────────────────────────────────────────┐
│ BAHAN SAYA           │  🧑 aku punya tempe, kecap, sama cabe rawit,  │
│ [tempe ×] [kecap ×]  │     tapi gak punya oven                       │
│ [cabai rawit ×]      │                                               │
│ + tambah bahan       │  🤖 Ada 3 resep yang pas:                     │
│                      │     1. Tempe orek kecap [#812]                │
│ BAHAN POKOK (ada)    │        kurang cabai merah saja                │
│ ☑ garam ☑ gula       │     2. ...                                    │
│ ☑ minyak ☑ bawang    │                                               │
│                      │  ┌ Tempe orek kecap · cocok 3/4 ───────────┐  │
│ PREFERENSI           │  │ Kurang: cabai merah                      │  │
│ ☐ tidak pedas        │  │ ▸ Bahan   ▸ Langkah                      │  │
│ ☑ tanpa oven         │  └──────────────────────────────────────────┘  │
│ Kesulitan: [semua ▾] │                                               │
│                      │  ┌──────────────────────────────────────────┐  │
│ ☐ Mode penguji       │  │ Ketik pesan...                       ➤   │  │
│ [Mulai ulang]        │  └──────────────────────────────────────────┘  │
└──────────────────────┴──────────────────────────────────────────────┘
```

- **Kartu resep** di bawah jawaban: judul, "cocok X/Y", bahan yang kurang, dan expander bahan/langkah lengkap.
- **Mode penguji** (opsional, berguna saat presentasi): menampilkan intent, bahan terdeteksi, dan skor retrieval/coverage tiap kandidat, supaya dosen bisa melihat pipeline NLP-nya bekerja.
- Dijalankan di `localhost`.

---

## 4. Contoh alur percakapan

| # | Pengguna | Proses | Jawaban (ringkas) |
|---|---|---|---|
| 1 | "aku punya tempe, kecap, sama cabe rawit, tapi gak punya oven" | intent `CARI_RESEP`; bahan: tempe, kecap manis, cabai rawit; preferensi: tanpa oven → retrieval → re-rank | 3 rekomendasi dengan [#id] dan bahan yang kurang |
| 2 | "yang kedua gimana caranya?" | `TANYA_LANJUT`; "kedua" → `resep_terakhir[1]` → konteks resep lengkap | langkah memasak resep #2045 |
| 3 | "kalau gak ada kecap manis bisa diganti apa?" | `TANYA_LANJUT` (kata "ganti"); resep dipilih tetap #2045 | "Ini saran umum, bukan dari resep: ..." |
| 4 | "ada yang lain?" | `LAINNYA`; kandidat berikutnya, id yang sudah tampil dibuang | 3 resep baru |
| 5 | "berapa kalorinya?" | `DI_LUAR_CAKUPAN` | penolakan sopan sesuai batasan masalah |

---

## 5. Evaluasi

| Yang diukur | Data | Metrik | Menjawab |
|---|---|---|---|
| Retrieval (6 konfigurasi: 3 metode × dengan/tanpa normalisasi) | `data/eval/test_queries.csv`, 50–100 query | Recall@5, Recall@10, MRR, Hit@5 | RM 2 dan 3 |
| Re-rank coverage (opsional) | data uji yang sama | sama, dibandingkan metode terbaik tanpa re-rank | pendukung |
| Ekstraksi bahan dari kalimat (opsional) | anotasi bahan pada data uji | precision, recall, F1 | pendukung |
| Kualitas jawaban LLM | ±20 percakapan | penilaian manual: relevan (0/1), grounded (0/1, dibantu validasi `[#id]`), kejelasan bahasa (1–3) | RM 1 |

**Catatan Recall@k:** kalau satu query punya banyak resep relevan (misalnya 40 resep berisi tempe + kecap), Recall@5 paling tinggi hanya 5/40. Karena itu laporkan juga **Hit@5** (minimal satu resep relevan masuk top-5), atau batasi `relevant_ids` ke resep yang paling cocok saja. Putuskan sebelum Tugas 2 dikerjakan.

---

## 6. Struktur kode yang diusulkan

```
uas_chatbot_resep/
  app.py                      ← antarmuka Streamlit
  .env.example                ← contoh pengaturan LLM (tanpa kunci asli)
  src/
    normalisasi.py            ← bersihkan_bahan, muat kamus, ekstraksi bahan dari kalimat
    fitur.py                  ← kategori, skor_pedas, metode, alat, kesulitan
    retrieval.py              ← TfidfRetriever, BM25Retriever, DenseRetriever
    rerank.py                 ← filter preferensi, coverage, skor akhir
    dialog.py                 ← state, deteksi intent, resolusi "yang kedua"
    prompt.py                 ← template prompt dan validasi [#id]
    llm.py                    ← generate(): API atau Ollama
  data/
    kamus_bahan.csv           ← Tugas 1
    processed/recipes_clean.csv
    eval/test_queries.csv     ← Tugas 2
    index/                    ← index yang sudah dibangun
  notebooks/
    02_preprocessing.ipynb    ← Tugas 1
    03_data_uji.ipynb         ← Tugas 2
    04_retrieval.ipynb        ← Tugas 3
    05_fitur_resep.ipynb      ← Tugas 4
    06_evaluasi_jawaban.ipynb ← Tugas 5
```

Notebook dipakai untuk eksperimen dan angka laporan. Kode yang dipakai aplikasi ditaruh di `src/`, supaya notebook dan aplikasi memakai fungsi yang sama.

---

## 7. Pemetaan ke tugas

| Komponen rancangan | Tugas di `PANDUAN_UAS.md` |
|---|---|
| 3.1 Preprocessing dan normalisasi | Tugas 1 |
| 5 Data uji | Tugas 2 |
| 3.4 Retrieval | Tugas 3 |
| 3.2 Fitur resep, 3.5 filter preferensi | Tugas 4 |
| 3.3 Pemahaman pesan, 3.5 re-rank, 3.6 state, 3.7 prompt, 3.8 LLM, 3.9 antarmuka | Tugas 5 |

Urutan tetap **1 → 2 → 3**, Tugas 4 paralel, Tugas 5 terakhir. Komponen 3.3 (pemahaman pesan) memakai kamus dari Tugas 1, jadi bisa mulai dikerjakan begitu kamus jadi.

---

## 8. Keputusan yang masih terbuka ⚠️

1. **LLM:** API atau lokal (tanya dosen).
2. **Definisi relevan di data uji:** semua resep yang memuat bahan query, atau hanya beberapa yang paling cocok (memengaruhi Recall@k).
3. ~~**229 resep yang dibuang saat pembersihan.**~~ **Sudah diputuskan: opsi (b).** 227 resep dimasukkan kembali (2 lainnya memang tanpa bahan), langkah satu paragraf dipecah per kalimat, data menjadi 14.942 resep dengan id lama tetap. Catatan awal: Di slide dan notebook tertulis "tanpa bahan/langkah", padahal resep-resep ini lengkap. Langkahnya hanya ditulis dalam satu paragraf tanpa pemisah `--` (median 32 kata, 192 resep ≥ 20 kata). Pilihannya: (a) tetap 14.715 resep dan label diperbaiki menjadi "langkah tidak terpisah", atau (b) filter di `scripts/prepare_data.py` diubah dari `> 1` menjadi `> 0` sehingga data menjadi 14.944 resep, dengan konsekuensi angka EDA di slide berubah.
4. **Fitur pembeda (personalisasi, stok bahan, pengingat bahan hampir rusak):** rancangan ini sudah menyiapkan state preferensi dan fitur resep. Pencatatan stok dan pengingat belum dimasukkan karena belum disepakati.
