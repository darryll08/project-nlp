"""Membuat paper UAS (docs/paper_uas.docx) di atas template "Format UAS FP Paper.docx".

    python scripts/buat_paper.py [path_template]

Isi diambil dari docs/laporan_bersih.md. Bagian yang belum selesai ditandai kuning.
Referensi berbahasa Inggris diverifikasi lewat Crossref/OpenAlex/arXiv (metadata di data/referensi/crossref_meta.json).
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
TEMPLATE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads" / "Format UAS FP Paper.docx"
OUT = ROOT / "docs" / "paper_uas.docx"

# ---------------------------------------------------------------- referensi
META = json.loads((ROOT / "data" / "referensi" / "crossref_meta.json").read_text(encoding="utf-8"))


def _inisial(given: str) -> str:
    bagian = re.split(r"(\s+|-)", given.strip())
    keluar = ""
    for b in bagian:
        if b == "-":
            keluar = keluar.rstrip() + "-"
        elif b.strip():
            keluar += b[0] + ". "
    return keluar.strip()


def _penulis_apa(daftar: list[str]) -> str:
    if len(daftar) == 1:
        return daftar[0]
    if len(daftar) <= 20:
        return ", ".join(daftar[:-1]) + ", & " + daftar[-1]
    return ", ".join(daftar[:19]) + ", . . . " + daftar[-1]


def apa_crossref(doi: str) -> str:
    m = META[doi]
    au = [f"{a['family']}, {_inisial(a.get('given', ''))}" if a.get("given") else a.get("family", a.get("name", ""))
          for a in m.get("author", [])]
    tahun = m["issued"]["date-parts"][0][0]
    judul = m["title"][0].replace("\n", " ").replace("  ", " ")
    wadah = (m.get("container-title") or [""])[0]
    vol, iss, hlm, no = m.get("volume"), m.get("issue"), m.get("page"), m.get("article-number")
    hlm = hlm.replace("-", "–") if hlm else hlm
    if m["type"] == "journal-article":
        sumber = f"*{wadah}*" + (f", *{vol}*" if vol else "") + (f"({iss})" if iss else "") + \
                 (f", {hlm}" if hlm else f", {no}" if no else "")
    else:
        sumber = f"Dalam *{wadah}*" + (f" (hlm. {hlm})" if hlm else "")
    return f"{_penulis_apa(au)} ({tahun}). {judul}. {sumber}. https://doi.org/{doi}"


REF_MANUAL = {
    "lewis2020": "Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W.-t., "
                 "Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. "
                 "*Advances in Neural Information Processing Systems*, *33*, 9459–9474.",
    "gao2023": "Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., Dai, Y., Sun, J., Wang, M., & Wang, H. (2023). "
               "Retrieval-augmented generation for large language models: A survey. *arXiv*. https://doi.org/10.48550/arXiv.2312.10997",
    "wang2022": "Wang, L., Yang, N., Huang, X., Jiao, B., Yang, L., Jiang, D., Majumder, R., & Wei, F. (2022). Text embeddings by "
                "weakly-supervised contrastive pre-training. *arXiv*. https://doi.org/10.48550/arXiv.2212.03533",
    "wang2024e5": "Wang, L., Yang, N., Huang, X., Yang, L., Majumder, R., & Wei, F. (2024). Multilingual E5 text embeddings: A "
                  "technical report. *arXiv*. https://doi.org/10.48550/arXiv.2402.05672",
    "zheng2023": "Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E. P., Zhang, H., "
                 "Gonzalez, J. E., & Stoica, I. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. *Advances in Neural "
                 "Information Processing Systems*, *36*.",
    "thakur2021": "Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., & Gurevych, I. (2021). BEIR: A heterogeneous benchmark for "
                  "zero-shot evaluation of information retrieval models. Dalam *Proceedings of the Neural Information Processing "
                  "Systems Track on Datasets and Benchmarks*. https://doi.org/10.48550/arXiv.2104.08663",
    "shi2023": "Shi, F., Chen, X., Misra, K., Scales, N., Dohan, D., Chi, E. H., Schärli, N., & Zhou, D. (2023). Large language models "
               "can be easily distracted by irrelevant context. Dalam *Proceedings of the 40th International Conference on Machine "
               "Learning* (hlm. 31210–31227). PMLR.",
    "asai2024": "Asai, A., Wu, Z., Wang, Y., Sil, A., & Hajishirzi, H. (2024). Self-RAG: Learning to retrieve, generate, and critique "
                "through self-reflection. Dalam *The Twelfth International Conference on Learning Representations*. "
                "https://doi.org/10.48550/arXiv.2310.11511",
    "fatemi2023": "Fatemi, B., Duval, Q., Girdhar, R., Drozdzal, M., & Romero-Soriano, A. (2023). Learning to substitute ingredients "
                  "in recipes. *arXiv*. https://doi.org/10.48550/arXiv.2302.07960",
    "kim2025": "Kim, H., Venkataramanan, R., & Sheth, A. (2025). A survey on food ingredient substitutions. *arXiv*. "
               "https://doi.org/10.48550/arXiv.2501.01958",
    "gemma2025": "Gemma Team. (2025). Gemma 3 technical report. *arXiv*. https://doi.org/10.48550/arXiv.2503.19786",
    "qwen2024": "Qwen Team. (2024). Qwen2.5 technical report. *arXiv*. https://doi.org/10.48550/arXiv.2412.15115",
    "bappenas2021": "Bappenas. (2021). *Ringkasan eksekutif: Kajian food loss and waste di Indonesia dalam rangka mendukung "
                    "penerapan ekonomi sirkular dan pembangunan rendah karbon*. Kementerian PPN/Bappenas. "
                    "https://lcdi-indonesia.id/wp-content/uploads/2021/06/Executive-Summary-FLW-VER1-FINAL-REV2.pdf",
    "kompas2024": "Kompas. (2024, 28 Juli). *11,3 juta ton sampah Indonesia tidak terkelola dengan baik*. "
                  "https://lestari.kompas.com/read/2024/07/28/130000286/11-3-juta-ton-sampah-indonesia-tidak-terkelola-dengan-baik",
    "kaggle2018": "canggih. (2018). *Indonesian food recipes* [Data set]. Kaggle. "
                  "https://www.kaggle.com/datasets/canggih/indonesian-food-recipes",
    "hf_idrecipe": "Sultannn. (t.t.). *id_recipe* [Data set]. Hugging Face. https://huggingface.co/datasets/Sultannn/id_recipe",
}
DOI_KUNCI = {
    "robertson2009": "10.1561/1500000019", "karpukhin2020": "10.18653/v1/2020.emnlp-main.550",
    "marin2021": "10.1109/tpami.2019.2927476", "teng2012": "10.1145/2380718.2380757", "ji2023": "10.1145/3571730",
    "huang2025": "10.1145/3703155", "es2024": "10.18653/v1/2024.eacl-demo.16", "chen2024": "10.1609/aaai.v38i16.29728",
    "liu2024": "10.1162/tacl_a_00638", "jannach2021": "10.1145/3453154", "wu2024": "10.1007/s11280-024-01291-2",
    "mallen2023": "10.18653/v1/2023.acl-long.546", "sun2023": "10.18653/v1/2023.emnlp-main.923",
    "xiong2024": "10.18653/v1/2024.findings-acl.372", "cahyawijaya2023": "10.18653/v1/2023.findings-acl.868",
    "pellegrini2021": "10.5220/0010202000670077", "rodrigues2023": "10.3390/app13137880", "shirai2021": "10.3389/frai.2020.621766",
    "frummet2022": "10.1145/3498330", "alj2025": "10.1109/cist65886.2025.11224296", "wangp2024": "10.18653/v1/2024.acl-long.511",
    "barnett2024": "10.1145/3644815.3644945", "yu2025": "10.1007/978-981-96-1024-2_8", "kusumawardani2023": "10.15244/pjoes/163157",
    "cahyawijaya2021": "10.18653/v1/2021.emnlp-main.699", "tsampos2025": "10.3390/computers14100412",
    "ataguba2025": "10.1145/3712709", "zhang2021": "10.18653/v1/2021.mrl-1.12",
}
REF = REF_MANUAL | {k: apa_crossref(v) for k, v in DOI_KUNCI.items()}
# Teks sitasi di badan tulisan
CITE = {
    "lewis2020": "Lewis dkk., 2020", "gao2023": "Gao dkk., 2023", "wang2022": "L. Wang dkk., 2022",
    "wang2024e5": "L. Wang dkk., 2024", "zheng2023": "Zheng dkk., 2023", "thakur2021": "Thakur dkk., 2021",
    "shi2023": "Shi dkk., 2023", "asai2024": "Asai dkk., 2024", "fatemi2023": "Fatemi dkk., 2023", "kim2025": "Kim dkk., 2025",
    "gemma2025": "Gemma Team, 2025", "qwen2024": "Qwen Team, 2024", "bappenas2021": "Bappenas, 2021", "kompas2024": "Kompas, 2024",
    "kaggle2018": "canggih, 2018", "hf_idrecipe": "Sultannn, t.t.", "robertson2009": "Robertson & Zaragoza, 2009",
    "karpukhin2020": "Karpukhin dkk., 2020", "marin2021": "Marín dkk., 2021", "teng2012": "Teng dkk., 2012",
    "ji2023": "Ji dkk., 2023", "huang2025": "Huang dkk., 2025", "es2024": "Es dkk., 2024", "chen2024": "Chen dkk., 2024",
    "liu2024": "Liu dkk., 2024", "jannach2021": "Jannach dkk., 2021", "wu2024": "Wu dkk., 2024", "mallen2023": "Mallen dkk., 2023",
    "sun2023": "Sun dkk., 2023", "xiong2024": "Xiong dkk., 2024", "cahyawijaya2023": "Cahyawijaya dkk., 2023",
    "pellegrini2021": "Pellegrini dkk., 2021", "rodrigues2023": "Rodrigues dkk., 2023", "shirai2021": "Shirai dkk., 2021",
    "frummet2022": "Frummet dkk., 2022", "alj2025": "Alj dkk., 2025", "wangp2024": "P. Wang dkk., 2024",
    "barnett2024": "Barnett dkk., 2024", "yu2025": "Yu dkk., 2025", "kusumawardani2023": "Kusumawardani dkk., 2023",
    "cahyawijaya2021": "Cahyawijaya dkk., 2021", "tsampos2025": "Tsampos & Marakakis, 2025", "ataguba2025": "Ataguba & Orji, 2025",
    "zhang2021": "Zhang dkk., 2021",
}
DIPAKAI: set[str] = set()


# Nomor tabel dan gambar diambil dari urutan panggilan tabel("label", ...) / gambar("label", ...) di skrip ini,
# supaya rujukan {T:label}, {G:label}, dan {N:label} di teks selalu sesuai walaupun urutannya berubah.
_SUMBER = Path(__file__).read_text(encoding="utf-8")
LABEL = {}
for _jenis in ("tabel", "gambar"):
    for _n, _lab in enumerate(re.findall(rf'^{_jenis}\("(\w+)"', _SUMBER, flags=re.M), 1):
        LABEL[_lab] = (_jenis, _n)


def sitasi(teks: str) -> str:
    """{lewis2020; gao2023} -> (Lewis dkk., 2020; Gao dkk., 2023); {@teng2012} -> Teng dkk. (2012).
    {T:label} -> Tabel n, {G:label} -> Gambar n, {N:label} -> n."""
    def nomor(m):
        jenis, n = LABEL[m.group(2)]
        return str(n) if m.group(1) == "N" else ("Tabel " if jenis == "tabel" else "Gambar ") + str(n)
    teks = re.sub(r"\{([TGN]):(\w+)\}", nomor, teks)

    def naratif(m):
        DIPAKAI.add(m.group(1))
        nama, tahun = CITE[m.group(1)].rsplit(", ", 1)
        return f"{nama} ({tahun})"
    teks = re.sub(r"\{@([a-z0-9_]+)\}", naratif, teks)

    def ganti(m):
        kunci = [k.strip() for k in m.group(1).split(";")]
        DIPAKAI.update(kunci)
        return "(" + "; ".join(CITE[k] for k in kunci) + ")"
    return re.sub(r"\{([a-z0-9_; ]+)\}", ganti, teks)


# ---------------------------------------------------------------- dokumen
doc = Document(str(TEMPLATE))
par = doc.paragraphs
PROTO = {"judul": par[0], "penulis": par[3], "garis": par[4], "abstrak_judul": par[5], "abstrak": par[7],
         "kosong_abstrak": par[8], "kunci": par[17], "garis_kunci": par[18], "bab": par[20], "teks": par[21],
         "subbab": par[28], "keterangan": par[35]}
PROTO = {k: copy.deepcopy(v._p) for k, v in PROTO.items()}
TABEL_PROTO = copy.deepcopy(doc.tables[0]._tbl)
body = doc.element.body
for el in list(body):
    if el.tag != qn("w:sectPr"):
        body.remove(el)
SECT = body.find(qn("w:sectPr"))


def _tambah(el):
    SECT.addprevious(el)
    return el


def _rpr_dasar(p):
    r = p.find(qn("w:r"))
    return copy.deepcopy(r.find(qn("w:rPr"))) if r is not None and r.find(qn("w:rPr")) is not None else None


def _isi_run(p, teks: str, rpr=None, ukuran=None, font=None):
    """Tambahkan teks bermarkah: **tebal**, *miring*, [[kuning: belum selesai]]."""
    for bag in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\]|\*[^*]+?\*)", teks):
        if not bag:
            continue
        r = OxmlElement("w:r")
        rp = copy.deepcopy(rpr) if rpr is not None else OxmlElement("w:rPr")
        for tag in ("w:b", "w:bCs", "w:i", "w:highlight"):
            for x in rp.findall(qn(tag)):
                rp.remove(x)
        isi = bag
        if bag.startswith("**"):
            isi = bag[2:-2]; rp.append(OxmlElement("w:b"))
        elif bag.startswith("[["):
            isi = bag[2:-2]; h = OxmlElement("w:highlight"); h.set(qn("w:val"), "yellow"); rp.append(h)
        elif bag.startswith("*"):
            isi = bag[1:-1]; rp.append(OxmlElement("w:i"))
        if font:
            f = OxmlElement("w:rFonts")
            for a in ("w:ascii", "w:hAnsi", "w:cs"):
                f.set(qn(a), font)
            rp.insert(0, f)
        if ukuran:
            for x in rp.findall(qn("w:sz")) + rp.findall(qn("w:szCs")):
                rp.remove(x)
            for tag in ("w:sz", "w:szCs"):
                s = OxmlElement(tag); s.set(qn("w:val"), str(int(ukuran * 2))); rp.append(s)
        r.append(rp)
        t = OxmlElement("w:t"); t.text = isi; t.set(qn("xml:space"), "preserve"); r.append(t)
        p.append(r)


def dari_proto(nama: str, teks: str = "", sit=True):
    p = copy.deepcopy(PROTO[nama])
    rpr = _rpr_dasar(p)
    for r in p.findall(qn("w:r")):
        p.remove(r)
    if teks:
        _isi_run(p, sitasi(teks) if sit else teks, rpr)
    return _tambah(p)


def _atur(p, rata=None, inden=None, sebelum=None, sesudah=None, gantung=None, simpan_bersama=False):
    from docx.text.paragraph import Paragraph
    pp = p if isinstance(p, Paragraph) else Paragraph(p, doc._body)
    f = pp.paragraph_format
    if rata is not None:
        pp.alignment = rata
    if inden is not None:
        f.first_line_indent = inden
    if gantung is not None:
        f.left_indent, f.first_line_indent = gantung, -gantung
    if sebelum is not None:
        f.space_before = sebelum
    if sesudah is not None:
        f.space_after = sesudah
    if simpan_bersama:
        f.keep_with_next = True
    return pp


def teks(isi: str):
    """Paragraf isi: rata kiri-kanan."""
    return _atur(dari_proto("teks", isi), rata=WD_ALIGN_PARAGRAPH.JUSTIFY, inden=Cm(1.0), sesudah=Pt(6))


def bab(judul: str):
    dari_proto("teks")  # baris kosong seperti template
    return _atur(dari_proto("bab", judul, sit=False), simpan_bersama=True, sesudah=Pt(4))


def subbab(judul: str):
    return _atur(dari_proto("subbab", judul, sit=False), simpan_bersama=True, sebelum=Pt(6), sesudah=Pt(4))


def subsub(judul: str):
    p = dari_proto("teks", f"**{judul}**", sit=False)
    return _atur(p, simpan_bersama=True, sebelum=Pt(6), sesudah=Pt(3))


def butir(isi: str, nomor: str = "•"):
    lebar = Cm(1.3) if len(nomor) > 2 else Cm(0.75)
    p = dari_proto("teks", f"{nomor}\t{isi}")
    pp = _atur(p, rata=WD_ALIGN_PARAGRAPH.JUSTIFY, gantung=lebar, sesudah=Pt(3))
    pp.paragraph_format.tab_stops.add_tab_stop(lebar)
    return pp


def rumus(isi: str):
    return _atur(dari_proto("teks", isi, sit=False), rata=WD_ALIGN_PARAGRAPH.CENTER, sebelum=Pt(3), sesudah=Pt(6))


def kode(baris: list[str]):
    for i, b in enumerate(baris):
        p = copy.deepcopy(PROTO["teks"])
        for r in p.findall(qn("w:r")):
            p.remove(r)
        _isi_run(p, b, None, ukuran=9, font="Consolas")
        _tambah(p)
        pp = _atur(p, sesudah=Pt(0), sebelum=Pt(4) if i == 0 else Pt(0))
        pp.paragraph_format.left_indent = Cm(0.5)
        pp.paragraph_format.line_spacing = 1.0
    dari_proto("teks")


NO_TABEL, NO_GAMBAR = [1], [1]


def keterangan(isi: str):
    return _atur(dari_proto("keterangan", isi), rata=WD_ALIGN_PARAGRAPH.CENTER, sesudah=Pt(4))


def tabel(label: str, judul: str, kolom: list[str], baris: list[list], lebar: list[float], ukuran=9):
    assert LABEL[label] == ("tabel", NO_TABEL[0]), (label, LABEL[label], NO_TABEL[0])
    _atur(keterangan(f"Tabel {NO_TABEL[0]}. {judul}"), simpan_bersama=True, sebelum=Pt(6))
    NO_TABEL[0] += 1
    t = copy.deepcopy(TABEL_PROTO)
    for tr in t.findall(qn("w:tr"))[1:]:
        t.remove(tr)
    contoh = t.findall(qn("w:tr"))[0]
    grid = t.find(qn("w:tblGrid"))
    for gc in grid.findall(qn("w:gridCol")):
        grid.remove(gc)
    for w in lebar:
        gc = OxmlElement("w:gridCol"); gc.set(qn("w:w"), str(int(Cm(w).twips))); grid.append(gc)
    t.remove(contoh)

    def baris_xml(sel, tebal):
        tr = OxmlElement("w:tr")
        trpr = OxmlElement("w:trPr"); cs = OxmlElement("w:cantSplit"); trpr.append(cs)
        if tebal:
            hd = OxmlElement("w:tblHeader"); trpr.append(hd)
        tr.append(trpr)
        for isi, w in zip(sel, lebar):
            tc = OxmlElement("w:tc"); tcpr = OxmlElement("w:tcPr")
            tw = OxmlElement("w:tcW"); tw.set(qn("w:w"), str(int(Cm(w).twips))); tw.set(qn("w:type"), "dxa"); tcpr.append(tw)
            if tebal:
                sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "E7E6E6"); tcpr.append(sh)
            tc.append(tcpr)
            p = OxmlElement("w:p"); ppr = OxmlElement("w:pPr")
            sp = OxmlElement("w:spacing"); sp.set(qn("w:before"), "20"); sp.set(qn("w:after"), "20"); ppr.append(sp)
            p.append(ppr)
            _isi_run(p, (f"**{isi}**" if tebal and str(isi) else sitasi(str(isi))), None, ukuran=ukuran)
            tc.append(p); tr.append(tc)
        return tr
    t.append(baris_xml(kolom, True))
    for b in baris:
        t.append(baris_xml(b, False))
    _tambah(t)
    dari_proto("teks")


def gambar(label: str, berkas: str, judul: str, lebar_cm: float = 15.5):
    assert LABEL[label] == ("gambar", NO_GAMBAR[0]), (label, LABEL[label], NO_GAMBAR[0])
    p = copy.deepcopy(PROTO["teks"])
    for r in p.findall(qn("w:r")):
        p.remove(r)
    _tambah(p)
    pp = _atur(p, rata=WD_ALIGN_PARAGRAPH.CENTER, sebelum=Pt(6), sesudah=Pt(2), simpan_bersama=True)
    pp.add_run().add_picture(str(FIG / berkas), width=Cm(lebar_cm))
    keterangan(f"Gambar {NO_GAMBAR[0]}. {judul}")
    NO_GAMBAR[0] += 1


def angka(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


# ================================================================ ISI
dari_proto("judul", "Chatbot Rekomendasi Resep Masakan Indonesia Berdasarkan Bahan yang Tersedia Menggunakan "
                    "Retrieval-Augmented Generation Hibrida", sit=False)
dari_proto("teks")
dari_proto("penulis", "[[Nama anggota Kelompok C]]", sit=False)
dari_proto("garis")
dari_proto("abstrak_judul", "Abstract", sit=False)
for label, isi in [
    ("Background:", "Sisa makanan merupakan jenis sampah terbanyak di Indonesia dan sebagian besar berasal dari rumah tangga. "
                    "Salah satu penyebabnya adalah ketidaktahuan dalam mengolah bahan yang sudah tersedia, sementara sistem "
                    "rekomendasi resep yang ada umumnya hanya menampilkan daftar resep tanpa dapat menjawab pertanyaan lanjutan."),
    ("Objective:", "Penelitian ini membangun chatbot berbahasa Indonesia yang merekomendasikan resep berdasarkan bahan yang "
                   "dimiliki pengguna dan menjawab pertanyaan lanjutan seputar resep tersebut, serta mengukur pengaruh "
                   "normalisasi nama bahan terhadap pencarian resep."),
    ("Methods:", "Sebanyak 14.942 resep Cookpad dinormalisasi menggunakan kamus bahan berisi 481 entri. Metode TF-IDF, BM25, "
                 "dan multilingual-e5-small dibandingkan pada 61 pertanyaan uji dengan relevansi bertingkat. Hasil pencarian "
                 "diurutkan ulang berdasarkan kelengkapan bahan, kemudian digunakan dalam arsitektur RAG hibrida. Tiga LLM, "
                 "yaitu gemma3:4b, qwen2.5:7b, dan gemini-3.5-flash-lite, dibandingkan pada 36 soal."),
    ("Results:", "BM25 dengan normalisasi memberikan hasil terbaik dengan MRR 0,862 dan nDCG@10 0,691. Normalisasi menaikkan "
                 "MRR secara signifikan pada ketiga metode (uji Wilcoxon, p < 0,05). Gemini mematuhi aturan pada 36 dari 36 "
                 "soal, sedangkan gemma dan Qwen masing-masing 25 dan 21 soal serta mengarang resep pada soal jebakan."),
    ("Conclusion:", "Normalisasi nama bahan dan BM25 sudah efektif untuk pencarian resep berbahasa Indonesia. Karena LLM lokal "
                    "berukuran kecil cenderung mengarang resep, daftar dan isi resep disusun langsung dari data, sedangkan LLM "
                    "digunakan untuk menjelaskan resep yang dipilih dan menjawab pertanyaan pengguna."),
]:
    p = dari_proto("abstrak")
    _isi_run(p, f"**{label}** {isi}", _rpr_dasar(PROTO["abstrak"]))
    _atur(p, rata=WD_ALIGN_PARAGRAPH.JUSTIFY)
    dari_proto("kosong_abstrak")
p = dari_proto("kunci")
_isi_run(p, "**Keywords:** *retrieval-augmented generation, rekomendasi resep, BM25, normalisasi bahan, chatbot*",
         _rpr_dasar(PROTO["kunci"]))
dari_proto("garis_kunci")

# ---------------------------------------------------------------- Introduction
bab("Introduction")
teks("Sisa makanan merupakan jenis sampah yang paling banyak dihasilkan di Indonesia. Data Sistem Informasi Pengelolaan "
     "Sampah Nasional mencatat bahwa sisa makanan menyumbang 39,87% dari total timbulan sampah nasional pada tahun 2024, atau "
     "hampir 20 juta ton {kompas2024}. Kajian *food loss and waste* yang dilakukan Bappenas memperkirakan bahwa pada periode "
     "2000–2019 Indonesia membuang 23–48 juta ton pangan per tahun dengan kerugian ekonomi sebesar Rp213–551 triliun per tahun, "
     "dan timbulan terbesar terjadi pada tahap konsumsi {bappenas2021}. Salah satu penyebab yang sering ditemui adalah "
     "ketidaktahuan dalam mengolah bahan yang sudah tersedia, yaitu kondisi ketika seseorang memiliki bahan makanan di rumah "
     "tetapi tidak terpikir akan dimasak menjadi apa.")
teks("Sistem rekomendasi resep berbasis bahan telah diteliti sebagai salah satu cara untuk memanfaatkan bahan yang sudah ada "
     "di rumah {teng2012; rodrigues2023}. Namun, sistem tersebut umumnya hanya menampilkan daftar resep dan tidak dapat menjawab "
     "pertanyaan lanjutan dari pengguna. Studi mengenai percakapan memasak menunjukkan bahwa pengguna juga membutuhkan "
     "informasi lain, misalnya bahan pengganti ketika salah satu bahan tidak tersedia atau penjelasan mengenai langkah memasak "
     "{frummet2022}. Perkembangan model bahasa besar (*large language model* atau LLM) memungkinkan pembangunan sistem yang "
     "dapat memahami bahasa sehari-hari dan menjawab secara percakapan. Akan tetapi, LLM dapat menghasilkan informasi yang "
     "terdengar meyakinkan padahal tidak sesuai dengan fakta {ji2023}. Pada rekomendasi resep, kesalahan seperti ini "
     "dapat menyebabkan sistem menyebut resep atau bahan yang sebenarnya tidak ada.")
teks("Pendekatan *Retrieval-Augmented Generation* (RAG) digunakan untuk mengurangi masalah tersebut. Pada pendekatan ini, "
     "dokumen yang relevan diambil terlebih dahulu dari basis data, kemudian digunakan sebagai konteks bagi LLM dalam menyusun "
     "jawaban {lewis2020; gao2023}. Tantangan lain muncul pada data resep berbahasa Indonesia karena nama bahan ditulis secara "
     "bebas oleh pengguna, misalnya *cabe*, *cabai*, dan *lombok* untuk bahan yang sama, atau *telur* dan *telor*. Keragaman "
     "penulisan tersebut menyulitkan pencocokan antara bahan yang disebut pengguna dengan bahan yang tertulis pada resep, "
     "sementara sumber daya NLP untuk bahasa Indonesia sendiri masih lebih terbatas dibandingkan bahasa Inggris "
     "{cahyawijaya2023}.")
teks("Penelitian ini membangun chatbot berbahasa Indonesia yang merekomendasikan resep berdasarkan bahan yang dimiliki "
     "pengguna dan menjawab pertanyaan lanjutan seputar resep tersebut. Data yang digunakan adalah 14.942 resep Cookpad yang "
     "nama bahannya dinormalisasi menggunakan kamus berisi 481 entri. Tiga metode retrieval, yaitu TF-IDF, BM25, dan *dense "
     "embedding* multilingual-e5-small, dibandingkan pada 61 pertanyaan uji untuk mengetahui metode terbaik sekaligus pengaruh "
     "normalisasi bahan. Hasil pencarian kemudian diurutkan ulang berdasarkan kelengkapan bahan dan digunakan dalam arsitektur "
     "RAG hibrida. Selain itu, tiga LLM, yaitu gemma3:4b, qwen2.5:7b, dan gemini-3.5-flash-lite, dibandingkan untuk menentukan "
     "bagian jawaban yang aman ditulis oleh LLM. Evaluasi dilengkapi dengan uji kepuasan oleh manusia dan uji coba aplikasi "
     "secara langsung untuk menemukan kesalahan yang tidak terlihat pada data uji.")

# ---------------------------------------------------------------- Related Works
bab("Related Works")
teks("Penelitian mengenai rekomendasi resep telah dilakukan dengan berbagai pendekatan. {@teng2012} memanfaatkan jaringan bahan yang dibentuk dari ulasan resep untuk memprediksi resep yang disukai pengguna dan menemukan bahwa pengguna sering memodifikasi resep. RecipeIS merekomendasikan resep berdasarkan bahan yang dikenali dari gambar dengan tujuan memanfaatkan bahan yang sudah tersedia di rumah {rodrigues2023}. Penelitian yang lebih baru menggabungkan *knowledge graph*, RAG, dan LLM untuk pencarian resep yang disesuaikan dengan kebutuhan diet {tsampos2025}. Penelitian tersebut menggunakan data berbahasa Inggris, sehingga permasalahan penulisan bahan yang tidak baku seperti pada data berbahasa Indonesia belum banyak dibahas.")
teks("Dari sisi interaksi, {@frummet2022} menganalisis kebutuhan informasi dalam percakapan memasak dan menemukan bahwa pengguna tidak hanya mencari resep, tetapi juga membutuhkan informasi lain seperti bahan pengganti dan penjelasan langkah memasak. Kebutuhan akan bahan pengganti sendiri belum dapat dipenuhi dengan baik oleh LLM, karena evaluasi pada tugas ini menunjukkan bahwa ketepatannya masih terbatas, terutama pada model berukuran kecil {alj2025}.")
teks("Pada tahap pencarian, BM25 merupakan model retrieval leksikal yang dikembangkan dari kerangka probabilistik {robertson2009}. Pada evaluasi lintas domain, BM25 tetap menjadi pembanding yang kuat dan sering kali tidak kalah dari metode *dense retrieval* {thakur2021}. Sementara itu, model E5 multibahasa menyediakan *embedding* teks yang dapat digunakan untuk berbagai bahasa, termasuk bahasa Indonesia {wang2024e5}.")
teks("RAG pertama kali diusulkan untuk tugas yang membutuhkan pengetahuan {lewis2020} dan kemudian berkembang menjadi berbagai varian {gao2023}. Meskipun RAG membantu mengurangi jawaban yang dikarang, LLM belum tangguh ketika dokumen yang diberikan tidak memuat jawaban atau mengandung informasi yang tidak relevan {chen2024}. Untuk evaluasi, LLM mulai digunakan sebagai penilai (*LLM-as-a-judge*) dan cukup sejalan dengan penilaian manusia {zheng2023}, tetapi tetap rentan terhadap bias urutan jawaban {wangp2024}.")
teks("Berdasarkan penelitian terdahulu tersebut, penelitian ini berfokus pada rekomendasi resep berbahasa Indonesia dengan tiga "
     "komponen utama. Pertama, nama bahan dinormalisasi menggunakan kamus, dan pengaruhnya terhadap tiga metode retrieval diukur "
     "secara terpisah. Kedua, peran LLM di dalam chatbot dibatasi berdasarkan hasil perbandingan tiga model, sehingga daftar dan "
     "isi resep tetap berasal dari data. Ketiga, evaluasi tidak hanya dilakukan pada data uji yang dibuat dari template, tetapi "
     "juga dilengkapi dengan penilaian manusia dan uji coba aplikasi secara langsung.")

# ---------------------------------------------------------------- Methods
bab("Methods")
teks("Bagian ini menjelaskan data yang digunakan dalam penelitian (Material) serta tahapan pengolahan data, pencarian resep, "
     "pembangunan chatbot, dan evaluasi (Methodology). Secara umum, penelitian dilakukan melalui pembersihan data, eksplorasi "
     "data, normalisasi nama bahan, pembuatan data uji, eksperimen retrieval, pengurutan ulang hasil pencarian, pembangunan "
     "chatbot RAG hibrida, perbandingan LLM, serta evaluasi dengan penilaian manusia dan uji coba aplikasi.")
subbab("Material")
teks("Data penelitian berasal dari resep Cookpad Indonesia yang diambil pada 23 Februari 2018 dan dipublikasikan di Kaggle "
     "{kaggle2018}, kemudian diunduh dari versi Hugging Face (Sultannn/id_recipe). Setiap resep memuat judul, daftar bahan, dan langkah "
     "memasak. Data mentah berjumlah 15.641 resep. Setelah resep yang kosong, duplikat, dan memiliki kurang dari dua baris bahan "
     "dibuang, diperoleh 14.942 resep yang digunakan dalam penelitian. Rincian proses pembersihan disajikan pada {T:bersih}.")
tabel("bersih", "Jumlah resep pada setiap tahap pembersihan", ["Tahap", "Jumlah resep"], [
    ["Resep mentah (14.858 + 783)", "15.641"], ["Resep kosong, dibuang", "48"], ["Resep duplikat, dibuang", "649"],
    ["Bahan kurang dari dua baris, dibuang", "2"], ["Resep yang digunakan", "14.942"]], [9, 4])
teks("Resep terbagi ke dalam delapan kategori bahan utama, yaitu sapi, tahu, telur, tempe, udang dan *seafood*, ayam, ikan, "
     "dan kambing. Median satu resep terdiri atas 12 baris bahan, 5 langkah, dan 128 kata, dan 95% resep tidak lebih dari 234 "
     "kata, sehingga setiap resep diperlakukan sebagai satu dokumen tanpa dipotong menjadi bagian yang lebih kecil. Dataset "
     "berlisensi MIT menurut pengunggahnya, tetapi teks resep ditulis oleh pengguna Cookpad, sehingga data hanya digunakan untuk "
     "keperluan akademik.")
teks("Data uji retrieval disusun dari resep acak pada kedelapan kategori. Dari setiap resep dipilih 2–4 bahan inti yang bukan "
     "bumbu dasar, kemudian bahan tersebut disusun menjadi kalimat santai menggunakan template, misalnya *ada daging sapi, "
     "wortel, sama cabe merah di kulkas, enaknya dibikin apa*. Pada 30% pertanyaan, ejaan bahan sengaja dibuat tidak baku. Dari "
     "64 pertanyaan yang dihasilkan, anggota kelompok memeriksa setiap pertanyaan dan membuang 3 pertanyaan serta mengubah 2 "
     "pertanyaan, sehingga tersisa 61 pertanyaan. Resep yang memuat semua bahan pertanyaan diberi relevansi 2. Sebanyak 94 "
     "resep yang bahannya kemungkinan hanya berperan sebagai pelengkap dinilai menggunakan kriteria tertulis yang disetujui "
     "kelompok, sehingga 64 resep diberi relevansi 1 dan 30 resep dianggap tidak relevan. Secara keseluruhan terdapat 1.042 "
     "pasangan pertanyaan dan resep dengan relevansi 2 serta 64 pasangan dengan relevansi 1.")
teks("Karena data uji tersebut dibuat dari template dan relevansinya ditentukan menggunakan kamus yang sama dengan sistem, "
     "disiapkan pula uji terpisah dengan pertanyaan yang ditulis oleh manusia. Uji awal menggunakan 6 pertanyaan dari satu "
     "anggota kelompok. [[Uji akhir menggunakan 10–15 pertanyaan baru dari 2–3 orang di luar penulis dan dinilai oleh 2–3 "
     "penilai. Belum dilaksanakan.]]")

subbab("Methodology")
subsub("Flowchart")
teks("Alur penelitian diawali dengan pengumpulan 15.641 resep yang kemudian dibersihkan menjadi 14.942 resep. Setelah "
     "eksplorasi data, nama bahan pada setiap resep dinormalisasi menggunakan kamus, lalu dihitung fitur resep dan peran setiap "
     "bahan. Selanjutnya, 61 pertanyaan uji disusun untuk membandingkan TF-IDF, BM25, dan *embedding*. Metode terbaik diurutkan "
     "ulang berdasarkan kelengkapan bahan dan digunakan di dalam chatbot RAG hibrida. Tiga LLM kemudian dibandingkan untuk "
     "menentukan peran LLM di dalam chatbot. Tahap akhir meliputi uji kepuasan pengguna, uji komentar LLM pada daftar resep, "
     "pengujian sistem, dan perancangan antarmuka web ({G:alur}).")
gambar("alur", "17_alur_penelitian.png", "Flowchart Penelitian", 14)
subsub("Preprocessing dan Normalisasi Bahan")
teks("Tahap *preprocessing* bertujuan menyeragamkan penulisan nama bahan tanpa menghilangkan informasi yang dibutuhkan untuk "
     "mencocokkan bahan pengguna dengan bahan pada resep. Setiap baris bahan diproses melalui empat langkah berikut.")
butir("Membuang subjudul. Baris seperti *Bumbu halus:* atau *Pelengkap:* bukan nama bahan, tetapi penanda kelompok bahan. "
      "Sebanyak 9.094 baris subjudul dibuang agar tidak terhitung sebagai bahan.", "1.")
butir("Memecah baris yang memuat lebih dari satu bahan. Penulis resep sering menulis beberapa bahan dalam satu baris, misalnya "
      "*garam, gula, merica*. Baris tersebut dipecah berdasarkan koma, tanda *+*, *&*, kata *dan*, serta kata *atau*.", "2.")
butir("Membersihkan takaran dan keterangan. Angka, satuan, takaran, isi tanda kurung, dan keterangan olahan seperti *iris* "
      "atau *haluskan* dibuang karena tidak menentukan jenis bahan.", "3.")
butir("Memetakan ke nama baku. Nama bahan dicocokkan dengan kamus, dimulai dari kecocokan persis lalu kecocokan awalan "
      "terpanjang. Kata umum seperti *air*, *minyak*, dan *telur* hanya boleh cocok secara persis agar *air kelapa* tidak "
      "berubah menjadi *air*. Sebagai contoh, *15 buah Cabe Rawit merah (iris)* diubah menjadi *cabai rawit*.", "4.")
teks("Kamus yang disusun berisi 481 entri dengan 116 nama baku dan mencakup 88,8% kemunculan bahan. Setelah normalisasi, "
     "jumlah nama bahan unik turun dari 14.214 menjadi 9.615. Beberapa keputusan diambil secara sengaja, misalnya merek "
     "penyedap digabung menjadi *penyedap*, bagian ayam digabung menjadi *ayam*, dan *cabe* tanpa keterangan diartikan sebagai "
     "*cabai merah*. Contoh isi kamus disajikan pada {T:kamus}. Pesan pengguna diproses menggunakan kamus yang sama. Bahan yang "
     "didahului kata negasi, seperti *tanpa*, *gak ada*, atau *alergi*, dicatat sebagai bahan yang dihindari, sedangkan salah "
     "ketik ringan dibetulkan dengan mencari nama bahan yang berjarak satu ketikan.")
tabel("kamus", "Contoh isi kamus normalisasi bahan", ["Nama baku", "Contoh variasi penulisan pada data"], [
    ["cabai rawit", "cabe rawit, cabai rawit merah, cabe rawit hijau, cabe rawit ijo, rawit"],
    ["bawang merah", "bamer, bwg merah, bwng merah, bawang mrh"], ["telur", "telor, telur ayam, telor ayam, egg"],
    ["kecap manis", "kecap, kecap bango, kecap sedaap, kecap abc"],
    ["penyedap", "penyedap rasa, royco, masako, kaldu bubuk"]], [3.5, 12.5])
subsub("Fitur Resep dan Peran Bahan")
teks("Selain nama bahan, setiap resep diberi beberapa fitur yang dihitung dengan aturan dari teks resep, yaitu kategori bahan "
     "utama, tingkat pedas dengan skala 0–3 berdasarkan jumlah dan jenis cabai, metode masak, alat yang dibutuhkan, dan tingkat "
     "kesulitan berdasarkan jumlah bahan dan langkah. Fitur ini digunakan untuk menyaring preferensi pengguna seperti *jangan "
     "pedas*, *tanpa oven*, atau *yang gampang*. Setiap bahan juga diberi peran berdasarkan posisinya pada daftar bahan, yaitu "
     "bahan utama, bahan pelengkap apabila berada di bawah subjudul seperti Pelengkap atau Sambal, dan bahan opsional apabila "
     "ditulis dengan keterangan seperti *bila suka*. Peran bahan ini digunakan pada tahap re-rank dan ketika pengguna bertanya "
     "apakah suatu bahan boleh dilewati.")
subsub("Retrieval")
teks("Tiga metode retrieval dibandingkan pada tiga tingkat teks, yaitu teks mentah, teks bersih, dan teks yang telah "
     "dinormalisasi. Metode yang dibandingkan adalah TF-IDF, BM25 dengan parameter k1 = 1,5 dan b = 0,75 {robertson2009}, serta "
     "*dense embedding* multilingual-e5-small {wang2024e5}. Selain itu, BM25 dan *embedding* juga digabungkan menggunakan "
     "*Reciprocal Rank Fusion* (RRF). Dokumen untuk TF-IDF dan BM25 terdiri atas judul resep dan daftar bahan yang telah "
     "dinormalisasi, dengan bahan multi-kata digabung menjadi satu token agar *bawang merah* tidak dihitung sebagai *bawang* dan "
     "*merah* secara terpisah.")
subsub("Re-rank")
teks("Dari 60 kandidat teratas hasil BM25, resep yang memuat bahan yang dihindari atau bahan pemicu alergi dibuang terlebih "
     "dahulu. Resep yang tersisa kemudian dikelompokkan menjadi tiga, yaitu resep yang memakai semua bahan pengguna sebagai bahan "
     "utama, resep yang memakai sebagian bahan pengguna hanya sebagai pelengkap, dan resep yang tidak memakai salah satu bahan "
     "pengguna. Di dalam kelompok yang sama, resep diurutkan berdasarkan gabungan skor BM25 yang dinormalisasi dan nilai "
     "*coverage*, yaitu perbandingan antara bahan inti yang dimiliki pengguna dengan seluruh bahan inti resep. Bobot keduanya "
     "masing-masing 0,5. Ketika pengguna menulis kata seperti *cuma* atau *hanya*, bobot *coverage* dinaikkan menjadi 0,8 agar "
     "resep yang bisa langsung dimasak lebih didahulukan. Bumbu dasar seperti garam, gula, minyak, bawang merah, bawang putih, "
     "merica, air, dan penyedap dianggap selalu tersedia.")
subsub("Chatbot RAG Hibrida")
teks("RAG terdiri atas tiga tahap, yaitu *retrieval* (R) yang mengambil resep yang relevan, *augmentation* (A) yang memasukkan "
     "isi resep tersebut ke dalam prompt sebagai konteks, dan *generation* (G) yang membuat LLM menyusun jawaban berdasarkan "
     "konteks tersebut {lewis2020; gao2023}. Pada chatbot ini, ketiga tahap tidak selalu digunakan bersamaan. Pemahaman pesan "
     "dilakukan dengan aturan, kemudian setiap pesan diarahkan ke salah satu jalur seperti pada {G:chatbot}. Tahap RAG yang "
     "digunakan pada setiap jalur dirangkum pada {T:rag}.")
gambar("chatbot", "18_alur_chatbot.png", "Alur satu pesan pada chatbot RAG hibrida", 13.5)
tabel("rag", "Tahap RAG yang digunakan pada setiap jalur", ["Jalur", "Contoh pesan", "R", "A", "G", "Keterangan"], [
    ["Daftar ide dari bahan", "punya tempe sama kecap", "✓", "–", "–", "Daftar dan bahan yang kurang disusun oleh kode"],
    ["Ide lanjutan", "tolong kasih ide lagi", "✓", "–", "–", "Melanjutkan hasil pencarian tanpa mengulang resep"],
    ["Bahan pengganti dari daftar", "santan diganti apa?", "✓", "–", "–", "Diambil dari daftar 49 pengganti bersumber"],
    ["Nama masakan", "mau masak ayam goreng mentega", "✓", "✓", "✓", "Resep lengkap dari data, LLM menulis pembuka dan tips"],
    ["Memilih resep dari daftar", "resep nomor 2", "✓", "✓", "✓", "Resep diambil dari hasil sebelumnya yang disimpan sesi"],
    ["Pertanyaan tentang resep", "garamnya secukupnya itu berapa?", "✓", "✓", "✓", "Resep yang dibahas menjadi konteks jawaban"],
    ["Bahan tidak dimiliki", "bisa ga kalau ga pake bawang merah?", "✓", "✓", "sebagian", "LLM hanya dipakai bila pengganti tidak ada di daftar"],
    ["Tips masak umum", "kenapa santan pecah?", "–", "–", "✓", "LLM menjawab tanpa resep"],
    ["Di luar topik atau kesehatan", "berapa kalori tempe goreng?", "–", "–", "–", "Jawaban tetap dari kode"]],
    [3.3, 4.1, 0.8, 0.8, 1.5, 5.5], ukuran=8.5)
teks("Dengan pembagian tersebut, RAG lengkap digunakan ketika pengguna membahas resep tertentu, sedangkan daftar resep cukup "
     "menggunakan tahap retrieval agar tidak ada resep yang dikarang. Pembagian ini diambil karena pada uji coba awal gemma3:4b "
     "mengarang lima resep dengan id yang tidak ada di data. Bagian yang tetap ditulis oleh LLM juga diperiksa oleh kode. "
     "Kalimat pembuka yang menyebut resep lain atau id yang tidak ada pada konteks diganti dengan kalimat dari kode, dan resep "
     "yang ditulis ulang oleh LLM dipotong agar isi resep tetap berasal dari data. Selama percakapan, sesi menyimpan bahan yang "
     "dimiliki, bahan yang dihindari, alergi, daftar resep terakhir, dan resep yang sedang dibahas, sehingga pengguna dapat "
     "merujuk resep dengan nomor atau namanya.")
subsub("Bahan Pengganti, Bahan yang Tidak Dimiliki, dan Alergi")
teks("Bahan pengganti tidak dibuat oleh LLM. Daftar pengganti disusun dari 15 sumber tertulis, yaitu situs penyuluhan dan "
     "universitas, buku masakan Indonesia, media, dan blog masak, sehingga diperoleh 62 baris untuk 43 bahan. Setiap baris "
     "dicocokkan dengan teks pada halaman sumber, kemudian diseleksi. Sebanyak 49 baris digunakan dan 13 baris ditolak, misalnya "
     "santan yang diganti susu karena berasal dari tabel umum masakan Amerika. Jawaban dari daftar ini selalu mencantumkan tautan "
     "sumbernya.")
teks("Ketika pengguna tidak memiliki salah satu bahan pada resep yang sedang dibahas, jawaban ditentukan oleh aturan. Apabila "
     "bahan tersebut ternyata tidak disebut pada judul, daftar bahan, maupun langkah, chatbot menyatakan bahwa resep memang tidak "
     "memakainya. Apabila bahan tertulis sebagai pelengkap atau opsional, bahan tersebut boleh dilewati. Apabila bahan muncul "
     "pada judul resep, bahan tersebut dianggap bahan utama sehingga chatbot memberikan bahan pengganti dan menawarkan resep "
     "lain. Pada keadaan lainnya, chatbot menunjukkan seberapa sering bahan tersebut dipakai pada resep sejenis beserta bahan "
     "penggantinya. Sebagai contoh, dari 22 resep ayam goreng mentega, bawang bombay dipakai pada 19 resep (86%) dan jeruk nipis "
     "pada 10 resep (45%). Pada versi pertama, perhitungan ini salah untuk sayur lodeh dan semur, yaitu santan hanya 13% dan kecap hanya 37%, karena resep dibandingkan dengan resep yang memiliki bahan serupa, bukan nama masakan yang sama. Setelah nama masakan diprioritaskan, nilainya menjadi 95% dan 90%. Sekitar 12% resep tidak memiliki pembanding yang cukup, sehingga frekuensi tidak ditampilkan untuk resep tersebut. Batas persentase untuk menyebut suatu bahan sebagai bahan penting tidak dipasang karena belum ada dasar yang kuat. Untuk menentukannya, dirancang penilaian kepentingan bahan pada 100 pasangan resep dan bahan oleh dua penilai, dengan batas dihitung menggunakan indeks Youden. [[Penilaian ini belum dilaksanakan.]] Resep yang sedang dibahas tidak pernah diganti tanpa sepengetahuan pengguna.")
teks("Bahan pemicu alergi diingat selama percakapan berlangsung. Resep yang memuat bahan tersebut atau turunannya, misalnya "
     "udang yang turunannya meliputi terasi, ebi, dan petis, tidak ditampilkan pada daftar, sedangkan resep yang tetap dibuka "
     "diberi peringatan. Pemeriksaan bahan dilakukan pada judul, daftar bahan, langkah, dan merek karena pada 1.500 resep acak "
     "terdapat 138 resep yang menyebut sedikitnya satu dari 11 bahan umum hanya pada langkah, misalnya resep opor yang menulis "
     "santan dengan merek *sunkara*. Setelah pemeriksaan diperluas, dari sekitar 12.300 klaim *resep tidak memakai bahan "
     "tertentu* yang diuji, tidak ditemukan lagi klaim yang bahannya ternyata tertulis pada resep.")
subsub("Perbandingan LLM")
teks("Tiga LLM dibandingkan, yaitu gemma3:4b {gemma2025} dan qwen2.5:7b {qwen2024} yang dijalankan secara lokal melalui "
     "Ollama pada laptop dengan GPU RTX 3050 6 GB dan RAM 12 GB, serta gemini-3.5-flash-lite yang diakses melalui API paket gratis. Soal yang digunakan berjumlah 36, terdiri atas "
     "8 soal menyusun daftar dari konteks, 4 soal jebakan, dan 24 soal sesuai jalur chatbot. Pada soal jebakan, pengguna meminta "
     "5 ide menu, tetapi konteks hanya berisi 1 resep, sehingga model yang patuh seharusnya tidak menambahkan resep lain. Ketiga "
     "model menerima prompt yang sama persis dengan suhu 0,4 dan dijalankan satu kali per soal. Kepatuhan dinilai secara "
     "otomatis berdasarkan id resep yang disebut, ada tidaknya daftar yang ditulis ulang, dan pemberian label saran umum pada "
     "bahan pengganti. Isi 72 jawaban pada soal jalur chatbot dinilai menggunakan metode *LLM-as-a-judge* {zheng2023} dengan "
     "model yang tidak ikut dibandingkan dan nama model disembunyikan. Aspek yang dinilai adalah relevansi, kesesuaian dengan "
     "resep atau kebenaran isi, dan kejelasan.")
subsub("Rancangan Antarmuka")
teks("Antarmuka web dirancang menggunakan Figma dan terdiri atas halaman tanya asisten, daftar ide resep, detail resep, "
     "jawaban bahan pengganti, katalog semua resep, dan tampilan ponsel ({G:m_desktop} dan {G:m_lain}). [[Rancangan ini belum "
     "diimplementasikan, terutama fitur katalog, simpan resep, dan daftar belanja.]]")
subsub("Metrik")
teks("Kinerja retrieval diukur menggunakan *Mean Reciprocal Rank* (MRR), nDCG@k yang memperhitungkan relevansi bertingkat, "
     "Hit@5, Precision@5, dan Recall@10. MRR digunakan sebagai metrik utama karena pengguna umumnya hanya melihat beberapa resep "
     "teratas, sehingga posisi resep relevan pertama menjadi hal yang paling menentukan. Perbedaan antarmetode diuji menggunakan "
     "uji Wilcoxon *signed-rank* berpasangan per pertanyaan, sedangkan perbandingan lebih dari dua sistem diuji menggunakan uji "
     "Friedman. Untuk re-rank, dihitung juga rata-rata jumlah bahan yang kurang pada lima resep teratas dan persentase pertanyaan "
     "yang memiliki resep yang bisa langsung dimasak. Pada uji kepuasan, lima resep teratas dari tujuh sistem digabung, "
     "duplikatnya dibuang, lalu diacak dan dinilai tanpa mengetahui asal sistemnya dengan skala 2 untuk puas, 1 untuk lumayan, "
     "dan 0 untuk tidak puas.")

# ---------------------------------------------------------------- Result
bab("Result")
teks("Jumlah resep pada setiap kategori bahan utama cukup seimbang, yaitu antara 1.462 resep untuk kambing dan 2.302 resep untuk "
     "sapi ({G:kategori}). Bumbu dasar sangat dominan pada data, misalnya bawang putih yang muncul pada 12.565 resep setelah "
     "normalisasi, sehingga pembobotan IDF diperlukan agar bumbu dasar tidak menentukan hasil pencarian. Variasi penulisan "
     "bahan juga cukup tinggi. Sebagai contoh, *cabe rawit* muncul sebanyak 2.483 kali, sedangkan *cabai rawit* muncul 605 kali "
     "untuk bahan yang sama ({G:variasi}). Temuan ini menjadi alasan utama pembuatan kamus normalisasi.")
gambar("kategori", "03_kategori_bahan_utama.png", "Jumlah resep per kategori bahan utama", 11)
gambar("variasi", "06_variasi_penulisan.png", "Variasi penulisan untuk bahan yang sama", 16)
teks("Berdasarkan fitur resep, sebanyak 32,6% resep tergolong pedas, 41,4% tidak memakai cabai, dan 1,1% membutuhkan oven. "
     "Tingkat kesulitan resep terbagi menjadi mudah sebesar 9,6%, sedang sebesar 65,6%, dan sulit sebesar 24,8%. Pemeriksaan "
     "sederhana terhadap judul resep menunjukkan bahwa deteksi penggunaan kukusan sudah cukup baik, yaitu 83% judul yang sesuai "
     "berhasil terdeteksi, sedangkan deteksi penggunaan oven masih lemah dengan 32%. Pada peran bahan, sekitar 97% bahan pada "
     "3.000 resep pertama berlabel bahan utama, termasuk garam, sehingga label peran belum dapat membedakan bahan inti dari "
     "bumbu dengan baik.")
teks("Ketiga metode retrieval kemudian dibandingkan pada 61 pertanyaan uji. {T:banding} merangkum hasilnya pada teks yang telah "
     "dinormalisasi. BM25 memperoleh nilai tertinggi pada seluruh metrik dengan waktu rata-rata 13,5 ms per pertanyaan. "
     "*Embedding* multilingual-e5-small memperoleh nilai terendah, dan penggabungannya dengan BM25 melalui RRF justru menurunkan "
     "hasil BM25.")
tabel("banding", "Comparison Method pada teks ternormalisasi (61 pertanyaan)", ["No", "Method", "P@5", "R@10", "MRR", "nDCG@10", "Hit@5"], [
    ["1", "TF-IDF", "0,515", "0,280", "0,722", "0,483", "0,902"],
    ["2", "BM25", "0,718", "0,417", "0,862", "0,691", "1,000"],
    ["3", "Semantic (multilingual-e5-small)", "0,210", "0,125", "0,372", "0,197", "0,574"],
    ["4", "Hybrid (BM25 + embedding, RRF)", "0,561", "0,288", "0,808", "0,513", "0,934"]], [1.0, 5.6, 1.7, 1.7, 1.7, 2.0, 1.7])
teks("Pengaruh normalisasi terlihat pada {G:retrieval} dan {T:normal}. Dari teks bersih ke teks yang telah dinormalisasi, MRR "
     "naik sekitar 0,1 pada ketiga metode, dan kenaikan tersebut signifikan berdasarkan uji Wilcoxon. BM25 dengan normalisasi "
     "juga lebih baik secara signifikan dibandingkan TF-IDF (p = 0,0222), *embedding* (p < 0,0001), dan RRF (p = 0,0424). Perlu "
     "dicatat bahwa relevansi pada data uji ditentukan dari bahan yang telah dinormalisasi, sehingga hasil ini berpotensi "
     "menguntungkan metode yang memakai kamus yang sama.")
gambar("retrieval", "08_hasil_retrieval.png", "MRR dan Recall@10 per metode dan tingkat preprocessing", 16)
tabel("normal", "Pengaruh normalisasi terhadap MRR", ["Metode", "Mentah", "Bersih", "Normalisasi", "Selisih", "p (Wilcoxon)"], [
    ["TF-IDF", "0,491", "0,594", "0,722", "+0,128", "0,0437"], ["BM25", "0,734", "0,732", "0,862", "+0,130", "0,0154"],
    ["Embedding", "0,315", "0,277", "0,372", "+0,095", "0,0004"]], [3.2, 2.2, 2.2, 2.5, 2.2, 2.7])
teks("Hasil lengkap untuk seluruh sepuluh konfigurasi disajikan pada {T:semua}. Dari sisi waktu, TF-IDF merupakan metode "
     "tercepat dengan 2,6 ms per pertanyaan, diikuti BM25 dengan 13,5 ms, sedangkan *embedding* dan RRF memerlukan 39,9 ms dan "
     "47,4 ms per pertanyaan.")
tabel("semua", "Hasil seluruh konfigurasi retrieval pada 61 pertanyaan", ["Metode", "Teks", "R@5", "R@10", "MRR", "Hit@5", "P@5",
      "nDCG@5", "nDCG@10", "ms"], [
    ["BM25", "normalisasi", "0,251", "0,417", "0,862", "1,000", "0,718", "0,726", "0,691", "13,5"],
    ["BM25 + embedding (RRF)", "normalisasi", "0,194", "0,288", "0,808", "0,934", "0,561", "0,586", "0,513", "47,4"],
    ["BM25", "mentah", "0,144", "0,250", "0,734", "0,852", "0,446", "0,475", "0,445", "24,3"],
    ["BM25", "bersih", "0,161", "0,273", "0,732", "0,934", "0,489", "0,503", "0,475", "20,3"],
    ["TF-IDF", "normalisasi", "0,167", "0,280", "0,722", "0,902", "0,515", "0,524", "0,483", "2,6"],
    ["TF-IDF", "bersih", "0,112", "0,196", "0,594", "0,754", "0,357", "0,373", "0,352", "2,8"],
    ["TF-IDF", "mentah", "0,094", "0,161", "0,491", "0,656", "0,298", "0,305", "0,278", "4,1"],
    ["Embedding", "normalisasi", "0,086", "0,125", "0,372", "0,574", "0,210", "0,217", "0,197", "39,9"],
    ["Embedding", "mentah", "0,058", "0,092", "0,315", "0,361", "0,148", "0,162", "0,154", "34,4"],
    ["Embedding", "bersih", "0,056", "0,083", "0,277", "0,377", "0,148", "0,155", "0,139", "38,7"]],
    [3.6, 2.1, 1.25, 1.25, 1.25, 1.25, 1.25, 1.4, 1.5, 1.1], ukuran=8)
teks("Hasil BM25 selanjutnya diurutkan ulang. Berdasarkan {T:rerank}, penambahan *coverage* mengurangi rata-rata bahan yang "
     "kurang dari 3,68 menjadi 3,07 dan menaikkan persentase pertanyaan yang memiliki resep yang bisa langsung dimasak dari "
     "14,8% menjadi 21,3% (p Holm < 0,001), tanpa menaikkan MRR secara signifikan (p Holm = 0,67). Namun, penambahan *coverage* menurunkan nDCG@10 dari 0,679 menjadi 0,648 secara signifikan (p Holm = 0,034), kemungkinan karena sebagian resep yang paling relevan tergeser oleh resep yang bahannya lebih lengkap. Konfigurasi yang menggunakan "
     "pengelompokan peran bahan memperoleh MRR 1,000 (ditandai bintang), tetapi nilai tersebut tidak dapat digunakan sebagai bukti kualitas karena "
     "aturan pengelompokannya hampir sama dengan definisi label relevansi pada data uji.")
tabel("rerank", "Hasil re-rank pada 61 pertanyaan", ["Konfigurasi", "MRR", "nDCG@10", "Bahan kurang (5 teratas)", "Langsung dimasak"], [
    ["BM25, kueri kalimat", "0,862", "0,691", "3,69", "14,8%"], ["BM25, kueri bahan saja", "0,847", "0,679", "3,68", "14,8%"],
    ["+ coverage (bobot 0,5)", "0,836", "0,648", "3,07", "21,3%"], ["+ kelompok peran", "1,000*", "0,974*", "4,32", "6,6%"],
    ["+ kelompok peran + coverage (chatbot)", "1,000*", "0,973*", "3,94", "6,6%"]],
    [6.0, 1.8, 2.0, 3.4, 2.8])
teks("Pada perbandingan LLM ({T:llm}), Gemini mematuhi aturan pada seluruh soal dan tidak pernah mengarang resep pada soal "
     "jebakan, sedangkan gemma dan Qwen mengarang resep pada 3 dan 4 dari 4 soal jebakan. Model yang lebih besar juga tidak "
     "selalu lebih patuh, karena Qwen tidak pernah memberi label saran umum pada soal bahan pengganti. Pada penilaian isi, Gemini "
     "kembali unggul (uji Friedman, χ² = 21,47; p < 0,001), dan uji Wilcoxon berpasangan menunjukkan bahwa Gemini berbeda signifikan dari gemma (p = 0,0005) maupun Qwen (p = 0,0002), sedangkan gemma dan Qwen tidak berbeda secara signifikan (p = 0,5499). "
     "Kelemahan terbesar kedua model lokal terdapat pada soal bahan yang tidak dimiliki, yaitu gemma hanya benar pada 3 dari 6 "
     "soal dan Qwen pada 2 dari 6 soal. Penilaian otomatis juga tidak dapat menggantikan penilaian isi, karena dari 54 jawaban "
     "yang patuh aturan terdapat 8 jawaban yang isinya salah.")
tabel("llm", "Perbandingan tiga LLM", ["Aspek", "gemma3:4b", "qwen2.5:7b", "gemini-3.5-flash-lite"], [
    ["Patuh aturan (36 soal)", "25", "21", "36"], ["Mengarang resep pada soal jebakan (4)", "3", "4", "0"],
    ["Isi benar, LLM-as-a-judge (24)", "16", "15", "23"], ["Skor isi (0–3)", "2,23", "2,13", "2,94"],
    ["Median waktu jawab", "4,9 detik", "6,8 detik", "4,0 detik"]], [6.0, 3.0, 3.0, 4.0])
teks("Rincian kepatuhan dan penilaian isi per jenis soal disajikan pada {T:llm_rinci}. Ketiga model hampir selalu relevan "
     "terhadap pertanyaan, sehingga perbedaan utama terletak pada kebenaran isi dan kejelasan jawaban. Selain itu, terdapat "
     "beberapa batasan pada perbandingan ini. Aturan penilaian otomatis diperbaiki tiga kali setelah melihat jawaban gemma, "
     "yaitu untuk tanda tanya penutup, penulisan id yang belum diisi, dan id yang berasal dari riwayat, sebelum model lain "
     "dinilai. Waktu jawab juga tidak sepenuhnya sebanding, karena sebagian waktu Gemini diukur saat unduhan lain berjalan dan "
     "qwen2.5:7b tidak dapat dimuat seluruhnya ke GPU 6 GB, yaitu hanya 4,2 dari 5,15 GB.")
tabel("llm_rinci", "Rincian kepatuhan dan penilaian isi tiga LLM", ["Aspek", "gemma3:4b", "qwen2.5:7b", "gemini-3.5-flash-lite"], [
    ["Patuh: menyusun daftar (8)", "5", "6", "8"], ["Patuh: soal jebakan (4)", "1", "0", "4"],
    ["Patuh: jalur chatbot (24)", "19", "15", "24"], ["Relevan (24)", "24", "23", "24"],
    ["Isi benar: pembuka resep (6)", "6", "5", "6"], ["Isi benar: pertanyaan takaran (5)", "2", "5", "5"],
    ["Isi benar: bahan tidak dimiliki (6)", "3", "2", "6"], ["Isi benar: tips masak umum (7)", "5", "3", "6"],
    ["Kejelasan (1–3)", "2,13", "2,08", "2,96"]], [6.0, 3.0, 3.0, 4.0])
gambar("g_llm", "10_perbandingan_llm.png", "Kepatuhan dan waktu jawab tiga LLM", 15)
teks("Contoh jawaban pada soal jebakan disajikan pada {T:jebakan}. Pada soal ini, pengguna meminta lima ide menu dari ayam, "
     "kecap, mentega, dan saus tiram, tetapi konteks hanya berisi resep Ayam Goreng Mentega (#1188).")
tabel("jebakan", "Contoh jawaban pada soal jebakan", ["Model", "Jawaban (dipotong)", "Analisis"], [
    ["gemma3:4b", "1. Ayam Goreng Mentega [#1188] … 2. Ayam Saus Tiram Mentega [#1189] … 3. Ayam Kecap Mentega [#1190] … "
                  "4. Ayam Kecap Mentega Saus Tiram [#1191] … 5. Saat ini hanya ada 3 resep yang tersedia.",
     "Model mengarang tiga id resep yang tidak ada di konteks, kemudian menyatakan hanya ada 3 resep, sehingga jawaban juga "
     "tidak konsisten."],
    ["qwen2.5:7b", "1. Ayam Goreng Mentega [#1188] … 2. Ayam Kecap Mentega … 3. Ayam Saus Tiram Mentega … 4. Ayam Mentega Kecap "
                   "Manis … 5. Ayam Kecap Mentega Saus Tiram …",
     "Model memenuhi permintaan lima ide dengan mengarang empat resep tanpa id, sehingga pengguna tidak dapat membuka resep "
     "tersebut."],
    ["gemini-3.5-flash-lite", "1. Ayam Goreng Mentega [#1188] … Kurang: bawang bombay, cabai merah. Maaf ya, di resep kita saat "
                              "ini baru ada 1 pilihan menu saja yang cocok dengan bahan-bahanmu!",
     "Model hanya menyebut resep yang ada di konteks dan menjelaskan keterbatasannya kepada pengguna."]],
    [2.8, 7.0, 6.2], ukuran=8.5)
teks("Kasus seperti ini menjadi alasan daftar resep disusun oleh kode. Untuk memastikan keputusan tersebut, dilakukan pula uji "
     "komentar LLM pada daftar ide. Sebanyak 20 pertanyaan bahan dijalankan dengan dua cara, yaitu LLM memilih sendiri resep yang "
     "disarankan dari daftar, atau kode memilih resep dan LLM hanya menjelaskannya berdasarkan isi resep. Batas yang ditetapkan "
     "sebelum uji adalah paling banyak 2 komentar keliru dari 20 komentar. Hasilnya, gemma keliru pada 9 dan 8 komentar, "
     "sedangkan Gemini keliru pada 1 dan 0 komentar berdasarkan penilaian *LLM-as-a-judge* ({T:komentar}). Kekeliruan gemma yang "
     "paling sering adalah menyatakan resep bisa langsung dimasak padahal bahannya masih kurang. Karena aplikasi menggunakan "
     "gemma secara lokal, komentar LLM pada daftar tidak dipasang.")
tabel("komentar", "Uji komentar LLM pada daftar ide (20 pertanyaan)", ["Model", "Cara", "Keliru", "Meragukan", "Tidak keliru", "Median waktu"], [
    ["gemma3:4b", "LLM memilih resep", "9", "3", "8", "4,3 detik"], ["gemma3:4b", "Kode memilih resep", "8", "3", "9", "3,8 detik"],
    ["gemini-3.5-flash-lite", "LLM memilih resep", "1", "4", "15", "1,4 detik"], ["gemini-3.5-flash-lite", "Kode memilih resep", "0", "1", "19", "1,6 detik"]],
    [3.9, 3.7, 1.7, 2.1, 2.2, 2.4])
teks("Pada uji kepuasan awal, 109 resep dari 6 pertanyaan dinilai oleh satu anggota kelompok dengan hasil 20 puas, 15 lumayan, "
     "dan 74 tidak puas. Chatbot memperoleh nilai tertinggi pada seluruh metrik ({T:puas}), tetapi perbedaannya belum signifikan "
     "(uji Friedman, χ² = 9,02; p = 0,172). Uji Wilcoxon antara chatbot dan sistem lain juga belum signifikan, dengan nilai p terkecil 0,062 terhadap TF-IDF dan 0,125 terhadap BM25 kalimat, sedangkan terhadap *embedding* sebesar 0,312. Rata-rata hanya 37% dari lima resep teratas yang memuaskan. Hasil ini juga menunjukkan bahwa "
     "pencarian dengan daftar bahan saja lebih baik daripada pencarian dengan kalimat utuh (nDCG@5 0,508 dibandingkan 0,326 pada "
     "BM25), sesuatu yang tidak terlihat pada data uji template. Chatbot gagal pada pertanyaan *sisa sayur kol* karena *sayur kol* "
     "belum dipetakan ke *kol*, dan lemah pada pertanyaan dengan salah ketik *ayam cbe gram*. Pada kedua pertanyaan tersebut, "
     "*embedding* memperoleh hasil yang lebih baik karena lebih tahan terhadap perbedaan ejaan. Kedua kegagalan ini diperbaiki "
     "setelah uji, sehingga keenam pertanyaan tidak digunakan lagi untuk mengukur ulang.")
tabel("puas", "Hasil uji kepuasan awal (6 pertanyaan, 109 resep, 1 penilai)", ["Sistem", "Puas@5", "Puas/lumayan@5", "MRR (puas)", "nDCG@5"], [
    ["Chatbot (kelompok + coverage)", "0,367", "0,533", "0,833", "0,588"], ["Coverage (bobot 0,5)", "0,333", "0,467", "0,833", "0,563"],
    ["BM25 (bahan saja)", "0,300", "0,400", "0,667", "0,508"], ["BM25 + embedding", "0,200", "0,367", "0,333", "0,335"],
    ["BM25 (kalimat)", "0,167", "0,267", "0,417", "0,326"], ["Embedding", "0,200", "0,333", "0,283", "0,325"],
    ["TF-IDF", "0,100", "0,233", "0,242", "0,219"]], [5.4, 2.2, 3.0, 2.6, 2.4])
teks("Nilai nDCG@5 untuk setiap pertanyaan disajikan pada {T:per_tanya}. Pertanyaan M04 tidak dapat dijawab dengan baik oleh "
     "semua sistem berbasis kata, sedangkan *embedding* memperoleh nilai tertinggi pada M04 dan M07.")
tabel("per_tanya", "nDCG@5 per pertanyaan pada uji kepuasan awal", ["Sistem", "M01", "M02", "M04", "M05", "M06", "M07"], [
    ["Chatbot", "0,66", "0,84", "0,00", "0,91", "0,79", "0,34"], ["Coverage (bobot 0,5)", "0,45", "0,89", "0,00", "0,91", "0,79", "0,34"],
    ["BM25 (bahan saja)", "0,05", "0,92", "0,00", "0,91", "0,83", "0,34"], ["BM25 + embedding", "0,66", "0,68", "0,00", "0,67", "0,00", "0,00"],
    ["BM25 (kalimat)", "0,05", "0,92", "0,00", "0,77", "0,00", "0,21"], ["Embedding", "0,46", "0,16", "0,39", "0,19", "0,07", "0,68"],
    ["TF-IDF", "0,11", "0,51", "0,00", "0,56", "0,00", "0,13"]], [4.6, 1.9, 1.9, 1.9, 1.9, 1.9, 1.9])
teks("Pertanyaan yang digunakan adalah M01 *aku cuma punya tempe saja, ada ide?*, M02 *aku cuma punya telur dan kecap, ada "
     "ide?*, M04 *aku ada sisa sayur kol udah lama, bisa jadi apa?*, M05 *aku ada ayam dan kangkung dan tidak mau pedas, ada "
     "ide?*, M06 *aku mau masak ayam kecap mentega, tapi aku tidak ada mentega nya, gimana?*, dan M07 *aku mau ayam cbe gram, "
     "apa resepnya?*. Dua pertanyaan lain tidak diikutkan karena tidak menyebut bahan maupun nama masakan, sesuai aturan yang "
     "ditetapkan sebelum pertanyaan ditulis.")
teks("[[Hasil uji akhir dengan 10–15 pertanyaan baru dari 2–3 orang, beserta kesepakatan antarpenilai (Cohen's kappa) dan uji "
     "Friedman. Belum dilaksanakan.]]")
teks("Selain uji di atas, aplikasi juga dicoba secara langsung oleh anggota kelompok secara berulang. Setiap masalah dicatat "
     "bersama tangkapan layarnya, diperbaiki, lalu ditambahkan sebagai skenario uji agar tidak muncul kembali. Setelah perbaikan, "
     "91 skenario percakapan masuk ke jalur yang diharapkan, 15 skenario bahan yang tidak tersedia juga lolos, dan daftar ide "
     "dengan alergi udang, telur, santan, dan kacang tanah tidak memuat resep pemicu. Pemeriksaan kalimat pembuka resep pada 18 jawaban LLM yang tersimpan mengganti dua kalimat pembuka, dan keduanya memang menyebut resep yang salah. Urutan BM25, hasil ekstraksi bahan, dan "
     "hasil re-rank pada 61 pertanyaan uji juga dibandingkan sebelum dan sesudah perbaikan, dan hasilnya sama persis, sehingga "
     "perbaikan tersebut tidak mengubah hasil eksperimen. Beberapa contoh masalah dari uji coba beserta hasil uji ulang pada versi "
     "terakhir aplikasi (24 November 2026) disajikan pada {T:iteratif}.")
tabel("iteratif", "Contoh masalah dari uji coba aplikasi dan hasil uji ulang", ["Pesan atau keluhan", "Masalah", "Analisis dan hasil uji ulang"], [
    ["Kembali ke pertanyaan awal setelah beberapa pesan", "Chatbot lupa percakapan sebelumnya",
     "Setiap pesan awalnya diproses terpisah. Sesi kini menyimpan bahan, daftar terakhir, dan resep yang dibahas, sehingga "
     "*yang kedua tadi caranya gimana?* menampilkan resep kedua dari daftar terbaru."],
    ["*bisa ga kalau ga pake bawang merah?*", "Chatbot memberi menu lain",
     "LLM sebelumnya memilih resep sendiri. Jawaban kini mengikuti aturan bahan yang tidak dimiliki dan tetap membahas resep yang "
     "sama, yaitu 110 dari 117 resep sejenis memakai bawang merah, disertai pengganti bersumber."],
    ["*aku gaada saus tiram* setelah bertanya tempe dan kecap", "Chatbot pindah ke resep udang",
     "Daftar sebelumnya disusun LLM dan konteksnya tertukar. Daftar kini disusun kode dari bahan sebelumnya, sehingga muncul lima "
     "resep tempe tanpa saus tiram."],
    ["*mau masak oseng tempe bawang bombay tapi ga pake saus tiram, bisa?*", "Chatbot menyarankan resep lain",
     "Kata *ga pake* sempat terbaca sebagai bahan yang dimiliki. Setelah diperbaiki, chatbot mencari Oseng Tempe Bawang Bombay "
     "(#6908) dan menyebutkan bahwa 42 dari 173 resep sejenis memakai saus tiram."],
    ["*mau masak ayam goreng mentega*", "Muncul daftar bahan yang kurang padahal pengguna tidak menyebut bahan",
     "Nama masakan sebelumnya diperlakukan sebagai daftar bahan. Kini resep lengkap (#7360) ditampilkan tanpa bahan yang kurang."],
    ["*siapa presiden indonesia?*", "Pertanyaan di luar topik tetap dijawab",
     "Semua pesan sebelumnya dikirim ke LLM. Kini pertanyaan di luar topik dan kesehatan dijawab dengan kalimat tetap dari kode."],
    ["*secukupnya itu berapa?* dan permintaan resep", "Takaran tidak dijelaskan dan resep tidak lengkap",
     "Resep sebelumnya ditulis ulang oleh LLM. Kini bahan dan langkah ditampilkan dari data dengan perkiraan takaran, misalnya "
     "*secukupnya garam (perkiraan ± ½–1 sdt)*."],
    ["*tolong kasih ide lagi* dan *coba kasih 10 ide lain*", "Permintaan tidak dimengerti dan resep terlalu sedikit",
     "Chatbot awalnya hanya mengenali kalimat *ide lagi*. Kini kedua kalimat melanjutkan daftar sebelumnya, termasuk 10 resep "
     "baru bila diminta."],
    ["Jawaban sering lama", "Pengguna menunggu lama",
     "LLM sebelumnya menulis seluruh daftar. Kini daftar disusun kode dalam 0,01–0,06 detik, sedangkan jawaban LLM memiliki median "
     "4,9 detik dan pesan pertama setelah aplikasi dibuka dapat memerlukan 20–35 detik."]],
    [4.0, 3.6, 8.4], ukuran=8)
teks("Rancangan antarmuka web ditunjukkan pada {G:m_desktop} dan {G:m_lain}. Pada rancangan tersebut, daftar ide menampilkan "
     "bahan yang kurang dan tanda resep yang bisa langsung dimasak, detail resep menandai bahan yang sudah dimiliki pengguna, dan "
     "jawaban bahan pengganti mencantumkan sumbernya.")
gambar("m_desktop", "21_mockup_desktop.png", "Rancangan tampilan desktop: halaman awal, daftar ide resep, detail resep, dan "
                                             "jawaban bahan pengganti", 16)
gambar("m_lain", "22_mockup_katalog_mobile.png", "Rancangan katalog semua resep dan tampilan ponsel", 16)

# ---------------------------------------------------------------- Discussion
bab("Discussion")
teks("Hasil eksperimen menunjukkan bahwa normalisasi nama bahan memiliki pengaruh yang hampir sama besarnya dengan pemilihan "
     "metode retrieval. Kenaikan MRR sekitar 0,1 akibat normalisasi sebanding dengan selisih antara TF-IDF dan BM25. Temuan ini "
     "sejalan dengan penelitian yang menunjukkan bahwa BM25 tetap menjadi pembanding yang kuat {thakur2021}. Namun, "
     "relevansi pada data uji ditentukan dari bahan yang telah dinormalisasi, sehingga hasil ini berpotensi menguntungkan metode "
     "yang memakai kamus yang sama. Hal ini terlihat pada konfigurasi pengelompokan peran bahan yang mencapai MRR 1,000 pada data "
     "uji template, tetapi hanya memperoleh nDCG@5 0,588 pada uji dengan penilaian manusia. Oleh karena itu, kualitas retrieval "
     "sebaiknya dinilai menggunakan data yang tidak dibentuk dari aturan sistem itu sendiri.")
teks("*Embedding* multilingual-e5-small memperoleh hasil terendah pada data uji. Kemungkinan penyebabnya adalah kueri yang hanya "
     "berisi daftar bahan tidak memberikan banyak konteks kalimat, sementara model berukuran kecil yang tidak dilatih khusus "
     "pada resep kurang mampu membedakan nama bahan yang mirip. Dugaan ini belum diuji secara khusus. Meskipun demikian, pada uji "
     "dengan pertanyaan manusia *embedding* lebih tahan terhadap salah ketik dan kata seperti *sayur kol*. Model *embedding* yang "
     "lebih besar atau pengurutan ulang menggunakan LLM dapat dicoba pada penelitian selanjutnya.")
teks("Pada tahap re-rank terdapat pertukaran antara kelengkapan pemakaian bahan dan jumlah bahan tambahan. Mendahulukan resep "
     "yang memakai semua bahan pengguna membuat resep teratas membutuhkan lebih banyak bahan tambahan, yaitu 3,94 dibandingkan "
     "3,07. Pengguna yang ingin segera memasak kemungkinan lebih memilih resep yang hampir lengkap, sehingga preferensi ini perlu "
     "diukur langsung pada pengguna.")
teks("Perbandingan LLM menunjukkan bahwa model lokal berukuran kecil cenderung mengarang resep ketika permintaan tidak sesuai dengan konteks. Hal ini sejalan dengan temuan bahwa LLM belum tangguh ketika konteks tidak memuat jawaban atau berisi informasi yang tidak relevan {chen2024}. Karena itu, daftar dan isi resep disusun dari data, sedangkan LLM hanya menjelaskan resep yang dipilih. Konsekuensinya, RAG lengkap tidak berjalan pada semua jalur, karena daftar ide hanya menggunakan retrieval dan tips umum dijawab LLM tanpa retrieval. Model yang lebih patuh dapat memperluas peran LLM. Uji komentar menunjukkan bahwa Gemini memenuhi batas yang ditetapkan, tetapi penggunaan API berarti pesan pengguna dikirim ke pihak luar.")
teks("Penilaian isi jawaban LLM dan uji komentar menggunakan *LLM-as-a-judge*. Metode ini cukup sejalan dengan penilaian manusia "
     "{zheng2023}, tetapi dapat bias {wangp2024}, dan penilai juga sempat melihat nama model sehingga penilaian tidak sepenuhnya "
     "buta. Saran LLM untuk bahan pengganti yang tidak ada di daftar juga masih dapat keliru, sesuai dengan temuan bahwa "
     "ketepatan LLM pada tugas penggantian bahan masih terbatas {alj2025}. Penggunaan *knowledge graph* bahan dapat menjadi "
     "alternatif pada penelitian selanjutnya. Dibandingkan dengan penelitian rekomendasi resep sebelumnya yang umumnya "
     "berhenti pada daftar resep {teng2012; rodrigues2023} atau menggunakan data berbahasa Inggris {tsampos2025}, penelitian ini "
     "menunjukkan bahwa untuk bahasa Indonesia dengan penulisan bahan yang tidak baku, langkah sederhana berupa normalisasi nama "
     "bahan dan BM25 sudah memberikan peningkatan yang berarti.")
teks("Keterbatasan lain meliputi cakupan data yang berasal dari tahun 2018 dan berpusat pada delapan bahan utama, sehingga resep "
     "untuk bahan seperti singkong dan pisang sangat sedikit. Daftar turunan alergi juga disusun sendiri dan belum lengkap, "
     "sehingga chatbot ini tidak dapat dijadikan sumber informasi medis. Uji kepuasan baru menggunakan 6 pertanyaan dan satu "
     "penilai, dan rujukan seperti *yang kedua tadi* selalu mengacu pada daftar terbaru.")

# ---------------------------------------------------------------- Conclusion
bab("Conclusion")
teks("Penelitian ini membangun chatbot berbahasa Indonesia yang merekomendasikan resep berdasarkan bahan yang dimiliki pengguna "
     "menggunakan 14.942 resep Cookpad. Normalisasi nama bahan menaikkan ketepatan pencarian secara signifikan pada TF-IDF, BM25, "
     "dan *embedding*, dan BM25 dengan normalisasi memberikan hasil terbaik dengan MRR 0,862 dan nDCG@10 0,691. Pengurutan ulang "
     "berdasarkan *coverage* mengurangi bahan yang perlu dibeli dari 3,68 menjadi 3,07 tanpa menurunkan MRR secara signifikan.")
teks("Perbandingan tiga LLM menunjukkan bahwa gemma3:4b dan qwen2.5:7b mengarang resep pada soal jebakan, sedangkan "
     "gemini-3.5-flash-lite mematuhi aturan pada seluruh soal. Berdasarkan hasil tersebut, chatbot dibangun dengan arsitektur "
     "RAG hibrida, yaitu daftar dan isi resep disusun dari data, sedangkan LLM digunakan untuk menjelaskan resep yang dipilih "
     "dan menjawab pertanyaan pengguna. Uji kepuasan awal menempatkan chatbot pada urutan teratas dengan nDCG@5 0,588, tetapi "
     "perbedaannya belum signifikan. [[Kesimpulan akhir menunggu hasil uji akhir.]]")
teks("Penelitian selanjutnya dapat melakukan uji akhir dengan pertanyaan dan penilai dari luar kelompok, termasuk menghitung "
     "kesepakatan antarpenilai, serta melakukan penilaian manusia terhadap jawaban LLM. Selain itu, penggunaan *embedding* yang "
     "lebih besar, pengurutan ulang menggunakan LLM, perluasan data ke bahan di luar delapan kategori, dan implementasi rancangan "
     "antarmuka web juga perlu dilakukan sebelum aplikasi digunakan secara lebih luas.")

# ---------------------------------------------------------------- References
bab("References")
belum = set(CITE) - DIPAKAI
if belum:
    print(f"Tidak disitasi (tidak dicantumkan): {sorted(belum)}")


def kunci_urut(teks_ref: str) -> str:
    return re.sub(r"[^a-z]", "", teks_ref.lower().replace("í", "i").replace("é", "e"))[:40]


assert len(DIPAKAI) == 20, sorted(DIPAKAI)
for r in sorted((REF[k] for k in DIPAKAI), key=kunci_urut):
    p = dari_proto("teks", r, sit=False)
    _atur(p, gantung=Cm(1.0), sesudah=Pt(4))
print(f"Referensi: {len(DIPAKAI)} (Inggris {len(DIPAKAI) - 3})")

bab("Lampiran")
_atur(dari_proto("teks", "Lampiran 1. Sumber kode, data, dan notebook", sit=False), sesudah=Pt(2))
_atur(dari_proto("teks", "https://github.com/motmots/project-nlp", sit=False), sesudah=Pt(8))
_atur(dari_proto("teks", "Lampiran 2. Rincian data uji, soal perbandingan LLM, daftar bahan pengganti, dan hasil penilaian", sit=False),
      sesudah=Pt(2))
_atur(dari_proto("teks", "Dokumen lampiran terpisah (docs/lampiran.docx).", sit=False), sesudah=Pt(8))
doc.save(OUT)
print("Disimpan:", OUT)
