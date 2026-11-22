"""Buat halaman HTML untuk mengecek 64 pertanyaan template dengan mudah.

    python scripts/buat_html_cek_query.py

Hasil: data/eval/cek_template_query.html (buka di browser).
Isian tersimpan otomatis di browser. Setelah selesai, klik "Unduh hasil" lalu simpan file
hasil_cek_template_query.csv ke folder data/eval/. Skrip terapkan_lembar_cek.py akan membacanya.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "data" / "eval"
LEMBAR = EVAL / "lembar_cek_data_uji.xlsx"
OUT = EVAL / "cek_template_query.html"


def main() -> None:
    tq = pd.read_excel(LEMBAR, sheet_name="Template_Query")
    tr = pd.read_excel(LEMBAR, sheet_name="Template_Relevan")
    data = []
    for _, r in tq.iterrows():
        rel = tr[tr["query_id"] == r["query_id"]]
        data.append({
            "id": r["query_id"], "kategori": r["kategori"], "query": r["query"],
            "bahan": r["bahan_query"].split(" | "), "n": int(r["n_relevant"]),
            "curiga": int(r["n_resep_curiga"]),
            "tanda": "" if pd.isna(r["tanda"]) else str(r["tanda"]),
            "contoh": rel["judul"].head(6).tolist(),
        })
    html = TEMPLATE.replace("/*DATA*/[]", json.dumps(data, ensure_ascii=False))
    OUT.write_text(html, encoding="utf-8")
    print(f"Dibuat: {OUT}  ({len(data)} pertanyaan)")


TEMPLATE = r"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cek Data Uji</title>
<style>
:root{
  --bg:#f6f7f5;--card:#fff;--ink:#1e2a24;--muted:#66736b;--line:#dfe5e0;
  --accent:#2f5d46;--accent-soft:#e6efe9;--warn:#9a5b00;--warn-soft:#fff3dc;
  --ok:#2f7d4f;--ubah:#a86b00;--buang:#b3402a;
}
@media (prefers-color-scheme:dark){
  :root{--bg:#141a17;--card:#1c2420;--ink:#e8eee9;--muted:#9aa89f;--line:#2c3631;
    --accent:#7fc29b;--accent-soft:#22332a;--warn:#f0b75c;--warn-soft:#33291a;
    --ok:#6fcf97;--ubah:#f0b75c;--buang:#ef8a75;}
}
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
.btn.ghost{background:transparent;color:var(--accent);border:1px solid var(--accent)}
main{padding:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:12px;scroll-margin-top:130px}
.card.aktif{outline:2px solid var(--accent)}
.top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.qid{font-weight:700}
.kat{font-size:12px;color:var(--muted);background:var(--accent-soft);padding:2px 8px;border-radius:99px}
.status{margin-left:auto;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.04em}
.q{font-size:18px;margin:8px 0 10px}
.meta{font-size:13px;color:var(--muted)}
.meta b{color:var(--ink);font-weight:600}
.tag{display:inline-block;background:var(--accent-soft);color:var(--ink);border-radius:6px;padding:1px 7px;margin:2px 4px 2px 0;font-size:13px}
.tanda{margin-top:10px;background:var(--warn-soft);color:var(--warn);border-radius:8px;padding:8px 10px;font-size:13px}
details{margin-top:8px;font-size:13px;color:var(--muted)}
details ul{margin:6px 0 0;padding-left:18px}
.pilih{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.pilih button{flex:1;min-width:90px;border:1.5px solid var(--line);background:transparent;color:var(--ink);border-radius:8px;padding:9px;font:inherit;font-weight:600;cursor:pointer}
.pilih button kbd{font:11px ui-monospace,monospace;color:var(--muted);margin-left:6px}
.pilih button[data-v=ok][aria-pressed=true]{background:var(--ok);border-color:var(--ok);color:var(--card)}
.pilih button[data-v=ubah][aria-pressed=true]{background:var(--ubah);border-color:var(--ubah);color:var(--card)}
.pilih button[data-v=buang][aria-pressed=true]{background:var(--buang);border-color:var(--buang);color:var(--card)}
.pilih button[aria-pressed=true] kbd{color:inherit}
label{display:block;font-size:13px;color:var(--muted);margin-top:10px}
input[type=text]{width:100%;margin-top:4px;padding:8px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:inherit}
.hint{font-size:12px;color:var(--muted);margin-top:4px}
.err{color:var(--buang)}
.bantuan{font-size:13px;color:var(--muted);background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:12px}
.bantuan kbd{font:12px ui-monospace,monospace;border:1px solid var(--line);border-radius:4px;padding:0 5px}
.kosong{text-align:center;color:var(--muted);padding:40px}
</style>
</head>
<body>
<header><div class="wrap">
  <h1>Cek pertanyaan data uji (template)</h1>
  <div class="bar"><i id="bar"></i></div>
  <div class="row">
    <span class="stat" id="stat"></span>
    <button class="chip" data-f="semua" aria-pressed="true">Semua</button>
    <button class="chip" data-f="tanda" aria-pressed="false">Bertanda</button>
    <button class="chip" data-f="belum" aria-pressed="false">Belum diisi</button>
    <button class="btn" id="unduh">Unduh hasil</button>
  </div>
</div></header>
<main><div class="wrap">
  <div class="bantuan">
    Untuk setiap pertanyaan, tanyakan: <b>apakah wajar ditulis orang yang sedang bingung mau masak apa?</b>
    Pilih <b>OK</b> kalau wajar, <b>Ubah</b> kalau idenya benar tapi kalimatnya aneh (bahan yang disebut harus tetap sama),
    <b>Buang</b> kalau kombinasi bahannya tidak masuk akal.<br>
    Pintasan: <kbd>1</kbd> OK · <kbd>2</kbd> Ubah · <kbd>3</kbd> Buang · <kbd>J</kbd>/<kbd>K</kbd> berikut/sebelumnya.
    Isian tersimpan otomatis di browser ini. Setelah selesai, klik <b>Unduh hasil</b> dan simpan
    <code>hasil_cek_template_query.csv</code> ke folder <code>data/eval/</code>.
  </div>
  <div id="list"></div>
</div></main>
<script>
const DATA = /*DATA*/[];
const KUNCI = "cek_template_query_v1";
let isi = {};
try { isi = JSON.parse(localStorage.getItem(KUNCI) || "{}"); } catch (e) { isi = {}; }
let filter = "semua", aktif = 0;

function simpan(){ try { localStorage.setItem(KUNCI, JSON.stringify(isi)); } catch (e) {} }
function esc(s){ return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
function lengkap(d){
  const v = isi[d.id] || {};
  if (!v.k) return false;
  if (v.k === "ubah" && !(v.baru || "").trim()) return false;
  return true;
}
function tampil(){ return DATA.filter(d => filter === "semua" || (filter === "tanda" ? d.tanda : !lengkap(d))); }

function render(){
  const list = document.getElementById("list");
  const rows = tampil();
  if (!rows.length){ list.innerHTML = '<div class="kosong">Tidak ada pertanyaan di filter ini.</div>'; updateStat(); return; }
  list.innerHTML = rows.map((d, i) => {
    const v = isi[d.id] || {};
    const warna = {ok:"var(--ok)", ubah:"var(--ubah)", buang:"var(--buang)"}[v.k] || "var(--muted)";
    const label = v.k ? (v.k === "ubah" && !(v.baru||"").trim() ? "ubah · kalimat baru kosong" : v.k) : "belum";
    return `<section class="card ${i===aktif?"aktif":""}" data-id="${d.id}" data-i="${i}">
      <div class="top"><span class="qid">${d.id}</span><span class="kat">${esc(d.kategori)}</span>
        <span class="status" style="color:${warna}">${esc(label)}</span></div>
      <div class="q">“${esc(d.query)}”</div>
      <div class="meta">Bahan: ${d.bahan.map(b => `<span class="tag">${esc(b)}</span>`).join("")}</div>
      <div class="meta">${d.n} resep relevan${d.curiga ? ` · <b>${d.curiga}</b> resep mencurigakan (dicek di sheet Template_Relevan)` : ""}</div>
      ${d.tanda ? `<div class="tanda">⚠ ${esc(d.tanda)}</div>` : ""}
      <details><summary>Contoh resep yang dianggap jawaban</summary><ul>${d.contoh.map(c => `<li>${esc(c)}</li>`).join("")}</ul></details>
      <div class="pilih">
        ${["ok","ubah","buang"].map((k,j) => `<button data-v="${k}" aria-pressed="${v.k===k}">${k==="ok"?"OK":k==="ubah"?"Ubah":"Buang"}<kbd>${j+1}</kbd></button>`).join("")}
      </div>
      <div ${v.k==="ubah"?"":"hidden"}>
        <label>Kalimat baru (bahan tetap: ${esc(d.bahan.join(", "))})
          <input type="text" data-f="baru" value="${esc(v.baru||"")}" placeholder="tulis ulang kalimatnya"></label>
        <div class="hint ${v.k==="ubah" && !(v.baru||"").trim() ? "err" : ""}">${v.k==="ubah" && !(v.baru||"").trim() ? "Kalimat baru wajib diisi kalau memilih Ubah." : ""}</div>
      </div>
      <label>Catatan (opsional)<input type="text" data-f="catatan" value="${esc(v.catatan||"")}"></label>
    </section>`;
  }).join("");
  updateStat();
}

function updateStat(){
  const n = DATA.filter(lengkap).length;
  const c = {ok:0, ubah:0, buang:0};
  DATA.forEach(d => { const k = (isi[d.id]||{}).k; if (k && lengkap(d)) c[k]++; });
  document.getElementById("bar").style.width = (100 * n / DATA.length) + "%";
  document.getElementById("stat").textContent = `${n} / ${DATA.length} selesai · ok ${c.ok} · ubah ${c.ubah} · buang ${c.buang}`;
}

function setPilihan(id, k){
  isi[id] = Object.assign({}, isi[id], {k});
  simpan();
  const pos = aktif;
  render();
  if (k !== "ubah") geser(1, pos);
  else { const inp = document.querySelector(`.card[data-id="${id}"] input[data-f=baru]`); if (inp) inp.focus(); }
}

function geser(arah, dari = aktif){
  const n = tampil().length;
  if (!n) return;
  aktif = Math.max(0, Math.min(n - 1, dari + arah));
  document.querySelectorAll(".card").forEach(c => c.classList.toggle("aktif", +c.dataset.i === aktif));
  const el = document.querySelector(`.card[data-i="${aktif}"]`);
  if (el) el.scrollIntoView({behavior:"smooth", block:"start"});
}

document.getElementById("list").addEventListener("click", e => {
  const card = e.target.closest(".card"); if (!card) return;
  aktif = +card.dataset.i;
  const b = e.target.closest(".pilih button");
  if (b) setPilihan(card.dataset.id, b.dataset.v);
  else document.querySelectorAll(".card").forEach(c => c.classList.toggle("aktif", +c.dataset.i === aktif));
});
document.getElementById("list").addEventListener("input", e => {
  const card = e.target.closest(".card"); const f = e.target.dataset.f;
  if (!card || !f) return;
  isi[card.dataset.id] = Object.assign({}, isi[card.dataset.id], {[f]: e.target.value});
  simpan(); updateStat();
  if (f === "baru"){
    const st = card.querySelector(".status"), hint = card.querySelector(".hint");
    const kosong = !e.target.value.trim();
    st.textContent = kosong ? "ubah · kalimat baru kosong" : "ubah";
    hint.textContent = kosong ? "Kalimat baru wajib diisi kalau memilih Ubah." : "";
    hint.classList.toggle("err", kosong);
  }
});
document.querySelectorAll(".chip").forEach(ch => ch.addEventListener("click", () => {
  filter = ch.dataset.f; aktif = 0;
  document.querySelectorAll(".chip").forEach(x => x.setAttribute("aria-pressed", x === ch));
  render(); window.scrollTo({top:0});
}));
document.addEventListener("keydown", e => {
  if (e.target.tagName === "INPUT") { if (e.key === "Enter" || e.key === "Escape") { e.target.blur(); geser(1); } return; }
  const rows = tampil(); const d = rows[aktif]; if (!d) return;
  if (e.key === "1") setPilihan(d.id, "ok");
  else if (e.key === "2") setPilihan(d.id, "ubah");
  else if (e.key === "3") setPilihan(d.id, "buang");
  else if (e.key === "j" || e.key === "ArrowDown") { e.preventDefault(); geser(1); }
  else if (e.key === "k" || e.key === "ArrowUp") { e.preventDefault(); geser(-1); }
});
document.getElementById("unduh").addEventListener("click", () => {
  const belum = DATA.filter(d => !lengkap(d)).length;
  if (belum && !confirm(`${belum} pertanyaan belum lengkap. Tetap unduh? (yang belum lengkap tetap ditandai belum dicek)`)) return;
  const q = s => '"' + String(s || "").replace(/"/g, '""') + '"';
  const baris = ["query_id,keputusan,query_baru,catatan"].concat(DATA.map(d => {
    const v = isi[d.id] || {};
    return [d.id, v.k || "", v.baru || "", v.catatan || ""].map(q).join(",");
  }));
  const blob = new Blob(["﻿" + baris.join("\n")], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "hasil_cek_template_query.csv"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
