"""Buat docs/lampiran.docx dari data proyek.

    python scripts/buat_lampiran.py

Aman dijalankan ulang, misalnya setelah lembar nilai diisi. Bagian yang masih perlu dilengkapi kelompok ditandai kuning.
Kalau dokumennya sudah kalian sunting sendiri, salin dulu karena file ini akan ditulis ulang.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA, EVAL, OUT = ROOT / "data", ROOT / "data" / "eval", ROOT / "docs" / "lampiran.docx"
FONT = "Times New Roman"
NAMA_MODEL = {"ollama:gemma3:4b": "gemma3:4b", "ollama:qwen2.5:7b": "qwen2.5:7b",
              "gemini:gemini-3.5-flash-lite": "gemini-3.5-flash-lite"}
KONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


# ---------------------------------------------------------------- alat bantu
def bersih(x) -> str:
    return "" if pd.isna(x) else KONTROL.sub("", str(x)).strip()


def gaya(doc):
    def atur(nama, ukuran, tebal=False, sebelum=0, sesudah=6, **kw):
        s = doc.styles[nama]
        s.font.name, s.font.size, s.font.bold = FONT, Pt(ukuran), tebal
        s.font.color.rgb = RGBColor(0, 0, 0)
        s.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
        for t in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            s.element.rPr.rFonts.attrib.pop(qn(t), None)
        s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(sebelum), Pt(sesudah)
        s.paragraph_format.keep_with_next = kw.get("lanjut", False)
        s.paragraph_format.line_spacing = kw.get("spasi", 1.15)
    atur("Normal", 12)
    atur("Title", 18, True, 0, 12)
    batas = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if batas is not None:  # garis biru bawaan gaya Title
        doc.styles["Title"].element.pPr.remove(batas)
    atur("Heading 1", 14, True, 0, 8, lanjut=True)
    atur("Heading 2", 12, True, 12, 4, lanjut=True)
    atur("Caption", 11, False, 8, 4, lanjut=True)
    for nama in ("List Bullet", "List Number"):
        atur(nama, 12, False, 0, 3)


def p(doc, teks="", gaya_p=None, isi_sendiri=False):
    """Paragraf; **tebal** didukung. isi_sendiri=True: ditandai kuning karena perlu dilengkapi kelompok."""
    par = doc.add_paragraph(style=gaya_p)
    for n, b in enumerate(re.split(r"\*\*", teks)):
        if b:
            r = par.add_run(KONTROL.sub("", b))
            r.bold = True if n % 2 else None
            if isi_sendiri:
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return par


def field(par, kode, tampil="1"):
    for jenis, isi in (("begin", None), (None, kode), ("separate", None), ("t", tampil), ("end", None)):
        r = par.add_run()
        if jenis in ("begin", "separate", "end"):
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), jenis)
        elif jenis == "t":
            e = OxmlElement("w:t"); e.text = isi
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = isi
        r._r.append(e)


def tabel(doc, kolom, baris, lebar, judul=None, ukuran=9, tebal_pertama=False):
    if judul:
        doc.add_paragraph(judul, style="Caption")
    t = doc.add_table(rows=1, cols=len(kolom))
    t.style, t.autofit = "Table Grid", False
    for k, (nama, w) in enumerate(zip(kolom, lebar)):
        t.columns[k].width = Cm(w)
    def isi(sel, teks, tebal=False):
        for n, b in enumerate(bersih(teks).split("\n")):
            par = sel.paragraphs[0] if n == 0 else sel.add_paragraph()
            par.paragraph_format.space_after, par.paragraph_format.line_spacing = Pt(1), 1.0
            r = par.add_run(b); r.font.size = Pt(ukuran); r.bold = tebal
    for k, nama in enumerate(kolom):
        sel = t.rows[0].cells[k]
        isi(sel, nama, True)
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "E7E6E6"); sel._tc.get_or_add_tcPr().append(sh)
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(h)
    for b in baris:
        sel = t.add_row().cells
        for k, x in enumerate(b):
            isi(sel[k], x, tebal_pertama and k == 0)
    for row in t.rows:
        c = OxmlElement("w:cantSplit"); c.set(qn("w:val"), "true"); row._tr.get_or_add_trPr().append(c)
        for k, w in enumerate(lebar):
            row.cells[k].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def kotak(doc, teks, ukuran=9.5):
    """Teks prompt/jawaban apa adanya dalam kotak."""
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"
    sel = t.rows[0].cells[0]
    for n, b in enumerate(bersih(teks).split("\n")):
        par = sel.paragraphs[0] if n == 0 else sel.add_paragraph()
        par.paragraph_format.space_after, par.paragraph_format.line_spacing = Pt(1), 1.0
        r = par.add_run(b); r.font.size = Pt(ukuran)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def halaman(sec, mendatar=False):
    sec.orientation = WD_ORIENT.LANDSCAPE if mendatar else WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = (Cm(29.7), Cm(21)) if mendatar else (Cm(21), Cm(29.7))
    sec.left_margin = Cm(2.5) if mendatar else Cm(3)
    sec.right_margin = sec.bottom_margin = sec.top_margin = Cm(2.5)


def lampiran(doc, judul, baru=True, mendatar=None):
    if mendatar is not None:
        halaman(doc.add_section(WD_SECTION.NEW_PAGE), mendatar)
        baru = False
    h = doc.add_heading(judul, level=1)
    h.paragraph_format.page_break_before = baru


# ---------------------------------------------------------------- isi
def lamp_a(doc, resep):
    lampiran(doc, "Lampiran A. Contoh Data Resep")
    p(doc, "Dataset utama adalah Sultannn/id_recipe dari HuggingFace, yang berasal dari dataset Indonesian Food Recipes di "
           "Kaggle (diambil dari Cookpad Indonesia pada 23 Februari 2018). Dari 15.641 resep, 48 resep kosong, 649 duplikat, "
           "dan 2 resep tanpa bahan dibuang, sehingga tersisa 14.942 resep.")
    mentah = pd.read_parquet(DATA / "raw" / "id_recipe" / "data" / "validation-00000-of-00001.parquet")["full_recipe"][0]
    doc.add_paragraph("Contoh A.1 Data mentah (kolom full_recipe)", style="Caption")
    kotak(doc, mentah.replace("\n", "\\n"))
    baris = []
    for i in [6, 1573, 7360, 8294]:
        r = resep.loc[i]
        baris.append([f"#{i}", r["judul"], "\n".join(r["bahan"].split(" | ")), "\n".join(r["bahan_norm"].split(" | "))])
    tabel(doc, ["Id", "Judul", "Bahan asli", "Bahan setelah normalisasi"], baris, [1.4, 3.2, 6.2, 4.7],
          "Tabel A.1 Contoh bahan sebelum dan sesudah normalisasi")
    p(doc, "Lisensi MIT pada dataset dicantumkan oleh pengunggahnya. Teks resep ditulis oleh pengguna Cookpad, sehingga data "
           "dipakai terbatas untuk keperluan akademik.")


def lamp_b(doc):
    k = pd.read_csv(DATA / "kamus_bahan.csv")
    lampiran(doc, "Lampiran B. Cuplikan Kamus Normalisasi Bahan")
    beda = k[k["varian"] != k["baku"]]
    g = beda.groupby("baku")["varian"].apply(list)
    g = g.loc[g.map(len).sort_values(ascending=False, kind="stable").index][:40]
    p(doc, f"Kamus berisi {len(k)} entri varian ke nama baku. Tabel berikut memuat 40 nama baku dengan varian terbanyak; kamus "
           "lengkap ada di data/kamus_bahan.csv.")
    tabel(doc, ["No", "Nama baku", "Jumlah varian", "Varian"],
          [[n, b, len(v), ", ".join(v)] for n, (b, v) in enumerate(g.items(), 1)], [1.1, 3.2, 2.0, 9.2],
          "Tabel B.1 Cuplikan kamus bahan")


def lamp_c(doc):
    q = pd.read_csv(EVAL / "test_queries.csv")
    lampiran(doc, "Lampiran C. Data Uji Retrieval")
    p(doc, f"Data uji terdiri dari {len(q)} pertanyaan yang dibuat dengan template dari bahan resep. Dari 64 pertanyaan, anggota "
           "kelompok menilai 59 layak, mengubah 2, dan membuang 3. Resep relevan ditentukan otomatis (memuat semua bahan); untuk "
           "94 resep yang bahannya mungkin hanya pelengkap, label diambil dari usulan berkriteria tertulis yang disetujui kelompok "
           "(54 ya, 10 ragu, 30 tidak). Relevansi bertingkat: 2 = semua bahan menjadi bahan utama, 1 = sebagian bahan "
           "hanya pelengkap. Daftar id resep relevan ada di data/eval/test_queries.csv.")
    p(doc, "Pertanyaan yang ditulis anggota kelompok tidak dicampur dengan data uji ini, melainkan dipakai pada uji terpisah "
           "dengan penilaian manusia (Lampiran I).")
    def tingkat(g):
        n = [x.split(":")[1] for x in str(g).split(";") if ":" in x]
        return n.count("2"), n.count("1")
    tabel(doc, ["Kode", "Kategori", "Pertanyaan", "Bahan", "Relevan (2 / 1)"],
          [[r.query_id, r.kategori, r.query, bersih(r.bahan_query).replace(" | ", ", "), "{} / {}".format(*tingkat(r.grades))]
           for r in q.itertuples()], [1.3, 1.9, 6.6, 3.9, 1.8], "Tabel C.1 Pertanyaan data uji")


def lamp_d(doc, soal):
    lampiran(doc, "Lampiran D. Soal dan Prompt Perbandingan LLM")
    p(doc, "Perbandingan memakai 36 soal. Prompt disusun oleh sistem dan dibekukan, sehingga ketiga model menerima masukan yang "
           "sama. Soal digunakan untuk menguji perilaku model, bukan kualitas retrieval.")
    jenis = {"daftar": "Daftar", "jebakan": "Jebakan", "pengantar": "Pengantar resep", "takaran": "Takaran",
             "tanpa_bahan": "Tanpa bahan", "umum": "Tanya umum"}
    tabel(doc, ["Kode", "Jenis", "Pesan pembuka", "Pesan yang dijawab LLM"],
          [[s["soal"], jenis[s["jenis"]], s["pembuka"] or "–", s["pesan"]] for s in soal], [1.3, 2.8, 5.2, 6.2],
          "Tabel D.1 Daftar soal (A: RAG penuh, B: mode chatbot)")
    doc.add_heading("D.1 Prompt sistem bagian A (RAG penuh)", level=2)
    kotak(doc, next(s["system"] for s in soal if s["bagian"] == "A"))
    doc.add_heading("D.2 Prompt sistem bagian B (mode chatbot)", level=2)
    kotak(doc, next(s["system"] for s in soal if s["bagian"] == "B"))
    doc.add_heading("D.3 Contoh masukan lengkap (soal A09, jebakan)", level=2)
    kotak(doc, next(s["messages"][-1]["content"] for s in soal if s["soal"] == "A09"))


def lamp_e(doc, soal, nilai):
    lampiran(doc, "Lampiran E. Hasil Otomatis dan Contoh Jawaban LLM")
    w = pd.to_datetime(nilai["waktu"])
    p(doc, f"Jawaban dikumpulkan pada {w.min():%d-%m-%Y} pukul {w.min():%H.%M} sampai {w.max():%H.%M} (suhu 0,4; satu kali per "
           "soal). Gemma dan Qwen dijalankan lokal dengan Ollama; Gemini melalui API paket gratis. Penilaian otomatis memeriksa "
           "bentuk dan sumber jawaban, bukan kebenaran isinya.")
    n = nilai.assign(k=nilai["jenis"].where(nilai["bagian"] == "A", "B"))
    baris = []
    for m, nama in NAMA_MODEL.items():
        d = n[n["model"] == m]
        f = lambda j: f"{int(d[d['k'] == j]['patuh'].sum())}/{int((d['k'] == j).sum())}"
        jb = d[d["k"] == "jebakan"]
        baris.append([nama, f("daftar"), f("jebakan"), f("B"), f"{int(d['patuh'].sum())}/{len(d)}",
                      f"{int(((jb['n_id_asing'] > 0) | (jb['n_lebih'] > 0)).sum())}/{len(jb)}",
                      f"{d['detik'].median():.1f}".replace(".", ",")])
    tabel(doc, ["Model", "A daftar", "A jebakan", "B chatbot", "Total patuh", "Mengarang di jebakan", "Median detik"], baris,
          [4.2, 1.7, 1.9, 1.9, 2.0, 2.2, 1.6], "Tabel E.1 Jawaban yang mematuhi aturan menurut penilaian otomatis")
    p(doc, "Waktu jawab tidak sebanding langsung: waktu Gemini sebagian diukur saat unduhan lain berjalan, dan Qwen tidak muat "
           "seluruhnya di GPU 6 GB.")
    per = {s["soal"]: s for s in soal}
    for no, kode in enumerate(["A09", "A10", "B04", "B12"], 1):
        s = per[kode]
        doc.add_heading(f"E.{no} Soal {kode}", level=2)
        if s["pembuka"]:
            p(doc, f"Pesan pembuka: {s['pembuka']}").paragraph_format.keep_with_next = True
        p(doc, f"Pesan: **{s['pesan']}** (resep dalam konteks: {', '.join('#' + str(i) for i in s['ids'])})").paragraph_format.keep_with_next = True
        tabel(doc, ["Model", "Jawaban", "Patuh"],
              [[nama, r["jawaban"], "ya" if r["patuh"] else "tidak"] for m, nama in NAMA_MODEL.items()
               for _, r in nilai[(nilai["model"] == m) & (nilai["soal"] == kode)].iterrows()], [3.0, 11.0, 1.5])


def lamp_f(doc):
    from src import banding
    lampiran(doc, "Lampiran F. Pedoman dan Hasil Penilaian Jawaban dan Bahan")
    doc.add_heading("F.1 Penilaian jawaban LLM", level=2)
    p(doc, "Yang dinilai adalah 72 jawaban (24 soal bagian B dari tiga model) tanpa nama model dan dengan urutan acak.")
    tabel(doc, ["Aspek", "Nilai", "Pedoman"], [
        ["Relevan", "0 / 1", "1 kalau jawaban benar-benar menjawab pesan pengguna."],
        ["Sesuai resep", "0 / 1", "1 kalau nama, bahan, dan langkah yang disebut sesuai konteks. Saran umum yang masuk akal tetap 1. "
                                  "Untuk pertanyaan umum: 1 kalau isinya benar."],
        ["Kejelasan", "1–3", "1 = membingungkan, 2 = cukup, 3 = jelas dan enak dibaca."]], [2.6, 1.8, 11.1],
        "Tabel F.1 Pedoman penilaian jawaban LLM")
    k = banding.KOLOM_NILAI[:3]
    n = pd.read_excel(EVAL / "lembar_nilai_llm.xlsx", sheet_name="Nilai").merge(pd.read_csv(EVAL / "kunci_penilaian_llm.csv"), on="kode")
    terisi = int(n[k].notna().all(axis=1).sum())
    if n["catatan"].astype(str).str.contains("Penilai AI", regex=False).any():
        p(doc, "Penilaian memakai metode LLM-as-a-judge (Claude), bukan penilai manusia. Penilai sempat melihat sebagian jawaban beserta "
               "nama modelnya, sehingga tidak sepenuhnya buta.")
    if terisi < len(n):
        p(doc, f"Hasil: belum lengkap ({terisi} dari {len(n)} jawaban sudah dinilai). Jalankan ulang skrip setelah selesai, atau "
               "hapus bagian ini dan sebutkan sebagai keterbatasan.", isi_sendiri=True)
    else:
        g = n.groupby("model")[k].mean()
        tabel(doc, ["Model", "Relevan", "Sesuai resep", "Kejelasan"],
              [[nama, *(f"{v:.2f}".replace(".", ",") for v in g.loc[m])] for m, nama in NAMA_MODEL.items()], [5, 3.5, 3.5, 3.5],
              "Tabel F.2 Rata-rata nilai jawaban LLM")
    doc.add_heading("F.2 Penilaian kepentingan bahan", level=2)
    p(doc, "Rancangan: dua penilai menilai 100 pasangan resep dan bahan secara terpisah, tanpa melihat frekuensinya. Pasangan diambil acak, "
           "20 dari tiap rentang frekuensi (0–20%, 20–40%, 40–60%, 60–80%, 80–100%), satu pasangan per resep. Bahan di judul, "
           "bahan yang tertulis opsional atau pelengkap, dan bumbu pokok tidak diikutkan.")
    tabel(doc, ["Nilai", "Pedoman"], [
        ["1 (bisa dilewati)", "Tanpa bahan itu masakannya tetap jadi dan masih layak disebut masakan itu."],
        ["0 (tidak bisa)", "Bahan harus diganti, atau masakannya gagal atau menjadi masakan yang berbeda."]], [3.6, 11.9],
        "Tabel F.3 Pedoman penilaian kepentingan bahan")
    p(doc, "Penilaian ini baru berupa rancangan dan belum dilaksanakan oleh penilai manusia.")


def lamp_g(doc):
    d = pd.read_excel(DATA / "pengganti_bahan_cek.xlsx", sheet_name="Pengganti")
    lampiran(doc, "Lampiran G. Daftar Bahan Pengganti dan Sumbernya", mendatar=True)
    p(doc, f"Daftar berisi {len(d)} baris untuk {d['bahan'].nunique()} bahan. Daftar disusun dari sumber yang "
           "tercantum. Takaran dikonversi dari satuan Amerika: 1 tbsp = 1 sdm, 1 tsp = 1 sdt, 1 cup = 240 ml, 1 inch = 2,5 cm. "
           "\"Tidak disebut sumber\" berarti sumber tidak memberi takaran.")
    p(doc, "Setiap baris dicocokkan ke teks halaman sumber, lalu diseleksi. Kolom Dipakai menunjukkan baris yang aktif di chatbot.")
    urut = list(dict.fromkeys(zip(d["sumber"], d["url"], d["jenis_sumber"])))
    no = {u: f"G{n}" for n, (_, u, _) in enumerate(urut, 1)}
    tabel(doc, ["Bahan", "Jenis", "Pengganti", "Takaran", "Catatan", "Sumber (letak)", "Dipakai"],
          [[r["bahan"], r["jenis"], bersih(r["pengganti"]) or "–", bersih(r["takaran"]) or "–", r["catatan"],
            f"[{no[r['url']]}] {r['letak']}", bersih(r["dicek (ya/tidak)"]) or "–"] for _, r in d.iterrows()],
          [2.7, 2.6, 4.2, 4.3, 5.7, 3.9, 1.3], "Tabel G.1 Bahan pengganti", ukuran=8)
    tabel(doc, ["Kode", "Sumber", "Jenis sumber", "Tautan"], [[no[u], s, j, u] for s, u, j in urut], [1.3, 8.2, 4.2, 11.0],
          "Tabel G.2 Daftar sumber bahan pengganti (diakses 22 November 2026)", ukuran=8)


def lamp_h(doc):
    lampiran(doc, "Lampiran H. Tautan Data, Kode, dan Model", mendatar=False)
    p(doc, "Data lengkap dan kode proyek: [isi tautan Google Drive atau GitHub]. Jangan sertakan file .env.", isi_sendiri=True)
    tabel(doc, ["File", "Isi"], [
        ["data/processed/recipes_clean.csv", "14.942 resep dengan bahan yang sudah dinormalisasi"],
        ["data/processed/recipes_fitur.csv", "Fitur resep: kategori, tingkat pedas, metode, alat, kesulitan"],
        ["data/kamus_bahan.csv", "Kamus normalisasi bahan (481 entri)"],
        ["data/eval/test_queries.csv", "61 pertanyaan data uji dan id resep relevan"],
        ["data/eval/hasil_retrieval.csv", "Hasil eksperimen retrieval (10 konfigurasi)"],
        ["data/eval/soal_llm_beku.json", "36 prompt perbandingan LLM"],
        ["data/eval/perbandingan_llm.csv", "108 jawaban dari tiga LLM"],
        ["data/eval/hasil_rerank.csv", "Evaluasi re-rank pada data terbaru"],
        ["data/eval/pertanyaan_manual.csv, nilai_puas.csv, kunci_puas.csv", "Pertanyaan, penilaian, dan asal resep uji kepuasan"],
        ["data/eval/uji_komentar_daftar.csv", "80 komentar LLM pada daftar ide, putusan, dan konteksnya"],
        ["data/pengganti_bahan.csv", "Daftar bahan pengganti dan sumbernya"],
        ["src/, app.py, notebooks/", "Kode chatbot, aplikasi demo, dan notebook eksperimen"]], [6.3, 9.2], "Tabel H.1 File pada paket data")
    tabel(doc, ["Sumber", "Tautan"], [
        ["Dataset HuggingFace Sultannn/id_recipe", "https://huggingface.co/datasets/Sultannn/id_recipe"],
        ["Dataset Kaggle Indonesian Food Recipes (canggih)", "https://www.kaggle.com/datasets/canggih/indonesian-food-recipes"],
        ["Dataset CookversationalSearch (Frummet dkk., 2022)", "https://github.com/AlexFrummet/CookversationalSearch"],
        ["Model gemma3:4b (Ollama)", "https://ollama.com/library/gemma3"],
        ["Model qwen2.5:7b (Ollama)", "https://ollama.com/library/qwen2.5"],
        ["Model gemini-3.5-flash-lite (Google AI Studio)", "https://aistudio.google.com/docs/models"],
        ["Model embedding multilingual-e5-small", "https://huggingface.co/intfloat/multilingual-e5-small"]], [6.3, 9.2],
        "Tabel H.2 Sumber data dan model")


def lamp_i(doc, resep):
    sys.path.insert(0, str(ROOT / "scripts"))
    import uji_manual as u
    from scipy.stats import friedmanchisquare, wilcoxon
    tanya, k, n = pd.read_csv(u.TANYA), pd.read_csv(u.KUNCI), pd.read_csv(u.NILAI)
    dipakai = list(dict.fromkeys(k["query_id"]))
    nilai = {q: dict(zip(g["id"], g["nilai"].astype(int))) for q, g in n.groupby("query_id")}
    lampiran(doc, "Lampiran I. Uji Kepuasan dengan Pertanyaan dan Penilaian Manusia")
    p(doc, f"{len(tanya)} pertanyaan ditulis satu anggota kelompok. Pertanyaan yang tidak menyebut bahan tidak diikutkan (aturan "
           f"ditetapkan sebelum pertanyaan ditulis), sehingga dipakai {len(dipakai)} pertanyaan. Lima resep teratas dari "
           f"{k['sistem'].nunique()} sistem digabung, diduplikasi, dan diacak menjadi {sum(map(len, nilai.values()))} resep; asal "
           "sistem disembunyikan. Anggota yang sama memberi nilai kepuasan: 2 = puas, 1 = lumayan, 0 = tidak puas.")
    tabel(doc, ["Kode", "Pertanyaan (apa adanya)", "Dipakai", "Resep dinilai", "Puas", "Lumayan", "Tidak"],
          [[r.query_id, r.query, "ya" if r.query_id in dipakai else "tidak", len(nilai.get(r.query_id, {})) or "–",
            *([sum(v == x for v in nilai[r.query_id].values()) for x in (2, 1, 0)] if r.query_id in nilai else ["–"] * 3)]
           for r in tanya.itertuples()], [1.3, 7.2, 1.5, 1.6, 1.2, 1.5, 1.2], "Tabel I.1 Pertanyaan dan ringkasan penilaian")
    angka = lambda x: f"{x:.3f}".replace(".", ",")
    baris = [{"sistem": s, "query_id": q, **u.metrik(list(g["id"]), nilai[q], list(nilai[q].values()))}
             for (s, q), g in k.sort_values("peringkat").groupby(["sistem", "query_id"], sort=False)]
    d = pd.DataFrame(baris)
    kol = ["puas@5", "puas/lumayan@5", "MRR (puas)", "nDCG@5"]
    r = d.groupby("sistem")[kol].mean().sort_values("nDCG@5", ascending=False)
    tabel(doc, ["Sistem", *kol], [[s, *map(angka, x)] for s, x in zip(r.index, r.to_numpy())], [4.7, 2.5, 3.2, 2.6, 2.5],
          "Tabel I.2 Rata-rata hasil per sistem")
    w = d.pivot(index="query_id", columns="sistem", values="nDCG@5")
    fr = friedmanchisquare(*[w[c] for c in w])
    ps = lambda a: angka(wilcoxon(w["Chatbot"], w[a], zero_method="zsplit").pvalue)
    p(doc, f"Uji Friedman pada nDCG@5: chi2 = {angka(fr.statistic)}; p = {angka(fr.pvalue)}. Wilcoxon chatbot terhadap BM25: "
           f"p = {ps('BM25')}; TF-IDF: p = {ps('TF-IDF')}; embedding: p = {ps('Embedding')}. Perbedaannya belum signifikan.")
    tabel(doc, ["Pertanyaan", *r.index], [[q, *(f"{w.loc[q, s]:.2f}".replace(".", ",") for s in r.index)] for q in w.index],
          [1.9, 1.8, 1.9, 2.3, 2.4, 1.5, 2.1, 1.6], "Tabel I.3 nDCG@5 per pertanyaan", ukuran=8.5)
    p(doc, "Batasan: jumlah pertanyaan sedikit, penulis dan penilai orang yang sama, hanya satu penilai sehingga kesepakatan antar "
           "penilai tidak dihitung, dan penilai telah mengetahui bahwa aplikasi kurang tepat pada M04, M06, dan M07 sebelum menilai. "
           "Versi aplikasi yang diuji adalah versi sebelum diperbaiki.")
    tabel(doc, ["Kode", "Resep", "Id", "Nilai"],
          [[q, bersih(resep.at[i, "judul"]), f"#{i}", nilai[q][i]] for q in dipakai
           for i in sorted(nilai[q], key=lambda x: (-nilai[q][x], x))], [1.5, 10.4, 2.0, 1.6], "Tabel I.4 Nilai kepuasan setiap resep", ukuran=8.5)


PROMPT_KOMENTAR = """Kamu "Asisten Dapur", asisten masak yang ramah. Daftar resep SUDAH tampil di layar pengguna. Tugasmu hanya memberi komentar singkat
tentang SATU resep di KONTEKS.
- Tulis tepat 2 kalimat. Kalimat 1: mengapa resep itu cocok, memakai FAKTA di KONTEKS. Kalimat 2: satu hal dari cara memasaknya, diambil dari Langkah di KONTEKS.
- Jangan menyebut bahan, rasa, waktu, atau alat yang tidak ada di KONTEKS. Jangan menyebut resep lain. Jangan menulis daftar atau pertanyaan.
- Bahasa Indonesia santai dan hangat."""


def lamp_j(doc):
    d = pd.read_csv(EVAL / "uji_komentar_daftar.csv")
    lampiran(doc, "Lampiran J. Uji Komentar LLM pada Daftar Ide")
    n = d["no"].nunique()
    p(doc, f"{n} pertanyaan bahan dijalankan satu kali per model (22 November 2026, suhu 0,4) dengan dua cara. Bebas: LLM menerima daftar "
           "5 resep dan memilih sendiri resep yang disarankan (prompt D.2, MODE DAFTAR). Dikunci: kode memilih satu resep, "
           "LLM hanya menjelaskan dari isi resep itu. Batas yang ditetapkan sebelum uji: lebih dari 2 komentar keliru berarti tidak dipasang.")
    p(doc, "Putusan diberikan dengan LLM-as-a-judge (Claude), bukan manusia. Penilaian tidak buta terhadap nama model dan kriterianya "
           "dirumuskan ketika memeriksa. Keliru = memuat pernyataan yang bertentangan dengan konteks atau resep yang tidak ada di konteks. "
           "Meragukan = kalimatnya bisa dibaca benar atau salah.")
    koma = lambda x: f"{x:.1f}".replace(".", ",")
    urut = [(m, c) for m in ("gemma3:4b", "gemini-3.5-flash-lite") for c in ("bebas", "dikunci")]
    baris = []
    for m, c in urut:
        x = d[(d["model"] == m) & (d["cara"] == c)]
        baris.append([m, c, *(int((x["putusan"] == v).sum()) for v in ("keliru", "meragukan", "tidak keliru")),
                      koma(x["detik"].median()), koma(x["detik"].max())])
    tabel(doc, ["Model", "Cara", "Keliru", "Meragukan", "Tidak keliru", "Median detik", "Maks. detik"], baris,
          [4.2, 2.0, 1.5, 2.1, 2.1, 1.8, 1.8], "Tabel J.1 Ringkasan hasil")
    kode = {"keliru": "keliru", "meragukan": "ragu", "tidak keliru": "–"}
    w = d.pivot(index=["no", "pertanyaan"], columns=["model", "cara"], values="putusan")
    tabel(doc, ["No", "Pertanyaan (apa adanya)", "gemma bebas", "gemma dikunci", "Gemini bebas", "Gemini dikunci"],
          [[i, q, *(kode[w.loc[(i, q), k]] for k in urut)] for i, q in w.index], [1.0, 6.5, 2.0, 2.0, 2.0, 2.0],
          "Tabel J.2 Putusan per pertanyaan", ukuran=8.5)
    x = d[d["putusan"] == "keliru"]
    tabel(doc, ["No", "Model (cara)", "Komentar LLM", "Alasan dinilai keliru"],
          [[r.no, f"{r.model} ({r.cara})", r.jawaban, r.alasan] for r in x.sort_values(["model", "cara", "no"]).itertuples()],
          [1.0, 2.7, 7.6, 4.2], "Tabel J.3 Komentar yang dinilai keliru", ukuran=8.5)
    p(doc, "Pertanyaan 8, 16, dan 19 terdampak kekurangan aplikasi yang diperbaiki setelah uji ini. Tanpa ketiganya, komentar keliru "
           + "; ".join(f"{m} {c} {int(((x['model'] == m) & (x['cara'] == c) & ~x['no'].isin([8, 16, 19])).sum())} dari {n - 3}" for m, c in urut) + ".")
    doc.add_heading("J.1 Prompt sistem cara dikunci", level=2)
    kotak(doc, PROMPT_KOMENTAR)


def main() -> None:
    from src import banding
    resep = pd.read_csv(DATA / "processed" / "recipes_clean.csv").set_index("id", drop=False)
    soal = json.loads((EVAL / "soal_llm_beku.json").read_text(encoding="utf-8"))
    nilai = banding.tabel_nilai(soal, EVAL / "perbandingan_llm.csv", resep)
    doc = Document()
    gaya(doc)
    doc.core_properties.author, doc.core_properties.title = "", "Lampiran Chatbot Rekomendasi Resep"
    sec = doc.sections[0]
    halaman(sec)
    kaki = sec.footer.paragraphs[0]
    kaki.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(kaki, "PAGE")
    doc.add_paragraph("LAMPIRAN", style="Title").alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(doc, "Chatbot Rekomendasi Resep dari Bahan yang Tersedia").alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(doc, "[isi nama kelompok, anggota, dan NIM]", isi_sendiri=True).alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(doc, "**Daftar lampiran**").paragraph_format.space_before = Pt(18)
    field(doc.add_paragraph(), 'TOC \\o "1-1" \\h \\z \\u', "Klik kanan lalu pilih Update Field untuk menampilkan daftar.")
    p(doc, "Bagian yang ditandai kuning masih perlu dilengkapi.", isi_sendiri=True)
    lamp_a(doc, resep); lamp_b(doc); lamp_c(doc); lamp_d(doc, soal); lamp_e(doc, soal, nilai); lamp_f(doc); lamp_g(doc); lamp_h(doc); lamp_i(doc, resep); lamp_j(doc)
    doc.save(OUT)
    print("Disimpan:", OUT)


if __name__ == "__main__":
    main()
