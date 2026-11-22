"""Buat halaman HTML untuk memutuskan resep relevan yang BERTANDA di sheet Template_Relevan.

    python scripts/buat_html_cek_relevan.py

Hasil: data/eval/cek_template_relevan.html. Setelah selesai, klik "Unduh hasil" dan simpan
hasil_cek_template_relevan.csv ke folder data/eval/. Skrip terapkan_lembar_cek.py akan membacanya.
Pertanyaan yang sudah diputuskan "buang" di hasil_cek_template_query.csv tidak ditampilkan.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "data" / "eval"
LEMBAR = EVAL / "lembar_cek_data_uji.xlsx"
OUT = EVAL / "cek_template_relevan.html"


def main() -> None:
    tq = pd.read_excel(LEMBAR, sheet_name="Template_Query").set_index("query_id")
    tr = pd.read_excel(LEMBAR, sheet_name="Template_Relevan")
    resep = pd.read_csv(ROOT / "data" / "processed" / "recipes.csv").set_index("id")

    buang, query_baru = set(), {}
    hasil_q = EVAL / "hasil_cek_template_query.csv"
    if hasil_q.exists():
        h = pd.read_csv(hasil_q, dtype=str, encoding="utf-8-sig").fillna("")
        buang = set(h.loc[h["keputusan"] == "buang", "query_id"])
        query_baru = {r.query_id: r.query_baru for r in h.itertuples() if r.keputusan == "ubah" and r.query_baru}

    saran = {}
    p_saran = EVAL / "saran_relevan.csv"
    if p_saran.exists():
        sr = pd.read_csv(p_saran, encoding="utf-8-sig")
        saran = {(r.query_id, int(r.id_resep)): (r.saran, r.alasan) for r in sr.itertuples()}

    rows = tr[tr["tanda"].notna() & ~tr["query_id"].isin(buang)]
    data = []
    for r in rows.itertuples():
        rid = int(r.id_resep)
        data.append({
            "key": f"{r.query_id}:{rid}", "qid": r.query_id,
            "query": query_baru.get(r.query_id, r.query),
            "bahan_q": tq.at[r.query_id, "bahan_query"].split(" | "),
            "id": rid, "judul": r.judul, "tanda": r.tanda,
            "bahan": resep.at[rid, "bahan"].split(" | "),
            "langkah": resep.at[rid, "langkah"].split(" | "),
            "saran": saran.get((r.query_id, rid), ("", ""))[0],
            "alasan": saran.get((r.query_id, rid), ("", ""))[1],
        })
    OUT.write_text(TEMPLATE.replace("/*DATA*/[]", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
    print(f"Dibuat: {OUT}  ({len(data)} resep bertanda, {len(buang)} pertanyaan dibuang dilewati)")


TEMPLATE = r"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cek Resep Relevan</title>
<style>
:root{--bg:#f6f7f5;--card:#fff;--ink:#1e2a24;--muted:#66736b;--line:#dfe5e0;--accent:#2f5d46;--accent-soft:#e6efe9;
  --warn:#9a5b00;--warn-soft:#fff3dc;--ya:#2f7d4f;--tidak:#b3402a;--hl:#fff1a8;}
@media (prefers-color-scheme:dark){:root{--bg:#141a17;--card:#1c2420;--ink:#e8eee9;--muted:#9aa89f;--line:#2c3631;
  --accent:#7fc29b;--accent-soft:#22332a;--warn:#f0b75c;--warn-soft:#33291a;--ya:#6fcf97;--tidak:#ef8a75;--hl:#5a4d12;}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:14px 16px}
.wrap{max-width:880px;margin:0 auto}
h1{font-size:18px;margin:0 0 8px}
.bar{height:8px;border-radius:99px;background:var(--line);overflow:hidden}
.bar>i{display:block;height:100%;background:var(--accent);width:0;transition:width .2s}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
.stat{color:var(--muted);font-size:13px;margin-right:auto}
.chip{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:99px;padding:5px 12px;font:inherit;font-size:13px;cursor:pointer}
.chip[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--card)}
.btn{border:0;border-radius:8px;padding:8px 14px;font:inherit;font-weight:600;cursor:pointer;background:var(--accent);color:var(--card)}
main{padding:16px}
.bantuan{font-size:13px;color:var(--muted);background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:12px}
.bantuan kbd{font:12px ui-monospace,monospace;border:1px solid var(--line);border-radius:4px;padding:0 5px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:12px;scroll-margin-top:130px}
.card.aktif{outline:2px solid var(--accent)}
.top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.status{margin-left:auto;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.04em}
.q{font-size:15px;margin:4px 0 2px}
.tag{display:inline-block;background:var(--accent-soft);border-radius:6px;padding:1px 7px;margin:2px 4px 2px 0;font-size:13px}
.judul{font-size:19px;font-weight:700;margin:12px 0 4px}
.tanda{background:var(--warn-soft);color:var(--warn);border-radius:8px;padding:6px 10px;font-size:13px;margin:6px 0 10px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:640px){.cols{grid-template-columns:1fr}}
.cols h3{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);margin:0 0 4px}
.cols ul,.cols ol{margin:0;padding-left:18px;font-size:13px}
.cols li{margin:1px 0}
mark{background:var(--hl);color:inherit;border-radius:3px;padding:0 2px}
li.sub{list-style:none;margin-left:-18px;font-weight:600;color:var(--muted)}
.pilih{display:flex;gap:8px;margin-top:14px}
.pilih button{flex:1;border:1.5px solid var(--line);background:transparent;color:var(--ink);border-radius:8px;padding:10px;font:inherit;font-weight:600;cursor:pointer}
.pilih button kbd{font:11px ui-monospace,monospace;color:var(--muted);margin-left:6px}
.pilih button[data-v=ya][aria-pressed=true]{background:var(--ya);border-color:var(--ya);color:var(--card)}
.pilih button[data-v=tidak][aria-pressed=true]{background:var(--tidak);border-color:var(--tidak);color:var(--card)}
.pilih button[aria-pressed=true] kbd{color:inherit}
.kosong{text-align:center;color:var(--muted);padding:40px}
.opsi{background:transparent;color:var(--tidak);font-weight:700;text-decoration:underline wavy;}
.saran{margin:8px 0 10px;border:1px dashed var(--line);border-radius:8px;padding:8px 10px;font-size:13px}
.saran b.ya{color:var(--ya)} .saran b.tidak{color:var(--tidak)} .saran b.ragu{color:var(--warn)}
</style>
</head>
<body>
<header><div class="wrap">
  <h1>Cek resep relevan yang bertanda</h1>
  <div class="bar"><i id="bar"></i></div>
  <div class="row">
    <span class="stat" id="stat"></span>
    <button class="chip" data-f="semua" aria-pressed="true">Semua</button>
    <button class="chip" data-f="ragu" aria-pressed="false">Ragu</button>
    <button class="chip" data-f="beda" aria-pressed="false">Beda dari saran</button>
    <button class="chip" data-f="belum" aria-pressed="false">Belum diisi</button>
    <button class="btn" id="unduh">Unduh hasil</button>
  </div>
</div></header>
<main><div class="wrap">
  <div class="bantuan">
    Setiap kartu berisi satu resep yang dianggap jawaban untuk sebuah pertanyaan, tetapi salah satu bahannya
    hanya muncul sebagai <b>pelengkap, taburan, atau sambal</b>. Tanyakan:
    <b>kalau aku punya bahan-bahan di pertanyaan itu, apakah resep ini jawaban yang masuk akal?</b>
    Bahan yang dicari ditandai <mark>kuning</mark>, kata seperti <span class="opsi">opsional</span> / <span class="opsi">bila suka</span> / <span class="opsi">taburan</span> diberi garis merah.
    Setiap kartu punya <b>saran Claude</b> sebagai bantuan; filter <b>Ragu</b> berisi kasus yang perlu kamu putuskan sendiri, dan <b>Beda dari saran</b> menampilkan pilihanmu yang berbeda dari saran.<br>
    Pintasan: <kbd>Y</kbd> atau <kbd>1</kbd> = Ya · <kbd>T</kbd> atau <kbd>2</kbd> = Tidak · <kbd>J</kbd>/<kbd>K</kbd> berikut/sebelumnya.
    Isian tersimpan otomatis. Setelah selesai, klik <b>Unduh hasil</b> dan simpan
    <code>hasil_cek_template_relevan.csv</code> ke folder <code>data/eval/</code>.
  </div>
  <div id="list"></div>
</div></main>
<script>
const DATA = /*DATA*/[];
const KUNCI = "cek_template_relevan_v1";
let isi = {};
try { isi = JSON.parse(localStorage.getItem(KUNCI) || "{}"); } catch (e) { isi = {}; }
let filter = "semua", aktif = 0;
function simpan(){ try { localStorage.setItem(KUNCI, JSON.stringify(isi)); } catch (e) {} }
function esc(s){ return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
function tampil(){ return DATA.filter(d => filter === "semua" || (filter === "ragu" ? d.saran === "ragu"
  : filter === "beda" ? (isi[d.key] && d.saran !== "ragu" && d.saran && isi[d.key] !== d.saran) : !isi[d.key])); }
const OPSI = /(opsional|optional|bila suka|jika suka|kalau suka|bisa skip|di ?skip|untuk taburan|taburan|taburi|tabur|hiasan|hiasi|topping|bila ingin|sesuai selera|atau daun|\/ ?pasir|\/ ?lontong)/gi;
function opsi(html){ return html.replace(OPSI, '<span class="opsi">$1</span>'); }

function sorot(teks, bahan){
  let s = esc(teks);
  const kata = new Set();
  bahan.forEach(b => { kata.add(b); b.split(" ").forEach(w => { if (w.length > 3) kata.add(w); }); });
  // varian umum supaya ejaan berbeda tetap tersorot
  const alias = {"cabai":"cabe","telur":"telor","kecap manis":"kecap","tepung tapioka":"kanji","gula merah":"gula jawa","tauge":"toge","pete":"petai","ikan teri":"teri","kemangi":"basil","bawang bombay":"bombai"};
  bahan.forEach(b => { if (alias[b]) kata.add(alias[b]); b.split(" ").forEach(w => { if (alias[w]) kata.add(alias[w]); }); });
  [...kata].sort((a,b) => b.length - a.length).forEach(k => {
    s = s.replace(new RegExp("(" + k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi"), "<mark>$1</mark>");
  });
  return s;
}
function subjudul(t){ return /:\s*$/.test(t.trim()); }

function render(){
  const rows = tampil(), list = document.getElementById("list");
  if (!rows.length){ list.innerHTML = '<div class="kosong">Semua sudah diisi. Klik Unduh hasil.</div>'; stat(); return; }
  list.innerHTML = rows.map((d, i) => {
    const v = isi[d.key];
    const warna = v === "ya" ? "var(--ya)" : v === "tidak" ? "var(--tidak)" : "var(--muted)";
    return `<section class="card ${i===aktif?"aktif":""}" data-key="${d.key}" data-i="${i}">
      <div class="top"><span>${d.qid} · resep #${d.id}</span><span class="status" style="color:${warna}">${v || "belum"}</span></div>
      <div class="q">Pertanyaan: “${esc(d.query)}”</div>
      <div>${d.bahan_q.map(b => `<span class="tag">${esc(b)}</span>`).join("")}</div>
      <div class="judul">${esc(d.judul)}</div>
      <div class="tanda">⚠ ${esc(d.tanda)}</div>
      ${d.saran ? `<div class="saran">Saran Claude: <b class="${d.saran}">${d.saran.toUpperCase()}</b> · ${esc(d.alasan)}</div>` : ""}
      <div class="cols">
        <div><h3>Bahan</h3><ul>${d.bahan.map(b => subjudul(b) ? `<li class="sub">${esc(b)}</li>` : `<li>${opsi(sorot(b, d.bahan_q))}</li>`).join("")}</ul></div>
        <div><h3>Langkah (lengkap)</h3><ol>${d.langkah.map(l => `<li>${opsi(sorot(l, d.bahan_q))}</li>`).join("")}</ol></div>
      </div>
      <div class="pilih">
        <button data-v="ya" aria-pressed="${v==="ya"}">Ya, relevan<kbd>Y</kbd></button>
        <button data-v="tidak" aria-pressed="${v==="tidak"}">Tidak relevan<kbd>T</kbd></button>
      </div>
    </section>`;
  }).join("");
  stat();
}
function stat(){
  const n = DATA.filter(d => isi[d.key]).length;
  const ya = DATA.filter(d => isi[d.key] === "ya").length;
  document.getElementById("bar").style.width = (100 * n / Math.max(DATA.length,1)) + "%";
  document.getElementById("stat").textContent = `${n} / ${DATA.length} selesai · ya ${ya} · tidak ${n - ya}`;
}
function pilih(key, v){
  isi[key] = v; simpan();
  const pos = aktif;
  if (filter === "belum"){ render(); geser(0, Math.min(pos, tampil().length - 1)); }
  else { render(); geser(1, pos); }
}
function geser(arah, dari = aktif){
  const n = tampil().length; if (!n) return;
  aktif = Math.max(0, Math.min(n - 1, dari + arah));
  document.querySelectorAll(".card").forEach(c => c.classList.toggle("aktif", +c.dataset.i === aktif));
  const el = document.querySelector(`.card[data-i="${aktif}"]`);
  if (el) el.scrollIntoView({behavior:"smooth", block:"start"});
}
document.getElementById("list").addEventListener("click", e => {
  const card = e.target.closest(".card"); if (!card) return;
  aktif = +card.dataset.i;
  const b = e.target.closest(".pilih button");
  if (b) pilih(card.dataset.key, b.dataset.v);
  else document.querySelectorAll(".card").forEach(c => c.classList.toggle("aktif", +c.dataset.i === aktif));
});
document.querySelectorAll(".chip").forEach(ch => ch.addEventListener("click", () => {
  filter = ch.dataset.f; aktif = 0;
  document.querySelectorAll(".chip").forEach(x => x.setAttribute("aria-pressed", x === ch));
  render(); window.scrollTo({top:0});
}));
document.addEventListener("keydown", e => {
  const d = tampil()[aktif]; if (!d) return;
  const k = e.key.toLowerCase();
  if (k === "y" || k === "1") pilih(d.key, "ya");
  else if (k === "t" || k === "2") pilih(d.key, "tidak");
  else if (k === "j" || k === "arrowdown") { e.preventDefault(); geser(1); }
  else if (k === "k" || k === "arrowup") { e.preventDefault(); geser(-1); }
});
document.getElementById("unduh").addEventListener("click", () => {
  const belum = DATA.filter(d => !isi[d.key]).length;
  if (belum && !confirm(`${belum} resep belum diputuskan. Tetap unduh?`)) return;
  const baris = ["query_id,id_resep,relevan"].concat(DATA.map(d => `${d.qid},${d.id},${isi[d.key] || ""}`));
  const blob = new Blob(["﻿" + baris.join("\n")], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "hasil_cek_template_relevan.csv"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
