"""Gambar alur penelitian dan alur chatbot untuk paper (docs/figures/17_*, 18_*)."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parents[1] / "docs" / "figures"
MERAH, KREM, ABU = "#5a1a14", "#f6efe6", "#444444"


def kotak(ax, x, y, w, h, teks, isi=KREM, warna="black", ukuran=7.6, tebal=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=isi, ec=MERAH, lw=1.2))
    ax.text(x, y, teks, ha="center", va="center", fontsize=ukuran, color=warna,
            weight="bold" if tebal else "normal", linespacing=1.25)


def panah(ax, a, b):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=ABU, lw=1.1))


def alur_penelitian():
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.axis("off")
    atas = [("Pengumpulan data\n15.641 resep", 1.0), ("Pembersihan\n14.942 resep", 3.0), ("EDA", 5.0),
            ("Preprocessing dan\nkamus normalisasi", 7.0), ("Fitur resep dan\nperan bahan", 9.0)]
    bawah = [("Data uji\n61 pertanyaan", 9.0), ("Eksperimen retrieval\nTF-IDF, BM25,\nembedding", 7.0),
             ("Re-rank\nkelengkapan\nbahan", 5.0), ("Chatbot\nRAG hibrida", 3.0), ("Perbandingan\n3 LLM", 1.0)]
    for t, x in atas:
        kotak(ax, x, 5.1, 1.75, 0.9, t)
    for t, x in bawah:
        kotak(ax, x, 3.1, 1.75, 1.0, t)
    for (_, a), (_, b) in zip(atas, atas[1:]):
        panah(ax, (a + 0.88, 5.1), (b - 0.88, 5.1))
    panah(ax, (9.0, 4.65), (9.0, 3.6))
    for (_, a), (_, b) in zip(bawah, bawah[1:]):
        panah(ax, (a - 0.88, 3.1), (b + 0.88, 3.1))
    kotak(ax, 3.0, 1.0, 3.6, 0.9, "Uji kepuasan pengguna dan\nuji komentar LLM pada daftar", isi="white")
    kotak(ax, 7.0, 1.0, 3.6, 0.9, "Pengujian sistem dan\nrancangan antarmuka web", isi="white")
    panah(ax, (3.0, 2.6), (3.0, 1.45)); panah(ax, (1.0, 2.6), (2.2, 1.45)); panah(ax, (4.8, 1.0), (5.2, 1.0))
    fig.tight_layout(); fig.savefig(OUT / "17_alur_penelitian.png", bbox_inches="tight"); plt.close(fig)


def alur_chatbot():
    fig, ax = plt.subplots(figsize=(7.2, 5.6), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 8.2); ax.axis("off")
    kotak(ax, 5, 7.6, 3.4, 0.6, "Pesan pengguna", isi=MERAH, warna="white", tebal=True, ukuran=8.5)
    kotak(ax, 5, 6.6, 7.8, 0.7, "Perbaikan ejaan  →  pemahaman pesan (aturan)  →  ekstraksi dan normalisasi bahan")
    panah(ax, (5, 7.3), (5, 6.95))
    kotak(ax, 1.5, 5.2, 2.4, 0.8, "Di luar topik /\nkesehatan", isi="white")
    kotak(ax, 5, 5.2, 3.2, 0.9, "BM25 (60 kandidat)\n→ saring preferensi dan alergi\n→ re-rank")
    kotak(ax, 8.5, 5.2, 2.4, 0.8, "Pertanyaan tentang\nresep / tips umum", isi="white")
    panah(ax, (3.6, 6.25), (1.5, 5.62)); panah(ax, (5, 6.25), (5, 5.67)); panah(ax, (6.4, 6.25), (8.5, 5.62))
    kotak(ax, 1.5, 3.6, 2.2, 0.8, "Jawaban tetap\n(tanpa LLM)", isi="white")
    kotak(ax, 4.1, 3.6, 2.3, 0.9, "Daftar ide + bahan\nyang kurang\n(disusun kode)")
    kotak(ax, 6.6, 3.6, 2.2, 0.9, "Isi resep lengkap\n(dari data)")
    kotak(ax, 8.5, 2.2, 2.6, 0.9, "LLM menulis pembuka /\njawaban dengan resep\nsebagai konteks", isi="#fbe3df")
    panah(ax, (1.5, 4.8), (1.5, 4.0)); panah(ax, (4.6, 4.75), (4.1, 4.05)); panah(ax, (5.4, 4.75), (6.6, 4.05))
    panah(ax, (8.5, 4.8), (8.5, 2.65)); panah(ax, (7.3, 3.15), (7.7, 2.65))
    kotak(ax, 5, 0.8, 7.2, 0.7, "Validasi (id resep, resep lain, salinan resep)  →  riwayat  →  jawaban", isi="white")
    for a in ((4.1, 3.15), (6.6, 3.15), (8.5, 1.75)):
        panah(ax, a, (5 + (a[0] - 5) * 0.55, 1.15))
    fig.tight_layout(); fig.savefig(OUT / "18_alur_chatbot.png", bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    alur_penelitian(); alur_chatbot(); print("ok")
