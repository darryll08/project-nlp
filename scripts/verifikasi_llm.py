"""Verifikasi manusia atas nilai AI untuk 72 jawaban LLM.

    python scripts/verifikasi_llm.py           -> membuat data/eval/lembar_verifikasi_llm.xlsx (tidak menimpa)
    python scripts/verifikasi_llm.py --hitung  -> menghitung hasil verifikasi

Kolom keputusan sengaja dikosongkan. Baris tanpa keputusan TIDAK dihitung sebagai terverifikasi.
"""
import sys
from pathlib import Path

import pandas as pd

EVAL = Path(__file__).resolve().parents[1] / "data" / "eval"
LEMBAR = EVAL / "lembar_verifikasi_llm.xlsx"
NILAI = ["relevan (0/1)", "sesuai resep (0/1)", "kejelasan (1-3)"]
BARU = ["relevan baru", "sesuai baru", "kejelasan baru"]
PILIHAN = {"relevan baru": {0, 1}, "sesuai baru": {0, 1}, "kejelasan baru": {1, 2, 3}}
PANDUAN = [
    "Baca jawaban (kolom D), bandingkan dengan pesan dan konteks, lalu baca nilai dan alasan AI.",
    "keputusan = setuju : kamu sudah membaca jawabannya dan nilainya tepat.",
    "keputusan = ubah   : isi kolom 'baru' yang berbeda saja (yang lain boleh kosong).",
    "Baris yang tidak dibaca: kosongkan. Baris kosong tidak dihitung sebagai terverifikasi.",
    "Isi nama pemeriksa di sel B1 sheet ini.",
    "Baris kuning = isi jawabannya dinilai salah oleh AI. Dahulukan yang ini (18 baris).",
    "Kalau ragu soal masakan, tanya orang yang biasa masak, lalu tulis di catatan.",
    "Nama model disembunyikan. Jangan buka kunci_penilaian_llm.csv sebelum selesai.",
]


def buat() -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    if LEMBAR.exists():
        sys.exit(f"{LEMBAR.name} sudah ada, tidak ditimpa.")
    d = pd.read_excel(EVAL / "lembar_nilai_llm.xlsx", sheet_name="Nilai")
    d = d.sort_values(["sesuai resep (0/1)", "kode"], kind="stable")
    wb = Workbook()
    p = wb.active
    p.title = "Panduan"
    p["A1"], p["A2"] = "Nama pemeriksa:", "Tanggal:"
    for n, t in enumerate(PANDUAN, 4):
        p.cell(n, 1, t)
    p.column_dimensions["A"].width, p.column_dimensions["B"].width = 100, 30
    for s in ("A1", "A2"):
        p[s].font = Font(bold=True)
    ws = wb.create_sheet("Verifikasi")
    kolom = ["kode", "pesan", "konteks", "jawaban", *NILAI, "alasan AI", "keputusan (setuju/ubah)", *BARU, "catatan pemeriksa"]
    ws.append(kolom)
    for r in d.itertuples(index=False):
        alasan = "" if pd.isna(r[7]) else str(r[7]).replace("Penilai AI (Claude).", "").strip()
        ws.append([r[0], None, None, None, r[4], r[5], r[6], alasan, None, None, None, None, None])
        for k, isi in ((2, r[1]), (3, r[2]), (4, r[3])):
            sel = ws.cell(ws.max_row, k)
            sel.value, sel.data_type = str(isi), "s"
        if r[5] == 0:
            for k in range(1, 9):
                ws.cell(ws.max_row, k).fill = PatternFill("solid", fgColor="FFF2CC")
    for s in ws[1]:
        s.font, s.fill = Font(bold=True), PatternFill("solid", fgColor="DDE8DD")
    for k, w in zip("ABCDEFGHIJKLM", [8, 28, 48, 60, 9, 9, 10, 34, 14, 9, 9, 10, 28]):
        ws.column_dimensions[k].width = w
    for b in ws.iter_rows():
        for s in b:
            s.alignment = Alignment(wrap_text=True, vertical="top")
    for k, isi in (("I", "setuju,ubah"), ("J", "0,1"), ("K", "0,1"), ("L", "1,2,3")):
        dv = DataValidation(type="list", formula1=f'"{isi}"', allow_blank=True, showErrorMessage=True)
        ws.add_data_validation(dv)
        dv.add(f"{k}2:{k}{ws.max_row}")
    ws.freeze_panes = "B2"
    wb.active = 1
    wb.save(LEMBAR)
    print("Dibuat:", LEMBAR.name, f"({ws.max_row - 1} baris, {int((d['sesuai resep (0/1)'] == 0).sum())} kuning)")


def hitung() -> None:
    d = pd.read_excel(LEMBAR, sheet_name="Verifikasi")
    nama = pd.read_excel(LEMBAR, sheet_name="Panduan", header=None).iloc[0]
    nama = "" if len(nama) < 2 or pd.isna(nama[1]) else str(nama[1]).strip()
    kep = d["keputusan (setuju/ubah)"].fillna("").astype(str).str.strip().str.lower()
    salah = d.loc[~kep.isin(["setuju", "ubah", ""]), "kode"].tolist()
    if salah:
        sys.exit(f"Keputusan selain setuju/ubah: {', '.join(salah)}")
    for k, boleh in PILIHAN.items():
        s = d.loc[d[k].notna() & ~d[k].isin(boleh), "kode"].tolist()
        if s:
            sys.exit(f"Kolom '{k}' berisi nilai di luar {sorted(boleh)}: {', '.join(s)}")
    tanpa = d.loc[(kep == "ubah") & d[BARU].isna().all(axis=1), "kode"].tolist()
    if tanpa:
        sys.exit(f"Keputusan 'ubah' tetapi tidak ada nilai baru: {', '.join(tanpa)}")
    bertentangan = d.loc[(kep == "setuju") & d[BARU].notna().any(axis=1), "kode"].tolist()
    if bertentangan:
        sys.exit(f"Keputusan 'setuju' tetapi nilai baru terisi: {', '.join(bertentangan)}")
    cek = kep.isin(["setuju", "ubah"])
    print(f"Pemeriksa: {nama or '(belum diisi)'} | terverifikasi {int(cek.sum())} dari {len(d)} | diubah {int((kep == 'ubah').sum())}")
    if not cek.any():
        sys.exit("Belum ada baris yang diverifikasi.")
    for n, b in zip(NILAI, BARU):
        d[n + " akhir"] = d[b].where((kep == "ubah") & d[b].notna(), d[n])
        sama = (d.loc[cek, n + " akhir"] == d.loc[cek, n]).mean()
        print(f"  {n}: manusia dan AI sama {sama:.1%}")
    m = d[cek].merge(pd.read_csv(EVAL / "kunci_penilaian_llm.csv"), on="kode")
    print("\nNilai akhir per model (baris terverifikasi saja):")
    t = m.groupby("model")[[n + " akhir" for n in NILAI]].mean().round(3)
    t.insert(0, "baris", m.groupby("model").size())
    print(t.to_string())
    if cek.all() and nama:
        print("\nBoleh ditulis: 'dinilai AI, lalu diverifikasi per baris oleh anggota kelompok "
              f"({int((kep == 'ubah').sum())} dari {len(d)} baris diubah)'.")
    else:
        print("\nBelum semua baris diverifikasi atau nama pemeriksa kosong: tulis jumlah yang benar-benar diperiksa.")


if __name__ == "__main__":
    hitung() if "--hitung" in sys.argv else buat()
