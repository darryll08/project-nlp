# Panduan Pengerjaan — Chatbot Rekomendasi Resep (UAS NLP)

> Baca bagian 1–4 dulu untuk paham konteks, lalu pilih tugas di bagian 6.

---

## 1. Ringkasan proyek

| | |
|---|---|
| **Judul** | Chatbot Rekomendasi Resep dari Bahan yang Tersedia |
| **Tema** | Kuliner Indonesia, data `Sultannn/id_recipe` (HuggingFace) |
| **Masalah** | Sisa makanan adalah sampah terbesar di Indonesia (39,87%, KLHK 2024). Bahan di rumah tangga sering terbuang karena lupa stok atau tidak tahu mau dimasak apa |
| **Solusi** | Chatbot: user mengetik bahan yang dimiliki (bahasa sehari-hari) → sistem mencari resep nyata yang cocok → LLM menyusun jawaban dan bisa ditanya lanjut |
| **Metode** | **RAG hibrida** (Retrieval-Augmented Generation): daftar dan isi resep dari kode, penjelasan resep dari LLM (gemma3:4b) |
| **Eksperimen inti** | (1) Membandingkan retrieval **TF-IDF vs BM25 vs dense embedding**; (2) mengukur pengaruh **normalisasi nama bahan**. Metrik: **Recall@k** dan **MRR** |

Latar belakang lengkap, rumusan masalah, tujuan, dan batasan ada di `docs/latar_belakang.md`.

---

## 2. Isi paket

```
PANDUAN_UAS.md              ← file ini
requirements_uas.txt        ← library Python yang dibutuhkan
.env.example                ← contoh pengaturan LLM (salin jadi .env, JANGAN bagikan .env)
data/
  raw/id_recipe/data/       ← dataset asli (parquet, dari HuggingFace)
  processed/recipes.csv     ← dataset bersih, SIAP PAKAI (14.942 resep)
  processed/recipes_clean.csv ← + kolom bahan_norm (hasil notebook 02)
  processed/recipes_fitur.csv ← fitur pedas/metode/alat/kesulitan (hasil notebook 05)
  kamus_bahan.csv           ← kamus normalisasi varian → baku (boleh diedit)
  eval/test_queries.csv     ← data uji retrieval (PERLU DICEK MANUAL)
  eval/test_queries_manual.csv ← pertanyaan tulisan kelompok (masih kosong)
  eval/hasil_retrieval.csv  ← tabel hasil eksperimen (notebook 04)
  index/                    ← cache embedding (dibuat otomatis, boleh dihapus)
scripts/
  download_data.py          ← unduh ulang dataset asli dari HuggingFace
  prepare_data.py           ← ubah parquet → recipes.csv
src/                        ← kode bersama notebook dan aplikasi
  normalisasi.py            ← pembersihan bahan, kamus, ekstraksi bahan dari kalimat
  fitur.py                  ← kategori, skor pedas, metode, alat, kesulitan
  retrieval.py              ← TF-IDF, BM25, embedding, RRF
  dialog.py                 ← intent, preferensi, rujukan "yang kedua"
  prompt.py                 ← prompt LLM, re-rank coverage, validasi [#id]
  llm.py                    ← pemanggilan LLM (Ollama, Gemini API, atau Claude API)
  chatbot.py                ← alur satu sesi percakapan (dipakai app.py dan notebook 07)
  ejaan.py                  ← perbaikan salah ketik ringan
  bahan_app.py              ← bahan tambahan untuk membaca pesan, perapian nama bahan yang tampil
  peran.py                  ← peran bahan: utama / pelengkap / opsional
  banding.py                ← soal, metrik, dan lembar nilai perbandingan LLM
app.py                      ← demo Streamlit (streamlit run app.py)
notebooks/
  01_eda.ipynb              ← EDA lengkap
  02_preprocessing.ipynb    ← Tugas 1: pembersihan + kamus normalisasi
  03_data_uji.ipynb         ← Tugas 2: data uji retrieval
  04_retrieval.ipynb        ← Tugas 3: eksperimen TF-IDF vs BM25 vs embedding
  05_fitur_resep.ipynb      ← Tugas 4: fitur resep untuk personalisasi
  06_evaluasi_jawaban.ipynb ← Tugas 5: pipeline RAG + evaluasi jawaban LLM (masih logika chatbot lama)
  07_perbandingan_llm.ipynb ← perbandingan 3 LLM: gemma3:4b, qwen2.5:7b, gemini-3.5-flash-lite
  08_evaluasi_rerank.ipynb  ← evaluasi re-rank pada data terbaru (menggantikan bagian 4 notebook 06)
docs/
  latar_belakang.md         ← Bab 1: latar belakang, rumusan, tujuan, batasan, daftar pustaka
  desain_sistem.md          ← rancangan sistem (dasar Bab 3)
  figures/                  ← grafik EDA dan hasil (PNG)
presentasi/
  progress1.pptx            ← slide progress 1
```

Semua notebook sudah dijalankan dan output-nya tersimpan. Jalankan dari folder `notebooks/` sesuai urutan nomor kalau data berubah.

---

## 3. Setup

Butuh **Python 3.10+**.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -r requirements_uas.txt
```

Kalau ingin membuat ulang dataset dari nol (opsional, `recipes.csv` sudah ada):

```bash
python scripts/download_data.py
python scripts/prepare_data.py
```

---

## 4. Dataset

**Sumber:** Cookpad Indonesia (diambil 23 Feb 2018) → Kaggle *Indonesian Food Recipes* (canggih) → HuggingFace `Sultannn/id_recipe` (lisensi MIT).
Link: https://huggingface.co/datasets/Sultannn/id_recipe

**Pembersihan:** 15.641 resep → buang 48 kosong, 649 duplikat, 2 tanpa bahan → **14.942 resep**. Sebanyak 227 resep yang langkahnya ditulis dalam satu paragraf (tanpa pemisah `--`) tetap dipakai; langkahnya dipecah per kalimat, dan id-nya 14715–14941 supaya id lama tidak bergeser.

**Kolom `data/processed/recipes.csv`:**

| Kolom | Isi | Contoh |
|---|---|---|
| `id` | nomor resep (0–14714) | `6` |
| `judul` | nama masakan | `Tempe masak kecap pedas gurih` |
| `bahan` | daftar bahan, dipisah ` \| ` | `1 papan tempe \| 5 buah bawang merah \| ...` |
| `langkah` | langkah memasak, dipisah ` \| ` | `Potong tempe... \| Tumis bumbu halus...` |

Cara baca:

```python
import pandas as pd
df = pd.read_csv("data/processed/recipes.csv")
df["bahan_list"] = df["bahan"].str.split(r" \| ")
df["langkah_list"] = df["langkah"].str.split(r" \| ")
```

**Temuan EDA yang penting untuk tahap berikutnya** (detail di `notebooks/01_eda.ipynb`):

- Median 12 bahan, 5 langkah, 128 kata per resep; 95% resep ≤ 234 kata → **1 resep = 1 dokumen**, tidak perlu chunking.
- Bumbu dasar sangat dominan (bawang putih 12.452×, garam 9.843×) → perlu pembobotan **IDF**.
- Penulisan bahan tidak seragam: *cabe rawit* 2.456× vs *cabai rawit* 600×, *telur* vs *telor*, salah ketik *bwg merah* → perlu **kamus normalisasi**.
- 7.406 baris bahan sebenarnya judul subbagian (`Bahan Bumbu :`), 24.563 baris berisi takaran tidak pasti (`secukupnya`), 578 baris berisi beberapa bahan sekaligus (`garam, gula, lada`).
- Kategori bahan utama tidak ada di dataset; bisa ditebak dari judul (Sapi 2.273, Tahu 2.207, Telur 2.030, Tempe 2.000, Seafood 1.985, Ayam 1.925, Ikan 1.693, Kambing 1.445).

---

## 5. Status

| | Status |
|---|---|
| Topik, latar belakang, rumusan, tujuan, batasan | ✅ Selesai (`docs/latar_belakang.md`) |
| Dataset diunduh dan dibersihkan | ✅ Selesai (`data/processed/recipes.csv`) |
| EDA + grafik | ✅ Selesai (`notebooks/01_eda.ipynb`) |
| Slide progress 1 | ✅ Selesai (`presentasi/progress1.pptx`) |
| Preprocessing bahan + kamus normalisasi | ✅ Notebook 02 (kandidat tambahan kamus di bagian 6 perlu dicek) |
| Data uji (evaluasi) | 🟡 61 pertanyaan template **sudah dicek manusia** (3 dibuang); label resep bertanda berasal dari **saran AI yang disetujui kelompok** (lihat `docs/laporan_tahapan.md` bagian 7). Pertanyaan manual belum dinilai (`lembar_cek_data_uji.xlsx`, sheet Manual) |
| Eksperimen retrieval | ✅ Notebook 04 dengan MRR, Recall, Hit, P, dan nDCG@5/10. Angka bisa berubah sedikit setelah pertanyaan manual ditambahkan |
| Fitur resep untuk personalisasi | ✅ Notebook 05 |
| Pipeline RAG + evaluasi jawaban LLM | 🟡 Notebook 06 sudah dijalankan dengan Ollama `qwen2.5:7b` (GPU). 24 jawaban ada di `data/eval/jawaban_llm.csv` dan berasal dari chatbot versi lama, jadi **jangan dinilai**; digantikan notebook 07 |
| Perbandingan 3 LLM | 🟡 Notebook 07 (36 soal), ketiga model sudah dijalankan. **Belum dinilai manual**: isi `data/eval/lembar_nilai_llm.xlsx` (72 jawaban), jangan buka `kunci_penilaian_llm.csv` dulu |
| Batas "bahan penting" | 🟡 Isi `data/eval/lembar_penting_penilai1.xlsx` dan `..._penilai2.xlsx` (100 pasangan; **penilai 1 sudah diisi AI/Claude**, penilai 2 harus manusia), lalu `python scripts/hitung_batas.py`. Jangan buka `kunci_penting.csv` dulu. Belum dipasang ke chatbot |
| Daftar bahan pengganti | 🟡 `data/pengganti_bahan_cek.xlsx`: 62 baris bersumber, terpasang di chatbot (hanya baris `ya`). Kolom `dicek` diisi Claude (AI): 49 ya, 13 tidak; **belum diperiksa ulang anggota kelompok** |
| Rancangan jawaban | ✅ **Opsi B (RAG hibrida)** dipilih 22 Nov 2026. Uji komentar LLM pada daftar: `data/eval/uji_komentar_daftar.csv`, lihat laporan bagian 10.4 |
| Antarmuka demo (Streamlit) | ✅ `app.py` |

**Hasil notebook 04** (61 pertanyaan template, sudah dicek manual dengan relevansi bertingkat 2/1/0, data 14.942 resep; pertanyaan manual belum ditambahkan):

| Metode | MRR mentah | MRR bersih | MRR normalisasi | nDCG@10 normalisasi |
|---|---|---|---|---|
| TF-IDF | 0,491 | 0,594 | 0,722 | 0,483 |
| **BM25** | 0,734 | 0,732 | **0,862** | **0,691** |
| Embedding (e5-small) | 0,315 | 0,277 | 0,372 | 0,197 |

Normalisasi menaikkan MRR secara signifikan di ketiga metode (uji Wilcoxon, p < 0,05). Catatan: definisi relevan di data uji memakai `bahan_norm`, jadi data uji sendiri ikut bergantung pada kamus. Ini perlu disebut di laporan sebagai keterbatasan, dan menjadi alasan pertanyaan manual perlu ditambahkan.

**Belum diputuskan (tanyakan ke dosen):**
- (Opsional, aplikasi sekarang memakai gemma lokal) Boleh memakai LLM API (Claude/Gemini/GPT) atau harus model lokal (mis. lewat Ollama)? Notebook 07 membandingkan keduanya.
- Format laporan akhir dan progress berikutnya.

**Arah pembeda produk (masih didiskusikan, belum final):** personalisasi berbasis data, yaitu profil pengguna dari obrolan dan riwayat masak, fitur resep yang dihitung dari teks (skor pedas, alat, kesulitan), serta pencatatan stok bahan dan pengingat bahan yang hampir rusak. Alasannya: fitur yang bisa didapat dengan satu prompt ke ChatGPT bukan pembeda.

---

## 6. Tugas berikutnya

Urutan disarankan: **1 → 2 → 3**. Tugas 4 bisa dikerjakan paralel dengan 2–3. Tugas 5 terakhir.

### Tugas 1 — Preprocessing bahan + kamus normalisasi

**Tujuan:** dari setiap baris bahan, ambil **nama bahannya saja** dalam bentuk baku.

`"15 buah cabe rawit merah (iris)"` → `"cabai rawit"`

Langkah:
1. Buang baris yang berupa judul subbagian (diakhiri `:`).
2. Pecah baris berisi beberapa bahan (`garam, gula, lada` → 3 bahan).
3. Huruf kecil, buang isi kurung, angka, satuan (gr, sdm, siung, buah, btr, ...), kata takaran (secukupnya, sedikit), dan keterangan olahan (iris, cincang, haluskan, ...). Fungsi `bersihkan_bahan()` di notebook EDA bagian 5 bisa jadi titik awal.
4. Buat **kamus normalisasi** `data/kamus_bahan.csv` (kolom `varian,baku`), mulai dari ±100–200 bahan terbanyak. Contoh: `cabe rawit,cabai rawit` · `telor,telur` · `bwg merah,bawang merah` · `red onion,bawang merah`.
5. Simpan hasil ke `data/processed/recipes_clean.csv` dengan kolom tambahan `bahan_norm` (nama bahan baku dipisah ` | `).

**Selesai jika:** setiap resep punya `bahan_norm`, dan variasi seperti cabe/cabai/lombok sudah tergabung.

### Tugas 2 — Data uji

**Tujuan:** 50–100 pertanyaan contoh beserta resep yang benar, untuk mengukur retrieval.

Format `data/eval/test_queries.csv`:

| query | relevant_ids |
|---|---|
| aku punya tempe, kecap, sama cabe, masak apa? | 812;2045;3310 |

Cara semi-otomatis:
1. Ambil resep acak (sebar merata ke 8 kategori bahan utama).
2. Pilih 2–4 bahan utamanya (bukan bumbu dasar), tulis jadi kalimat santai. Variasikan gaya: ada yang pakai typo/singkatan (*telor*, *bwg*), ada yang formal.
3. Cari resep lain yang juga cocok (mis. semua resep yang mengandung semua bahan itu), cek manual, masukkan id-nya ke `relevant_ids`.

**Selesai jika:** ≥50 query, tiap query punya ≥1 id relevan yang sudah dicek manusia.

### Tugas 3 — Eksperimen retrieval

**Tujuan:** menjawab rumusan masalah 2 dan 3.

| Metode | Library |
|---|---|
| TF-IDF + cosine similarity | `sklearn.feature_extraction.text.TfidfVectorizer` |
| BM25 | `rank_bm25` |
| Dense embedding | `sentence-transformers` dengan `intfloat/multilingual-e5-small` (atau `-base`). Catatan: model e5 butuh awalan `"query: "` untuk pertanyaan dan `"passage: "` untuk dokumen |

Dokumen yang di-index: judul + bahan (coba juga judul + bahan + langkah).

Jalankan setiap metode **dua kali**: dengan bahan mentah dan dengan `bahan_norm` (hasil Tugas 1). Hitung **Recall@5, Recall@10, MRR** pada data uji (Tugas 2).

Tabel hasil yang dituju:

| Metode | Normalisasi | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
| TF-IDF | tidak | | | |
| TF-IDF | ya | | | |
| BM25 | tidak | | | |
| BM25 | ya | | | |
| Embedding | tidak | | | |
| Embedding | ya | | | |

**Selesai jika:** tabel terisi dan ada notebook yang bisa dijalankan ulang.

### Tugas 4 — Fitur resep untuk personalisasi

**Tujuan:** setiap resep diberi atribut yang dihitung dari teksnya, supaya rekomendasi bisa disaring sesuai profil pengguna.

| Fitur | Cara menghitung (awal) |
|---|---|
| `skor_pedas` | jumlah cabai di bahan (mis. "15 buah cabe rawit" → tinggi) |
| `alat` | kata kunci di langkah: oven/panggang → oven; kukus → kukusan; dll. |
| `kesulitan` | dari jumlah bahan dan jumlah langkah |
| `metode` | goreng, rebus, tumis, kukus, bakar (dari langkah) |
| `kategori` | bahan utama dari judul (lihat notebook EDA bagian 4) |

**Selesai jika:** `recipes_clean.csv` punya kolom-kolom ini dan ada statistik singkatnya (mis. "X% resep tergolong pedas").

### Tugas 5 — RAG + LLM + antarmuka

1. Pakai retrieval terbaik dari Tugas 3 untuk mengambil top-5 resep.
2. Susun prompt: pertanyaan user + 5 resep → LLM menjawab rekomendasi + alasan + langkah singkat. Instruksikan LLM **hanya merekomendasikan dari resep yang diberikan**.
3. Simpan riwayat chat agar bisa ditanya lanjut.
4. Antarmuka demo: **Streamlit** atau **Gradio**.
5. Evaluasi jawaban LLM secara manual pada ±20 contoh (relevan? sesuai resep?).

LLM menunggu jawaban dosen (API vs lokal).

---

## 7. Konvensi kerja

- Jangan ubah `data/processed/recipes.csv`; simpan hasil olahan ke file baru (mis. `recipes_clean.csv`).
- Satu tugas = satu notebook atau skrip dengan nama berurutan: `notebooks/02_preprocessing.ipynb`, `03_data_uji.ipynb`, `04_retrieval.ipynb`, ...
- Catat setiap angka hasil eksperimen beserta pengaturannya, karena nanti masuk laporan.
