"""Buat lembar pengecekan data uji (Excel) untuk dicek manusia.

Isi lembar:
  1. Petunjuk
  2. Template_Query   : 64 pertanyaan template + tanda kalau janggal
  3. Template_Relevan : setiap pasangan (pertanyaan, resep relevan), resep yang mencurigakan ditandai
  4. Manual_Query     : draf pertanyaan manual (silakan diedit/diganti tulisan kelompok)
  5. Manual_Kandidat  : kandidat resep untuk pertanyaan manual, diambil dari beberapa metode (pooling)

Jalankan dari folder proyek:
    python scripts/buat_lembar_cek.py            # tanpa embedding (cepat)
    python scripts/buat_lembar_cek.py --embedding  # ikutkan kandidat dari model embedding

Setelah lembar diisi, terapkan hasilnya dengan:
    python scripts/terapkan_lembar_cek.py
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.normalisasi import ekstrak_bahan, is_subjudul, normalisasi, pecah_baris  # noqa: E402
from src.retrieval import BM25Retriever, TfidfRetriever, token_mentah, token_norm  # noqa: E402

EVAL = ROOT / "data" / "eval"
OUT = EVAL / "lembar_cek_data_uji.xlsx"

# ------------------------------------------------------------------ draf pertanyaan manual
# Ditulis tanpa melihat dataset, meniru gaya orang mengetik di chat.
# Ini DRAF: kelompok sebaiknya mengganti sebagian dengan tulisan sendiri atau teman di luar kelompok.
DRAF_MANUAL = [
    "di kulkas tinggal telor 3 sama sawi, bikin apa ya",
    "punya tahu sama tauge, enaknya diapain",
    "ayam sisa setengah kilo + kentang, masak apa yg enak",
    "udang sama brokoli enaknya dimasak gimana",
    "tempe sama kacang panjang ada resep ga",
    "ikan tongkol bisa dimasak apa aja",
    "daging sapi sama paprika, pengen yg kaya di resto",
    "kangkung sama terasi buat tumisan",
    "cuma ada tahu sama telur, yang cepet aja",
    "punya kornet sama telor nih bisa bikin apa",
    "ada sosis sama jagung manis",
    "lele 1 kg mau diolah jadi apa ya",
    "cumi sama cabe ijo",
    "telor puyuh sama tahu",
    "kentang wortel buncis bisa dibikin apa",
    "ayam fillet sama jamur",
    "tempe tahu sama kol",
    "daging kambing pengen yang berkuah",
    "bandeng sama tomat",
    "terong sama tempe enaknya gimana",
    "udang, tahu, sama kol",
    "ati ampela ayam enaknya dimasak apa",
    "labu siam sama udang",
    "ikan nila sama kemangi",
    "ayam sama santan mau masak yg kuning2",
]

KATA_CURIGA_BARIS = ("hiasan", "taburan", "tabur", "pelengkap", "topping", "opsional", "optional",
                     "bila suka", "jika suka", "kalau suka", "secukupnya untuk", "utk taburan", "cocolan")
SUBJUDUL_CURIGA = ("pelengkap", "taburan", "tabur", "topping", "hiasan", "sambal", "cocolan", "olesan")
BAHAN_JARANG_DISEBUT = ("minyak", "air", "tepung", "gula", "saus", "kaldu", "penyedap", "susu", "margarin",
                        "mentega", "maizena", "kecap asin", "cuka", "baking")


def baris_bahan_dengan_bagian(bahan_list: list[str]):
    """Kembalikan [(baris, subjudul_terakhir, [nama_baku...])] untuk satu resep."""
    hasil, bagian = [], ""
    for baris in bahan_list:
        if is_subjudul(baris):
            bagian = baris.strip().lower()
            continue
        hasil.append((baris, bagian, [normalisasi(n) for n in pecah_baris(baris)]))
    return hasil


def cek_relevan(bahan_list: list[str], bahan_query: list[str]) -> tuple[str, str]:
    """Cari baris yang memuat bahan query, dan tandai kalau bahan itu hanya dipakai sebagai pelengkap."""
    baris = baris_bahan_dengan_bagian(bahan_list)
    bukti, curiga = [], []
    for b in bahan_query:
        cocok = [(t, s) for t, s, nama in baris if b in nama]
        if not cocok:
            curiga.append(f"'{b}' tidak ketemu di baris bahan")
            continue
        bukti.append(cocok[0][0].strip())
        semua_pelengkap = all(
            any(k in t.lower() for k in KATA_CURIGA_BARIS) or any(k in s for k in SUBJUDUL_CURIGA)
            for t, s in cocok
        )
        if semua_pelengkap:
            curiga.append(f"'{b}' hanya muncul sebagai pelengkap/taburan/sambal")
    return " | ".join(bukti), "; ".join(curiga)


def flag_query(query: str, bahan_query: list[str]) -> str:
    flags = []
    terdeteksi = set(ekstrak_bahan(query)[0])
    if terdeteksi != set(bahan_query):
        flags.append(f"ekstraksi bahan berbeda (terdeteksi: {', '.join(sorted(terdeteksi)) or '-'})")
    jarang = [b for b in bahan_query if any(b.startswith(k) for k in BAHAN_JARANG_DISEBUT)]
    if jarang:
        flags.append(f"menyebut bahan yang jarang disebut orang: {', '.join(jarang)}")
    return "; ".join(flags)


def main(pakai_embedding: bool) -> None:
    df = pd.read_csv(ROOT / "data" / "processed" / "recipes_clean.csv")
    df["bahan_list"] = df["bahan"].str.split(r" \| ")
    df["norm_list"] = df["bahan_norm"].fillna("").str.split(r" \| ")
    df = df.set_index("id", drop=False)

    indeks = defaultdict(set)
    for rid, bahan in zip(df["id"], df["norm_list"]):
        for b in bahan:
            indeks[b].add(rid)

    def resep_dengan(bahan: list[str]) -> set[int]:
        return set.intersection(*(indeks[b] for b in bahan)) if bahan else set()

    # ---------------- Template
    uji = pd.read_csv(EVAL / "test_queries.csv")
    q_rows, r_rows = [], []
    for _, r in uji.iterrows():
        bq = r["bahan_query"].split(" | ")
        ids = [int(x) for x in str(r["relevant_ids"]).split(";") if x and x != "nan"]
        n_curiga = 0
        for rid in ids:
            bukti, curiga = cek_relevan(df.at[rid, "bahan_list"], bq)
            n_curiga += bool(curiga)
            r_rows.append({
                "query_id": r["query_id"], "query": r["query"], "id_resep": rid,
                "judul": df.at[rid, "judul"], "baris_bahan_cocok": bukti,
                "tanda": curiga,
                # Yang tidak mencurigakan diisi 'ya' sebagai saran; yang mencurigakan WAJIB diputuskan
                "relevan (ya/tidak)": "" if curiga else "ya",
            })
        q_rows.append({
            "query_id": r["query_id"], "kategori": r["kategori"], "query": r["query"],
            "bahan_query": r["bahan_query"], "n_relevant": len(ids), "n_resep_curiga": n_curiga,
            "tanda": flag_query(r["query"], bq),
            "keputusan (ok/ubah/buang)": "", "query_baru (kalau diubah)": "", "catatan": "",
        })

    # ---------------- Manual: pooling kandidat dari beberapa metode
    dok_norm = (df["judul"] + " " + df["bahan_norm"].fillna("")).tolist()
    dok_mentah = (df["judul"] + " " + df["bahan"]).tolist()
    ids_urut = df["id"].tolist()
    metode = {
        "BM25-norm": BM25Retriever(token_norm).fit(dok_norm),
        "TFIDF-norm": TfidfRetriever(token_norm).fit(dok_norm),
        "BM25-mentah": BM25Retriever(token_mentah).fit(dok_mentah),
    }
    if pakai_embedding:
        from src.retrieval import DenseRetriever
        metode["Embedding"] = DenseRetriever(cache=ROOT / "data" / "index" / "e5_small.npy").fit(dok_mentah)

    mq_rows, mk_rows = [], []
    for i, q in enumerate(DRAF_MANUAL, start=1):
        qid = f"M{i:02d}"
        bahan = [normalisasi(b) for b in ekstrak_bahan(q)[0]]
        semua = resep_dengan(bahan)
        mq_rows.append({
            "query_id": qid, "query (boleh diedit)": q, "bahan_terdeteksi": " | ".join(bahan),
            "bahan_benar (isi kalau terdeteksi salah)": "", "n_memuat_semua_bahan": len(semua),
            "pakai? (ya/tidak)": "ya", "catatan": "",
        })
        pool: dict[int, list[str]] = defaultdict(list)
        for nama, ret in metode.items():
            for rank, (idx, _) in enumerate(ret.search(q, 10), start=1):
                pool[ids_urut[idx]].append(f"{nama}#{rank}")
        for rid in sorted(semua, key=lambda x: -len(pool.get(x, [])))[:15]:
            pool.setdefault(rid, [])
        for rid, sumber in pool.items():
            memuat = rid in semua
            mk_rows.append({
                "query_id": qid, "query": q, "id_resep": rid, "judul": df.at[rid, "judul"],
                "bahan_resep (baku)": df.at[rid, "bahan_norm"],
                "memuat_semua_bahan": "ya" if memuat else "tidak",
                "ditemukan_oleh": ", ".join(sumber) or "(daftar resep yang memuat semua bahan)",
                "relevan (ya/tidak)": "",
            })

    petunjuk = pd.DataFrame({"Petunjuk": [
        "Lembar ini untuk mengecek data uji retrieval secara manual. Isi kolom berwarna di setiap sheet.",
        "",
        "SHEET Template_Query (64 pertanyaan buatan otomatis):",
        "  - Baca kalimatnya. Wajar ditulis orang? Isi keputusan: ok / ubah / buang.",
        "  - Kolom 'tanda' berisi peringatan otomatis (ekstraksi bahan meleset, bahan yang jarang disebut orang).",
        "  - Kalau 'ubah', tulis kalimat baru di kolom query_baru (bahan yang disebut harus tetap sama).",
        "",
        "SHEET Template_Relevan (resep yang dianggap jawaban benar):",
        "  - Resep tanpa tanda sudah diisi 'ya' sebagai saran. Boleh diubah kalau menurutmu tidak cocok.",
        "  - Resep BERTANDA (kolom 'tanda' terisi) masih kosong dan WAJIB diputuskan: ya / tidak.",
        "    Contoh 'tidak': bahan hanya jadi taburan atau sambal pelengkap, bukan bagian utama masakan.",
        "",
        "SHEET Manual_Query (draf pertanyaan manual):",
        "  - Ini DRAF. Sebaiknya ganti sebagian dengan kalimat tulisan kalian sendiri atau teman di luar kelompok,",
        "    ditulis TANPA melihat dataset.",
        "  - Cek 'bahan_terdeteksi'. Kalau salah, tulis bahan yang benar (dipisah ' | ').",
        "  - Kalau kalimat diganti atau bahan diperbaiki, jalankan ulang skrip ini supaya kandidat resepnya diperbarui.",
        "",
        "SHEET Manual_Kandidat (kandidat resep untuk pertanyaan manual):",
        "  - Kandidat dikumpulkan dari beberapa metode sekaligus (pooling) supaya penilaian tidak memihak satu metode.",
        "  - Isi relevan: ya / tidak. 'memuat_semua_bahan' hanya bantuan, bukan keputusan.",
        "",
        "Setelah selesai: python scripts/terapkan_lembar_cek.py",
    ]})

    EVAL.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
        petunjuk.to_excel(xw, sheet_name="Petunjuk", index=False)
        pd.DataFrame(q_rows).to_excel(xw, sheet_name="Template_Query", index=False)
        pd.DataFrame(r_rows).to_excel(xw, sheet_name="Template_Relevan", index=False)
        pd.DataFrame(mq_rows).to_excel(xw, sheet_name="Manual_Query", index=False)
        pd.DataFrame(mk_rows).to_excel(xw, sheet_name="Manual_Kandidat", index=False)
    _rapikan(OUT)

    tq, tr = pd.DataFrame(q_rows), pd.DataFrame(r_rows)
    print(f"Lembar dibuat: {OUT}")
    print(f"  Template: {len(tq)} pertanyaan, {(tq['tanda'] != '').sum()} bertanda")
    print(f"  Resep relevan template: {len(tr)} pasangan, {(tr['tanda'] != '').sum()} perlu diputuskan")
    print(f"  Manual: {len(mq_rows)} draf pertanyaan, {len(mk_rows)} kandidat resep "
          f"(metode: {', '.join(metode)})")


def _rapikan(path: Path) -> None:
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = load_workbook(path)
    isi = PatternFill("solid", fgColor="FFF4CC")
    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for col in ws.columns:
            judul = str(col[0].value or "")
            lebar = min(max(len(str(c.value or "")) for c in col[:200]) + 2, 70)
            ws.column_dimensions[col[0].column_letter].width = max(lebar, 10)
            if any(k in judul for k in ("(ya/tidak)", "keputusan", "query_baru", "catatan", "bahan_benar",
                                        "boleh diedit", "pakai?")):
                for c in col[1:]:
                    c.fill = isi
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=ws.title == "Petunjuk")
    wb.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedding", action="store_true", help="ikutkan kandidat dari model embedding e5")
    main(ap.parse_args().embedding)
