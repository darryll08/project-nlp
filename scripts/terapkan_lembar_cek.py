"""Terapkan hasil pengecekan manual dari data/eval/lembar_cek_data_uji.xlsx ke file data uji.

- data/eval/test_queries.csv        : query diperbarui/dibuang, relevant_ids difilter, dicek='sudah'
                                      + kolom grades (relevansi bertingkat "id:tingkat;...")

Relevansi bertingkat (graded relevance):
  2 = semua bahan yang disebut dipakai sebagai bahan utama (resep relevan yang tidak bertanda)
  1 = semua bahan ada, tetapi sebagian hanya pelengkap (resep bertanda yang diputuskan ya/ragu)
  0 = tidak relevan (ada bahan opsional / hanya hiasan / salah normalisasi)
Urutan sumber keputusan untuk resep bertanda: hasil_cek_template_relevan.csv (halaman HTML) >
saran_relevan.csv (saran yang disetujui kelompok) > isian sheet Template_Relevan.
- data/eval/test_queries_manual.csv : diisi dari sheet Manual_Query + Manual_Kandidat

Baris yang belum lengkap diputuskan TIDAK ditandai 'sudah', dan jumlahnya dilaporkan.
Cadangan file lama disimpan dengan akhiran .bak.csv sebelum ditimpa.

    python scripts/terapkan_lembar_cek.py                  # template + manual
    python scripts/terapkan_lembar_cek.py --hanya-template # pertanyaan manual belum dinilai
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "data" / "eval"
LEMBAR = EVAL / "lembar_cek_data_uji.xlsx"
KOLOM = ["query_id", "sumber", "kategori", "query", "bahan_query", "resep_asal", "relevant_ids", "n_relevant",
         "dicek", "catatan", "grades"]


def _bersih(x) -> str:
    return "" if pd.isna(x) else str(x).strip().lower()


def _cadangkan(path: Path) -> None:
    if path.exists():
        shutil.copy(path, path.with_suffix(".bak.csv"))


def terapkan_template() -> list[str]:
    tq = pd.read_excel(LEMBAR, sheet_name="Template_Query").astype(object)
    tr = pd.read_excel(LEMBAR, sheet_name="Template_Relevan").astype(object)

    # Hasil dari halaman HTML cek_template_relevan.html menggantikan isian resep bertanda
    html_rel = EVAL / "hasil_cek_template_relevan.csv"
    if html_rel.exists():
        hr = pd.read_csv(html_rel, dtype=str, encoding="utf-8-sig").fillna("")
        keputusan = {(r.query_id, int(r.id_resep)): r.relevan for r in hr.itertuples() if r.relevan}
        for i, r in tr.iterrows():
            k = (r["query_id"], int(r["id_resep"]))
            if k in keputusan:
                tr.at[i, "relevan (ya/tidak)"] = keputusan[k]
        print(f"Memakai keputusan dari {html_rel.name} ({len(keputusan)} resep)")
    else:
        keputusan = {}

    saran = {}
    p_saran = EVAL / "saran_relevan.csv"
    if p_saran.exists():
        sr = pd.read_csv(p_saran, encoding="utf-8-sig")
        saran = {(r.query_id, int(r.id_resep)): r.saran for r in sr.itertuples()}
        print(f"Memakai saran_relevan.csv untuk resep bertanda yang belum diputuskan di halaman HTML")

    def tingkat(r) -> int | None:
        k = (r["query_id"], int(r["id_resep"]))
        bertanda = not pd.isna(r["tanda"]) and str(r["tanda"]).strip() != ""
        if bertanda:
            v = keputusan.get(k) or saran.get(k) or _bersih(r["relevan (ya/tidak)"])
            v = _bersih(v)
            return {"ya": 1, "ragu": 1, "tidak": 0}.get(v)
        v = _bersih(r["relevan (ya/tidak)"])
        return {"ya": 2, "tidak": 0}.get(v)

    tr["tingkat"] = tr.apply(tingkat, axis=1)

    # Hasil dari halaman HTML (cek_template_query.html) menggantikan isian sheet Template_Query
    html = EVAL / "hasil_cek_template_query.csv"
    if html.exists():
        h = pd.read_csv(html, dtype=str, encoding="utf-8-sig").fillna("").set_index("query_id")
        for i, r in tq.iterrows():
            if r["query_id"] in h.index and h.at[r["query_id"], "keputusan"]:
                tq.at[i, "keputusan (ok/ubah/buang)"] = h.at[r["query_id"], "keputusan"]
                tq.at[i, "query_baru (kalau diubah)"] = h.at[r["query_id"], "query_baru"]
                tq.at[i, "catatan"] = h.at[r["query_id"], "catatan"] or None
        print(f"Memakai keputusan dari {html.name} ({(h['keputusan'] != '').sum()} pertanyaan)")
    teks = {k: "object" for k in ("query", "relevant_ids", "dicek", "catatan", "grades")}
    uji = pd.read_csv(EVAL / "test_queries.csv", dtype=teks).set_index("query_id")
    if "grades" not in uji.columns:
        uji["grades"] = ""
    laporan, buang = [], []

    for _, r in tq.iterrows():
        qid, keputusan = r["query_id"], _bersih(r["keputusan (ok/ubah/buang)"])
        rel = tr[tr["query_id"] == qid]
        kosong = int(rel["tingkat"].isna().sum())
        rel_ok = rel[rel["tingkat"].fillna(0) >= 1]
        ids = rel_ok["id_resep"].astype(int).tolist()
        grades = ";".join(f"{int(i)}:{int(g)}" for i, g in sorted(zip(rel_ok["id_resep"], rel_ok["tingkat"])))

        if keputusan == "buang":
            buang.append(qid)
            continue
        if keputusan == "ubah" and _bersih(r["query_baru (kalau diubah)"]):
            uji.at[qid, "query"] = str(r["query_baru (kalau diubah)"]).strip()
        uji.at[qid, "relevant_ids"] = ";".join(map(str, sorted(ids)))
        uji.at[qid, "n_relevant"] = len(ids)
        uji.at[qid, "grades"] = grades
        catatan = [] if pd.isna(r["catatan"]) else [str(r["catatan"]).strip()]
        if len(ids) < len(rel) - kosong:
            catatan.append(f"{len(rel) - kosong - len(ids)} resep dihapus dari relevan")
        uji.at[qid, "catatan"] = "; ".join(catatan)

        lengkap = keputusan in ("ok", "ubah") and kosong == 0 and len(ids) > 0
        uji.at[qid, "dicek"] = "sudah" if lengkap else "belum"
        if not lengkap:
            alasan = []
            if keputusan not in ("ok", "ubah"):
                alasan.append("keputusan query kosong")
            if kosong:
                alasan.append(f"{kosong} resep belum diputuskan")
            if not ids and not kosong:
                alasan.append("tidak ada resep relevan tersisa")
            laporan.append(f"{qid}: {', '.join(alasan)}")

    uji = uji.drop(index=buang).reset_index()
    _cadangkan(EVAL / "test_queries.csv")
    uji[KOLOM].to_csv(EVAL / "test_queries.csv", index=False, encoding="utf-8")
    print(f"Template: {(uji['dicek'] == 'sudah').sum()} sudah dicek, {(uji['dicek'] != 'sudah').sum()} belum, "
          f"{len(buang)} dibuang")
    return laporan


def terapkan_manual() -> list[str]:
    mq = pd.read_excel(LEMBAR, sheet_name="Manual_Query")
    mk = pd.read_excel(LEMBAR, sheet_name="Manual_Kandidat")
    baris, laporan = [], []
    for _, r in mq.iterrows():
        if _bersih(r["pakai? (ya/tidak)"]) != "ya":
            continue
        qid = r["query_id"]
        kand = mk[mk["query_id"] == qid]
        if not kand.empty and kand["query"].iloc[0] != r["query (boleh diedit)"]:
            laporan.append(f"{qid}: kalimat diubah setelah kandidat dibuat. Jalankan ulang buat_lembar_cek.py")
            continue
        kosong = kand["relevan (ya/tidak)"].map(_bersih).eq("").sum()
        ids = kand.loc[kand["relevan (ya/tidak)"].map(_bersih) == "ya", "id_resep"].astype(int).tolist()
        bahan = r["bahan_benar (isi kalau terdeteksi salah)"]
        bahan = r["bahan_terdeteksi"] if pd.isna(bahan) or not str(bahan).strip() else bahan
        lengkap = kosong == 0 and len(ids) > 0
        if not lengkap:
            laporan.append(f"{qid}: {kosong} kandidat belum diputuskan" if kosong else f"{qid}: tidak ada resep relevan")
        baris.append({
            "query_id": qid, "sumber": "manual", "kategori": "", "query": r["query (boleh diedit)"],
            "bahan_query": bahan, "resep_asal": "", "relevant_ids": ";".join(map(str, sorted(ids))),
            "n_relevant": len(ids), "dicek": "sudah" if lengkap else "belum",
            "catatan": "" if pd.isna(r["catatan"]) else str(r["catatan"]),
            "grades": ";".join(f"{i}:1" for i in sorted(ids)),
        })
    out = pd.DataFrame(baris, columns=KOLOM)
    _cadangkan(EVAL / "test_queries_manual.csv")
    out.to_csv(EVAL / "test_queries_manual.csv", index=False, encoding="utf-8")
    print(f"Manual: {(out['dicek'] == 'sudah').sum()} sudah dicek, {(out['dicek'] != 'sudah').sum()} belum")
    return laporan


if __name__ == "__main__":
    import sys
    sisa = terapkan_template() + ([] if "--hanya-template" in sys.argv else terapkan_manual())
    if sisa:
        print("\nBelum lengkap:")
        print("\n".join(f"  - {s}" for s in sisa))
    else:
        print("\nSemua pertanyaan sudah dicek. Jalankan ulang notebooks/04_retrieval.ipynb untuk angka final.")
