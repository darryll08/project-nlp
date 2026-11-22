"""Buat lembar penilaian kepentingan bahan untuk dua penilai (dasar menentukan batas frekuensi).

    python scripts/buat_lembar_penting.py

Hasil (data/eval/):
    lembar_penting_penilai1.xlsx, lembar_penting_penilai2.xlsx  - pasangan sama, urutan berbeda, tanpa angka frekuensi
    kunci_penting.csv                                           - frekuensi tiap pasangan (jangan dibuka sebelum menilai)
Lembar yang sudah ada tidak ditimpa.

Cara memilih 100 pasangan: 20 pasangan acak dari tiap rentang frekuensi (0-20%, ..., 80-100%), satu pasangan per resep.
Tidak diikutkan karena aturannya sudah pasti: bahan di judul (inti), bahan yang tertulis opsional/pelengkap, bumbu pokok.
"""
import random
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.chatbot import Chatbot
from src.kepentingan import Kepentingan
from src.normalisasi import BAHAN_POKOK, ekstrak_bahan
from src.peran import UTAMA

EVAL = ROOT / "data" / "eval"
KUNCI = EVAL / "kunci_penting.csv"
SEED, PER_RENTANG, MAKS_BAHAN, MAKS_PEMBANDING = 22, 20, 4, 3
KOLOM = ["bisa dilewati? (1/0)", "pengganti (opsional)", "catatan"]


def pilih(bot, k) -> pd.DataFrame:
    rnd = random.Random(SEED)
    n_bahan = Counter(b for lst in bot.bahan_norm.values() for b in set(lst))
    resep = [i for i in bot.resep["id"] if 4 <= len(set(bot.bahan_norm[i])) <= 20]
    rnd.shuffle(resep)
    kandidat = {r: [] for r in range(5)}
    for rid in resep[:4000]:
        kata, ids = k.sejenis(rid)
        if not ids:
            continue
        peran = bot.peran(rid)
        for x in dict.fromkeys(bot.bahan_norm[rid]):
            # hanya nama bahan yang jelas dan dikenali chatbot
            if x in BAHAN_POKOK or x in {"bawang", "es batu", "daging", "sayur"} or n_bahan[x] < 50 or ekstrak_bahan(x)[0] != [x]:
                continue
            if k.di_judul(rid, x) or peran.get(x, UTAMA) != UTAMA:
                continue
            f = sum(x in bot.bahan_norm[i] for i in ids) / len(ids)
            kandidat[min(int(f * 5), 4)].append((rid, x, f, len(ids), " ".join(kata)))
    hasil, resep_dipakai, per_bahan, per_kata = [], set(), Counter(), Counter()
    for r in sorted(kandidat, key=lambda r: len(kandidat[r])):  # rentang paling langka dulu
        rnd.shuffle(kandidat[r])
        n = 0
        for rid, x, f, nid, kata in kandidat[r]:
            if n == PER_RENTANG:
                break
            if rid in resep_dipakai or per_bahan[x] >= MAKS_BAHAN or per_kata[kata] >= MAKS_PEMBANDING:
                continue
            resep_dipakai.add(rid); per_bahan[x] += 1; per_kata[kata] += 1; n += 1
            hasil.append({"id": rid, "judul": str(bot.resep.at[rid, "judul"]).strip(), "bahan": x, "frekuensi": round(f, 4),
                          "n_sejenis": nid, "pembanding": kata, "rentang": f"{r*20}-{r*20+20}%"})
    d = pd.DataFrame(hasil)
    d.insert(0, "kode", [f"P{n:03d}" for n in rnd.sample(range(1, len(d) + 1), len(d))])
    return d.sort_values("kode").reset_index(drop=True)


PANDUAN = [
    "Untuk setiap baris, bayangkan kamu sedang membuat resep itu, tetapi bahan di kolom D tidak ada.",
    "",
    "1 = BISA DILEWATI. Masakannya tetap jadi dan masih layak disebut masakan itu, walaupun rasanya sedikit berbeda.",
    "0 = TIDAK BISA DILEWATI begitu saja. Harus diganti bahan lain, atau masakannya gagal / jadi masakan yang berbeda.",
    "",
    "Contoh: daun bawang untuk sup ayam -> 1. Tepung terigu untuk bakwan -> 0.",
    "Nilai untuk RESEP ITU (baca bahan dan langkahnya), bukan untuk masakan secara umum.",
    "Kalau ragu, pilih yang paling mendekati dan tulis alasannya di catatan. Jangan dikosongkan.",
    "Kolom 'pengganti' boleh diisi kalau tahu (misalnya: 'mentega -> margarin, jumlah sama'). Dipakai untuk daftar pengganti.",
    "",
    "PENTING: kedua penilai mengisi sendiri-sendiri dan tidak berdiskusi sampai keduanya selesai.",
    "Jangan buka kunci_penting.csv sebelum selesai. Setelah selesai: python scripts/hitung_batas.py",
]


def tulis(d: pd.DataFrame, bot, path: Path, seed: int) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Nilai"
    ws.append(["kode", "nama masakan", "bahan resep", "BAHAN YANG TIDAK ADA", "langkah", *KOLOM])
    for r in d.sample(frac=1, random_state=seed).itertuples():
        bahan = "\n".join("- " + x.strip() for x in str(bot.resep.at[r.id, "bahan"]).split(" | "))
        langkah = "\n".join(f"{n}. {x.strip()}" for n, x in enumerate(str(bot.resep.at[r.id, "langkah"]).split(" | "), 1))
        ws.append([r.kode, None, None, r.bahan, None, None, None, None])
        for kol, isi in ((2, r.judul), (3, bahan), (5, langkah[:1500])):
            sel = ws.cell(ws.max_row, kol)
            sel.value, sel.data_type = isi, "s"  # teks apa adanya, bukan rumus
    for sel in ws[1]:
        sel.font, sel.fill = Font(bold=True), PatternFill("solid", fgColor="DDE8DD")
    for kol, lebar in zip("ABCDEFGH", [8, 26, 42, 22, 62, 13, 30, 30]):
        ws.column_dimensions[kol].width = lebar
    for baris in ws.iter_rows():
        for sel in baris:
            sel.alignment = Alignment(wrap_text=True, vertical="top")
    for baris in ws.iter_rows(min_row=2, min_col=4, max_col=4):
        baris[0].font = Font(bold=True, color="C00000", size=12)
    dv = DataValidation(type="list", formula1='"1,0"', allow_blank=True, showErrorMessage=True,
                        errorTitle="Isi 1 atau 0", error="1 = bisa dilewati, 0 = tidak bisa dilewati")
    ws.add_data_validation(dv)
    dv.add(f"F2:F{ws.max_row}")
    ws.conditional_formatting.add(f"F2:F{ws.max_row}", FormulaRule(formula=['F2=""'], fill=PatternFill("solid", bgColor="FFF2CC")))
    ws.freeze_panes = "E2"
    p = wb.create_sheet("Panduan", 0)
    for n, t in enumerate(["Penilaian kepentingan bahan", "", *PANDUAN, "", f"Sudah diisi:"], 1):
        p.cell(n, 1, t)
    p.cell(p.max_row, 2, f'=COUNT(Nilai!F2:F{ws.max_row})&" dari {ws.max_row - 1}"')
    p["A1"].font = Font(bold=True, size=14)
    p.column_dimensions["A"].width = 115
    p.column_dimensions["B"].width = 16
    for baris in p.iter_rows():
        baris[0].alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(path)


if __name__ == "__main__":
    lembar = [EVAL / f"lembar_penting_penilai{n}.xlsx" for n in (1, 2)]
    ada = [p.name for p in [*lembar, KUNCI] if p.exists()]
    if ada:
        sys.exit(f"Sudah ada, tidak ditimpa: {', '.join(ada)}")
    bot = Chatbot()
    d = pilih(bot, Kepentingan(bot))
    d.to_csv(KUNCI, index=False, encoding="utf-8")
    for n, p in enumerate(lembar, 1):
        tulis(d, bot, p, seed=100 + n)
    print(f"{len(d)} pasangan:", d["rentang"].value_counts().sort_index().to_dict())
