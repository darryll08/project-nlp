"""Saran penilaian (dari Claude) untuk 94 resep bertanda di sheet Template_Relevan.

Ini SARAN, bukan keputusan akhir. Keputusan tetap diisi kelompok di cek_template_relevan.html.
Aturan yang dipakai:
  - bahan yang ditanyakan ditulis opsional / jika suka / bila suka / bisa skip / alternatif -> tidak
  - bahan hanya taburan / hiasan / topping saat penyajian -> tidak
  - pelengkap yang dimakan bersama (sambal, cocolan, lalapan, nasi, kecap di soto) -> ya
  - bahan ditulis di bagian "pelengkap" tetapi ikut dimasak -> ya
  - kasus yang bisa dinilai dua arah -> ragu

    python scripts/saran_relevan.py   -> data/eval/saran_relevan.csv
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

SARAN = [
    # (query_id, id_resep, saran, alasan)
    ("T03", 1670, "ya", "Kecap di bagian sambal, disajikan bersama soto. Tidak ditulis opsional."),
    ("T03", 1903, "tidak", "Langkah 7: 'Bisa ditambahkan kecap dan sambal bila suka', jadi kecap opsional."),
    ("T03", 5185, "ya", "Kecap manis pelengkap khas bubur ayam, tidak ditulis opsional."),
    ("T03", 8182, "ya", "Kecap dipakai memasak sate telur puyuh pelengkap (langkah 4)."),
    ("T03", 9578, "tidak", "Santan ditulis 'jika suka pakai santan', kecap hanya pelengkap 'sesuai selera'."),
    ("T04", 13703, "ragu", "Kol kukus pelengkap, tetapi langkah 4 menulis 'bisa menggunakan kentang, kol, pare, tahu...' (pilihan, bukan wajib)."),
    ("T05", 6315, "ya", "Daun pandan ikut ditumis bersama bumbu (langkah 2)."),
    ("T05", 6611, "tidak", "'Daun salam atau daun pandan (optional antara keduanya)', pandan bisa diganti salam."),
    ("T05", 8130, "ya", "Daun pandan termasuk 'pelengkap' yang dimasukkan dan dimasak (langkah 2)."),
    ("T05", 9179, "ya", "Daun pandan dimasukkan saat menumis bumbu (langkah 1)."),
    ("T05", 11845, "tidak", "'1 lembar daun pandan (bisa skip)'."),
    ("T07", 1535, "ragu", "Wortel kukus pelengkap yang dimakan, tetapi resepnya steak tempe dengan sedikit ayam cincang (ayam bukan bahan utama)."),
    ("T07", 3575, "ya", "Wortel direbus sebagai pelengkap yang disajikan bersama steak (langkah 6 dan 8)."),
    ("T07", 10000, "ya", "Wortel rebus disajikan bersama ayam dan saus (langkah 4)."),
    ("T07", 10052, "tidak", "'Wortel parut untuk hiasan', hanya ditaruh di atas siomay."),
    ("T07", 10398, "ya", "Wortel rebus pelengkap yang disiram bersama ayam."),
    ("T07", 10481, "ya", "Saus tomat ditulis di 'bumbu tabur' tetapi ikut dimasak (langkah 6)."),
    ("T07", 12231, "ya", "Wortel rebus 1/2 kg sebagai pelengkap steak yang dimakan."),
    ("T08", 2130, "tidak", "Wijen di bagian 'Topping', hanya ditabur saat disajikan."),
    ("T08", 7490, "tidak", "'Wijen sangrai untuk taburan', bahkan bisa diganti daun bawang (langkah 6)."),
    ("T08", 11000, "tidak", "'Wijen untuk taburan' saat penyajian."),
    ("T08", 11665, "tidak", "'Wijen untuk taburan'."),
    ("T08", 13366, "tidak", "'Wijen sangrai untuk taburan', ditabur setelah matang."),
    ("T09", 8046, "ya", "Cabe merah ikut ditumis (langkah 3)."),
    ("T09", 11407, "tidak", "Resep sop kambing ini tidak memakai daging sapi (salah normalisasi)."),
    ("T09", 12771, "tidak", "'2 cabe merah (optional)'."),
    ("T09", 14286, "ya", "Cabe merah keriting 5 buah termasuk bahan sayur lodeh."),
    ("T10", 292, "tidak", "'Saos cabe (jika suka pedas)'."),
    ("T10", 2568, "tidak", "Saus ada di bagian 'Pelengkap (opsional)'."),
    ("T10", 3568, "ya", "Daging dan saus adalah topping pizza yang ikut dimasak (langkah 6-7)."),
    ("T10", 3873, "tidak", "'Saus sambal botol (optional)'."),
    ("T10", 10552, "ya", "Saus tomat dan sambal sebagai cocolan kebab yang dimakan bersama."),
    ("T10", 12796, "ya", "Saus sambal dan tomat dibuat menjadi saus cocolan dimsum (langkah 5)."),
    ("T13", 1584, "ya", "Tauge dan kol direbus dan disajikan di soto (langkah 4 dan 6)."),
    ("T13", 1933, "ya", "Kol dan toge pelengkap yang ditata di mangkok soto (langkah 3)."),
    ("T14", 1625, "tidak", "'Daun kemangi (bila suka)'."),
    ("T14", 10076, "ragu", "Kemangi pelengkap rawon 'sesuai selera'. Dimakan bersama, tetapi kemangi tidak umum di rawon."),
    ("T15", 1519, "tidak", "'25 buah cabe rawit (jika suka pedas)'."),
    ("T16", 8046, "ya", "Minyak wijen dimasukkan saat memasak (langkah 5)."),
    ("T17", 5537, "tidak", "Penulis menulis cabe merah 'saya skip soalnya cuma buat hiasan, ga kemakan'."),
    ("T17", 12041, "tidak", "'1 buah cabe merah besar (opsional)'."),
    ("T17", 12116, "ya", "Saus tiram ikut dimasak bersama daging."),
    ("T18", 2995, "ya", "Kacang tanah dibuat bumbu yang dituang ke sate (langkah 5)."),
    ("T19", 2473, "ya", "Tomat disajikan bersama sate (langkah 4)."),
    ("T19", 2631, "ya", "2 cabe rawit tetap dipakai di bumbu halus. Hanya tambahannya yang 'kalau suka pedas'."),
    ("T19", 10679, "tidak", "'5 cabe rawit (optional)'."),
    ("T19", 11849, "ya", "Cabe rawit dan tomat dibuat sambal kecap untuk sate."),
    ("T19", 14616, "tidak", "'Nanas, jika suka'."),
    ("T21", 9506, "ya", "Nasi hangat disajikan bersama sate (langkah 6)."),
    ("T21", 12005, "ragu", "'Nasi hangat / Lontong': nasi bisa diganti lontong (alternatif)."),
    ("T23", 2459, "ya", "Acar nanas dan tomat pelengkap yang disajikan (langkah 5)."),
    ("T23", 2473, "ya", "Tomat disajikan bersama sate (langkah 4)."),
    ("T23", 7047, "ya", "Tomat dibuat sambal kecap untuk sate."),
    ("T23", 7736, "ya", "Kecap dipakai sebagai bumbu olesan saat membakar (langkah 4)."),
    ("T23", 10382, "ya", "Tomat dibuat sambal kecap, nanas juga dipakai di bumbu rendaman (langkah 1)."),
    ("T23", 10679, "ya", "Tomat dan kecap manis ikut dimasak di tongseng (langkah 2)."),
    ("T23", 11849, "ya", "Tomat dibuat sambal kecap untuk sate."),
    ("T24", 1548, "ya", "Bubuk kari 1 sdm termasuk bumbu tongseng."),
    ("T24", 5644, "tidak", "'Bubuk kari (optional jika mau lebih gurih)'."),
    ("T25", 7401, "tidak", "'Optional oregano'."),
    ("T25", 7659, "ragu", "Telur hanya 'telur rebus untuk pelengkap' di samping ayam bakar. Masakannya bukan masakan telur."),
    ("T25", 8861, "ragu", "Oregano ditulis 'topping', tetapi ditabur sebelum omelet dimasak tertutup (langkah 6), jadi ikut matang."),
    ("T25", 12208, "tidak", "'Oregano (untuk taburan)' saat penyajian (langkah 9)."),
    ("T26", 7069, "ya", "Telur ceplok pelengkap nasi goreng (langkah 4)."),
    ("T28", 10689, "tidak", "'Nanas parut (optional)' di marinasi."),
    ("T29", 1869, "ya", "Timun dan tomat jadi isi burger (langkah 6)."),
    ("T29", 7676, "ya", "Tomat dan ketimun disusun di dalam burger (langkah 4)."),
    ("T33", 12791, "ya", "Teri ditumis dan dimasak bersama tahu (langkah 2-3)."),
    ("T36", 5500, "ya", "Cabai hijau dan maizena ikut dimasak (langkah 5-6)."),
    ("T36", 5793, "ya", "Cabe hijau dan maizena ikut dimasak (langkah 2)."),
    ("T38", 11486, "tidak", "'Dada ayam suwir2 (optional)'."),
    ("T38", 12952, "ya", "Tahu putih dikukus bersama siomay dan disajikan (langkah 4 dan 9)."),
    ("T38", 13703, "ragu", "Tahu putih kukus pelengkap, tetapi langkah 4 menulis 'bisa menggunakan kentang, kol, pare, tahu...' (pilihan)."),
    ("T42", 342, "tidak", "'Sedikit gula merah (optional...)'."),
    ("T44", 5531, "ya", "Cabe rawit dan tomat dibuat sambal yang dicampur dengan tempe (langkah 2 dan 4)."),
    ("T44", 9881, "tidak", "'Cabe rawit (optional)'."),
    ("T45", 4285, "ya", "Tempe dikukus lalu dicampur bumbu urap (langkah 2-3)."),
    ("T46", 11189, "ya", "Cabe rawit dibuat sambal untuk mendoan (langkah 1)."),
    ("T47", 2246, "ya", "Bawang bombay ikut ditumis (langkah 4)."),
    ("T47", 7386, "ragu", "Tempe berupa 'tempe tahu mendoan' sebagai teman makan soto daging, bukan bagian masakan."),
    ("T49", 3200, "ya", "Jeruk nipis diperas ke sambal (langkah 4)."),
    ("T50", 7294, "ya", "Tomat dibuat sambal kecap untuk mujair bakar."),
    ("T50", 7297, "ya", "Tomat dibuat sambal dabu-dabu (langkah 5-6)."),
    ("T53", 14470, "ya", "Kecap manis dimasak bersama ikan (langkah 5)."),
    ("T55", 2875, "ya", "Gula jawa termasuk bumbu pelengkap yang dimasak (langkah 4 dan 6)."),
    ("T55", 5991, "ragu", "'Gula jawa / pasir': gula jawa bisa diganti gula pasir (alternatif)."),
    ("T55", 8055, "ya", "Gula jawa dimasukkan saat menumis (langkah 4)."),
    ("T55", 11011, "ya", "Gula merah dimasukkan saat menumis (langkah 2)."),
    ("T55", 14470, "ya", "Gula merah termasuk bumbu sambal kemangi yang dimasak bersama ikan."),
    ("T56", 6267, "ya", "Saos sambal dioles di sandwich."),
    ("T56", 13518, "ragu", "Saus sambal ditulis 'topping', tetapi ikut dipanggang di atas pastry (langkah 3)."),
    ("T59", 6330, "tidak", "'Tomat ukuran kecil (optional)'."),
    ("T59", 12859, "tidak", "'Daun bawang & tomat (optional)'."),
    ("T64", 11858, "ya", "Tomat dan gula jawa dibuat sambal jawa untuk udang krispi."),
]

if __name__ == "__main__":
    tr = pd.read_excel(ROOT / "data/eval/lembar_cek_data_uji.xlsx", sheet_name="Template_Relevan")
    judul = {(r.query_id, int(r.id_resep)): r.judul for r in tr.itertuples()}
    df = pd.DataFrame(SARAN, columns=["query_id", "id_resep", "saran", "alasan"])
    df.insert(2, "judul", [judul.get((q, i), "") for q, i in zip(df.query_id, df.id_resep)])
    df.to_csv(ROOT / "data/eval/saran_relevan.csv", index=False, encoding="utf-8-sig")
    print(df["saran"].value_counts().to_dict(), "| total", len(df))
