# Chatbot Rekomendasi Resep dari Bahan yang Tersedia

Proyek UAS Natural Language Processing. Pengguna mengetik bahan yang ada di rumah dengan bahasa sehari-hari, lalu chatbot mencari resep masakan Indonesia yang cocok dan menjawab pertanyaan lanjutannya.

Contoh: `aku punya tempe sama kecap, masak apa ya?`

## Isi

- [Fitur](#fitur)
- [Cara kerja](#cara-kerja)
- [Cara menjalankan](#cara-menjalankan)
- [Cara memakai aplikasi](#cara-memakai-aplikasi)
- [Hasil](#hasil)
- [Struktur folder](#struktur-folder)
- [Keterbatasan](#keterbatasan)
- [Sumber data](#sumber-data)

## Fitur

- Mencari resep dari bahan yang dimiliki, dan menunjukkan bahan yang masih kurang
- Mencari resep dari nama masakan
- Memahami bahasa santai, singkatan, dan salah ketik ringan (`ayam cbe gram` dibaca `ayam cabe garam`)
- Menyaring bahan yang tidak ada, tidak disukai, atau memicu alergi
- Menyarankan bahan pengganti dari daftar bersumber, lengkap dengan tautannya
- Menjawab pertanyaan tentang resep (takaran, cara masak) dan tips memasak
- Menolak pertanyaan di luar topik serta pertanyaan kesehatan dan gizi

## Cara kerja

Sistem memakai **RAG hibrida** (*Retrieval-Augmented Generation*):

```
pesan pengguna
   │
   ▼
perbaikan ejaan → pemahaman pesan (aturan) → normalisasi nama bahan
   │
   ▼
BM25 (14.942 resep) → saring preferensi dan alergi → re-rank
   │
   ├── daftar ide dan isi resep ........ disusun kode langsung dari data
   └── pembuka resep, jawaban pertanyaan ... ditulis LLM dengan resep sebagai konteks
   │
   ▼
validasi → jawaban
```

Daftar resep tidak ditulis LLM karena model lokal terbukti kadang mengarang resep.

## Cara menjalankan

### 1. Yang dibutuhkan

- Python 3.11 atau lebih baru (dikembangkan dengan Python 3.13)
- [Ollama](https://ollama.com/download) untuk menjalankan LLM di komputer sendiri (sekitar 3,3 GB untuk gemma3:4b), **atau** API key Gemini

Aplikasi diuji di Windows 11 dengan RAM 12 GB dan GPU 6 GB. Tanpa GPU tetap bisa, tetapi jawaban LLM lebih lambat.

### 2. Pasang library

Jalankan dari folder proyek:

```bash
python -m venv .venv
```

```bash
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

### 3. Siapkan LLM

**Pilihan A: Ollama (lokal, default)**

```bash
ollama pull gemma3:4b
```

Pastikan Ollama menyala. Kalau belum, jalankan `ollama serve` di terminal lain.

**Pilihan B: Gemini (API)**

Buat API key gratis di [Google AI Studio](https://aistudio.google.com/apikey). Dengan pilihan ini, pesan pengguna dikirim ke server Google.

### 4. Buat file `.env`

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

| Pilihan | Isi `.env` |
|---|---|
| Ollama | Tidak perlu diubah (`LLM_PROVIDER=ollama`, `LLM_MODEL=gemma3:4b`) |
| Gemini | `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, dan `GEMINI_API_KEY=...` |

> Jangan mengunggah `.env` ke GitHub. File ini sudah ada di `.gitignore`.

### 5. Jalankan aplikasi

```bash
python -m streamlit run app.py
```

Buka `http://localhost:8501`. Pertama kali dibuka, aplikasi memuat data resep dan model sehingga perlu menunggu sebentar.

## Versi website

Hasil akhir dijalankan lokal dengan gemma3:4b (Ollama). Versi Vercel hanya acuan tampilan dan alur kerja yang disepakati kelompok; tampilannya sama persis dengan versi lokal.

Selain Streamlit, ada versi website: `public/` (HTML/CSS/JS tanpa build, mengikuti desain Figma v2) dan `api/index.py` (FastAPI yang membungkus `Chatbot`). Server tidak menyimpan percakapan; status sesi disimpan di browser dan dikirim setiap pesan.

Jalankan lokal dengan gemma3:4b (langkah 3 di atas: `ollama pull gemma3:4b`, `.env` dari `.env.example` tanpa diubah):

```bash
git pull
pip install -r api/requirements.txt uvicorn
uvicorn api.index:app --port 8000     # buka http://localhost:8000
```

Label "LLM siap" di kiri bawah berarti Ollama menyala dan gemma3:4b sudah diunduh.

Deploy ke Vercel: impor repo, biarkan Framework Preset "Other", lalu isi Environment Variables `LLM_PROVIDER`, `LLM_MODEL`, dan kunci API sesuai `.env.example`. Pengaturan fungsi dan file data ada di `vercel.json`. Tanpa kunci LLM, daftar resep, katalog, dan resep lengkap tetap jalan; hanya jawaban bebas yang tidak tersedia.

## Cara memakai aplikasi

| Mau apa | Contoh pesan |
|---|---|
| Cari ide dari bahan | `aku punya ayam, kentang, sama wortel` |
| Bahan terbatas | `cuma punya telur doang` |
| Dengan preferensi | `punya udang dan jagung, jangan pedes ya` |
| Tanpa bahan tertentu | `punya daging sapi tapi gak ada santan` |
| Alergi | `aku alergi udang, punya tahu dan sawi` |
| Cari nama masakan | `mau masak ayam goreng mentega` |
| Ide murah atau cepat | `akhir bulan mau yang murah, masak apa ya?` |
| Lihat resep lengkap | `resep nomor 2` |
| Minta pilihan lain | `ide lagi` |
| Tanya tentang resep | `garamnya secukupnya itu berapa?` |
| Tanya bahan pengganti | `santan bisa diganti apa?` |
| Tips memasak | `kenapa santan pecah?` |

Arti tanda pada daftar resep:

- ✅ bisa langsung dimasak dengan bahan yang disebut (bumbu pokok seperti garam, gula, minyak, dan bawang dianggap ada)
- 🛒 bahan yang masih kurang
- *tidak memakai* berarti resep itu tidak memakai bahan yang kamu sebut

Takaran bertanda "perkiraan" adalah saran umum, bukan dari resep aslinya.

### Kalau ada masalah

| Masalah | Solusi |
|---|---|
| `LLM belum siap: Server Ollama tidak bisa dihubungi` | Jalankan `ollama serve` |
| `Model 'gemma3:4b' belum diunduh` | Jalankan `ollama pull gemma3:4b` |
| `LLM belum siap: ..._API_KEY belum diisi` | Periksa isi `.env`, lalu jalankan ulang aplikasi |
| Jawaban pertama lama | Model sedang dimuat ke memori; jawaban berikutnya lebih cepat |
| Bahan pengganti bersumber tidak muncul | Pastikan `openpyxl` terpasang |

Daftar resep dari bahan tetap bisa dipakai walaupun LLM mati.

## Hasil

**Retrieval** (61 pertanyaan template, 14.942 resep):

| Metode | MRR tanpa normalisasi (teks bersih) | MRR dengan normalisasi |
|---|---|---|
| **BM25** | 0,732 | **0,862** |
| TF-IDF | 0,594 | 0,722 |
| Embedding (multilingual-e5-small) | 0,277 | 0,372 |

Normalisasi nama bahan menaikkan MRR secara signifikan pada ketiga metode (Wilcoxon, p < 0,05). Data uji dibuat dari template dan bergantung pada kamus yang sama.

**Perbandingan LLM** (36 soal, penilaian otomatis; isi jawaban 24 soal dinilai dengan LLM-as-a-judge):

| Model | Patuh aturan | Isi benar | Median waktu |
|---|---|---|---|
| gemini-3.5-flash-lite | 36/36 | 23/24 | 4,0 detik |
| gemma3:4b | 25/36 | 16/24 | 4,9 detik |
| qwen2.5:7b | 21/36 | 15/24 | 6,8 detik |

**Uji pendahuluan oleh anggota kelompok** (6 pertanyaan, 109 resep, 1 penilai): chatbot memperoleh nDCG@5 tertinggi (0,588), tetapi perbedaannya belum signifikan (Friedman, p = 0,172).

## Struktur folder

```
app.py                  aplikasi Streamlit
requirements.txt        library untuk aplikasi
requirements_uas.txt    library untuk notebook dan eksperimen
.env.example            contoh pengaturan LLM
src/
  chatbot.py            alur percakapan
  dialog.py             pemahaman pesan
  normalisasi.py        pembersihan dan normalisasi nama bahan
  ejaan.py              perbaikan salah ketik
  bahan_app.py          bahan tambahan dan perapian nama bahan
  retrieval.py          TF-IDF, BM25, embedding
  prompt.py             prompt LLM, re-rank, validasi
  peran.py, fitur.py    peran bahan dan fitur resep
  kepentingan.py        frekuensi bahan pada resep sejenis
  pengganti.py          bahan pengganti bersumber
  llm.py                Ollama, Gemini, Claude
  banding.py            perbandingan LLM
notebooks/              01 EDA sampai 08 evaluasi re-rank
scripts/                unduh dan persiapan data, uji manual, hitung batas
data/
  processed/            data resep bersih
  kamus_bahan.csv       kamus normalisasi (481 entri)
  pengganti_bahan*      bahan pengganti dan sumbernya
  eval/                 data uji dan hasil evaluasi
```

Data mentah dan cache embedding tidak disertakan. Untuk menjalankan ulang eksperimen:

```bash
pip install -r requirements_uas.txt
```

```bash
python scripts/download_data.py
```

Cache embedding dibuat otomatis oleh notebook yang membutuhkannya. `notebooks/06` berasal dari chatbot versi lama dan digantikan oleh notebook 07 dan 08.

## Keterbatasan

- Data resep berasal dari Cookpad (2018) dan berpusat pada ayam, sapi, kambing, ikan, udang, tahu, tempe, dan telur. Resep dari bahan lain sedikit.
- Jawaban tips umum ditulis LLM tanpa retrieval dan bisa keliru.
- Penyaringan alergi belum lengkap. Selalu periksa sendiri bahan resepnya; chatbot ini bukan sumber informasi medis.
- Sebagian evaluasi masih kecil (satu penilai, enam pertanyaan) dan sebagian memakai LLM-as-a-judge.

## Sumber data

- Dataset: [Sultannn/id_recipe](https://huggingface.co/datasets/Sultannn/id_recipe) (HuggingFace), berasal dari [Indonesian Food Recipes](https://www.kaggle.com/datasets/canggih/indonesian-food-recipes) (Kaggle), yang dikumpulkan dari Cookpad pada 2018
- Bahan pengganti: 15 sumber (62 baris, 49 dipakai), lihat `data/pengganti_bahan.csv`

Proyek ini dibuat untuk keperluan akademik.
