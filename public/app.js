// Resepin — frontend tanpa build. Server tidak menyimpan percakapan: status sesi disimpan di localStorage.
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const md = s => DOMPurify.sanitize(marked.parse(s || "", { breaks: false }));
const simpanLS = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const bacaLS = (k, b) => { try { return JSON.parse(localStorage.getItem(k)) ?? b; } catch { return b; } };

const WARNA = { Ayam: ["#F2E3CF", "#8E5A1E"], Sapi: ["#EED8D2", "#8B3A2F"], Kambing: ["#E8DECF", "#6B4A2F"], Ikan: ["#DCE6E4", "#2F5D5A"],
  "Udang & seafood": ["#F4DDD4", "#A2502F"], Telur: ["#F4EACB", "#8B6B10"], Tahu: ["#EEE8DA", "#6B5A3F"], Tempe: ["#E6DFCC", "#5A5A2A"] };
const kat1 = k => (k || "").split(";")[0].trim();
const warna = k => (WARNA[kat1(k)] || ["#EEE8DA", "#6B5A3F"])[0];
const huruf = r => (kat1(r.kategori) || r.judul || "?").charAt(0).toUpperCase();
const IK = {
  cek: '<svg viewBox="0 0 24 24"><path d="M5 12l5 5 9-10"/></svg>',
  troli: '<svg viewBox="0 0 24 24"><path d="M3 4h2l2 11h11l2-8H6"/><circle cx="9" cy="19" r="1"/><circle cx="17" cy="19" r="1"/></svg>',
  kanan: '<svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>',
  hati: '<svg viewBox="0 0 24 24"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>',
  kirim: '<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  cari: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6"/><path d="M20 20l-4-4"/></svg>',
  logo: '<svg viewBox="0 0 24 24"><path d="M4 13h16a8 8 0 0 1-16 0zM12 3c1.8 1.8 1.8 4.7 0 6.5-1.8-1.8-1.8-4.7 0-6.5z"/></svg>',
};

let INFO = { jumlah_resep: 14942, kategori: {}, llm_aktif: false, llm: "" };
let sesi = bacaLS("ad_sesi", {});
let pesan = bacaLS("ad_pesan", []);
let cid = bacaLS("ad_cid", null) || Date.now();     // id percakapan yang sedang dibuka
let riwayat = bacaLS("ad_riwayat", []);              // percakapan lama, terbaru dulu, maks. 20 (hanya di browser ini)
let tersimpan = bacaLS("ad_simpan", {});
let sibuk = false;

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json();
}

// ---------------------------------------------------------------- sidebar
const LABEL_PREF = p => [p?.mudah && "yang simpel", p?.terbatas && "hanya bahan ini", p?.suka_pedas && "suka pedas",
  p?.pedas_maks === 0 && "tidak pedas", p?.pedas_maks > 0 && "tidak terlalu pedas", ...(p?.tanpa_alat || []).map(a => "tanpa " + a)].filter(Boolean);

function renderSidebar() {
  const bahan = sesi.bahan || [], hindar = [...new Set([...(sesi.dihindari || []), ...(sesi.alergi || [])])], pref = LABEL_PREF(sesi.pref);
  const chip = (xs, s) => `<div class="chips">${xs.map(x => `<span class="chip-gelap">${s ? `<s>${esc(x)}</s>` : esc(x)}</span>`).join("")}</div>`;
  $("#side-state").innerHTML = `<div class="label">Bahan yang kamu punya</div>` +
    (bahan.length ? chip(bahan) : `<p>Belum ada. Sebutkan bahan di kolom chat, nanti tercatat di sini.</p>`) +
    (hindar.length ? `<div class="label">Dihindari</div>${chip(hindar, true)}` : "") +
    `<div class="label">Preferensi</div>` + (pref.length ? chip(pref) : `<p>Contoh: tidak pedas, tanpa oven, alergi udang.</p>`) +
    (riwayat.length ? `<div class="label">Riwayat</div><div class="riwayat">${riwayat.slice(0, 8).map(itemRiwayat).join("")}</div>` : "");
  $("#nav-simpan").textContent = Object.keys(tersimpan).length || "";
  $("#nav-jumlah").textContent = INFO.jumlah_resep.toLocaleString("id-ID");
}

function renderLLM() {
  const t = INFO.llm_aktif ? `LLM siap · ${INFO.llm}` : "LLM tidak aktif · daftar resep tetap jalan";
  $("#llm-status").innerHTML = `<i></i>${esc(t)}`;
  $("#llm-status").classList.toggle("siap", INFO.llm_aktif);
  $("#llm-mobile").textContent = INFO.llm_aktif ? "● LLM siap" : "LLM tidak aktif";
}

// ---------------------------------------------------------------- chat
const DISCLAIMER = `Demo akademik UAS NLP Kelompok C. Pesanmu dikirim ke Gemini (Google) untuk menyusun jawaban. Bukan sumber informasi medis — periksa sendiri bahan resep bila punya alergi.`;

function kartuHTML(m) {
  if (!m.kartu?.length) return "";
  let html = m.judul_daftar ? `<div class="kelompok">${esc(m.judul_daftar)}</div>` : "", grup = null;
  const baris = k => {
    const status = !Array.isArray(k.kurang) ? "" : k.kurang.length
      ? `<span class="status kurang">${IK.troli}Kurang: ${esc(k.kurang.slice(0, 3).join(", "))}${k.kurang.length > 3 ? ` +${k.kurang.length - 3}` : ""}</span>`
      : `<span class="status siap">${IK.cek}Bisa langsung dimasak</span>`;
    return `<div class="baris"><div class="ikon-kat" style="background:${warna(k.kategori)}">${huruf(k)}</div>
      <div class="tengah"><div class="judul">${k.nomor ? k.nomor + ". " : ""}${esc(k.judul)}<code>#${k.id}</code></div>
      <div class="meta">${esc([k.kesulitan, k.metode, k.n_bahan + " bahan"].filter(Boolean).join(" · "))}</div></div>
      ${status}<button class="buka" data-nomor="${k.nomor || ""}" data-id="${k.id}">Buka${IK.kanan}</button></div>`;
  };
  const kelompok = m.kartu.some(k => k.kelompok_judul);
  let isi = [];
  for (const k of m.kartu) {
    if (kelompok && k.kelompok_judul !== grup) {
      if (isi.length) html += `<div class="daftar">${isi.join("")}</div>`;
      isi = []; grup = k.kelompok_judul;
      html += `<div class="kelompok">${esc(grup)}</div>`;
    }
    isi.push(baris(k));
  }
  html += `<div class="daftar" style="${kelompok || m.judul_daftar ? "" : "margin-top:12px"}">${isi.join("")}</div>`;
  return html + `<div class="catatan">Ketik nomornya untuk membuka resep, atau "ide lagi" untuk pilihan lain.</div>`;
}

function pesanHTML(m) {
  if (m.dari === "user") return `<div class="msg-user">${esc(m.teks)}</div>`;
  const teks = m.teks.replace(/_Ketik nomornya[^_]*_/, "");  // diganti catatan di bawah kartu
  return `<div class="msg-bot"><span class="logo">${IK.logo}</span><div class="bubble"><div class="md">${md(teks)}</div>${kartuHTML(m)}</div></div>`;
}

function saranChat() {
  const akhir = [...pesan].reverse().find(m => m.dari === "bot");
  if (!akhir) return [];
  if (akhir.kartu?.length) return ["Resep nomor 1", "Ide lagi", "Yang tidak pedas", "Lihat semua resep"];
  if (akhir.resep_dibuka) return ["Bahan bisa diganti apa?", "Bisa tanpa cabai?", "Ide lagi"];
  return ["Aku punya telur dan tempe", "Mau masak ayam goreng mentega"];
}

function viewChat() {
  setNav("chat");
  const main = $("#main");
  const bahanMobile = [...(sesi.bahan || []).map(b => `<span class="pil">${esc(b)}</span>`),
    ...(sesi.dihindari || []).map(b => `<span class="pil"><s>${esc(b)}</s></span>`)].join("");
  if (!pesan.length) {
    main.innerHTML = `<div class="chat"><div class="beranda">
      <span class="logo">${IK.logo}</span><h2>Masak apa hari ini?</h2>
      <p>Ceritakan bahan yang ada di dapurmu, bahan yang mau dihindari, atau masakan yang ingin dibuat. Aku carikan resep yang paling cocok beserta bahan yang masih kurang.</p>
      <div class="contoh">
        ${[["Dari bahan", "aku punya ayam, kentang, sama wortel", '<path d="M12 4v4M12 16v4M4 12h4M16 12h4M6.5 6.5l2.5 2.5M15 15l2.5 2.5M6.5 17.5L9 15M15 9l2.5-2.5"/>'],
          ["Dengan preferensi", "punya udang dan jagung, jangan pedes ya", '<path d="M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-3 2-5 3-6 0 2 1 3 2 3 0-3 0-5 1-7z"/>'],
          ["Alergi", "aku alergi udang, punya tahu dan sawi", '<path d="M12 3l7 3v6c0 4-3 7-7 9-4-2-7-5-7-9V6z"/>'],
          ["Nama masakan", "mau masak ayam goreng mentega", '<path d="M4 11h16a8 8 0 0 1-16 0z"/>']]
          .map(([j, t, p]) => `<button data-kirim="${esc(t)}"><span class="ik"><svg viewBox="0 0 24 24">${p}</svg></span><span><small>${j}</small>${esc(t)}</span></button>`).join("")}
      </div>
      <div class="angka"><div><b>${INFO.jumlah_resep.toLocaleString("id-ID")}</b><small>resep Cookpad</small></div>
        <div><b>8</b><small>kategori</small></div><div><b>116</b><small>bahan baku dikenali</small></div></div>
      ${riwayat.length ? `<div class="riwayat-beranda"><div class="kelompok">Percakapan sebelumnya</div><div class="riwayat">${riwayat.slice(0, 5).map(itemRiwayat).join("")}</div></div>` : ""}
    </div>${komposer("Tulis bahan yang kamu punya…")}</div>`;
  } else {
    main.innerHTML = `<div class="topbar"><h1>Tanya Asisten</h1><p>Bumbu pokok (garam, gula, minyak, bawang) dianggap selalu ada</p></div>
      <div class="chat">${bahanMobile ? `<div class="mobile-chips">${bahanMobile}</div>` : ""}
      <div class="pesan-list" id="pesan-list">${pesan.map(pesanHTML).join("")}</div>${komposer("Tulis pesan…", saranChat())}</div>`;
  }
  pasangKomposer();
  window.scrollTo(0, document.body.scrollHeight);
}

function komposer(ph, saran = []) {
  return `<div class="komposer">${saran.length ? `<div class="saran">${saran.map(s => `<button class="pil" data-kirim="${esc(s)}">${esc(s)}</button>`).join("")}</div>` : ""}
    <form class="input" id="form"><input id="masukan" autocomplete="off" maxlength="500" placeholder="${ph}" aria-label="Pesan">
    <button class="kirim" ${sibuk ? "disabled" : ""} aria-label="Kirim">${IK.kirim}</button></form>
    <p class="kecil">${DISCLAIMER}</p></div>`;
}

function pasangKomposer() {
  $("#form").onsubmit = e => { e.preventDefault(); kirim($("#masukan").value); };
  if (matchMedia("(min-width: 861px)").matches) $("#masukan").focus();
}

async function kirim(teks) {
  teks = (teks || "").trim();
  if (!teks || sibuk) return;
  if (teks === "Lihat semua resep") { location.hash = "#/resep"; return; }
  sibuk = true;
  pesan.push({ dari: "user", teks });
  if (location.hash.replace(/^#\/?/, "") !== "") location.hash = "#/"; else viewChat();
  const list = $("#pesan-list");
  list?.insertAdjacentHTML("beforeend", `<div class="msg-bot" id="tunggu"><span class="logo">${IK.logo}</span><div class="mengetik"><span></span><span></span><span></span></div></div>`);
  window.scrollTo(0, document.body.scrollHeight);
  try {
    const r = await api("/api/chat", { pesan: teks, sesi });
    sesi = r.sesi;
    pesan.push({ dari: "bot", teks: r.teks, kartu: r.kartu, judul_daftar: r.judul_daftar, mode: r.mode, resep_dibuka: r.resep_dibuka });
  } catch (e) {
    pesan.push({ dari: "bot", teks: "Maaf, server sedang tidak bisa dihubungi. Coba lagi sebentar lagi." });
  }
  sibuk = false;
  simpanLS("ad_sesi", sesi); simpanLS("ad_pesan", pesan.slice(-40)); simpanRiwayat();
  renderSidebar(); if (route().nama === "chat") viewChat();
}

const waktu = w => new Date(w).toLocaleString("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const itemRiwayat = r => `<div class="riwayat-item ${r.id === cid ? "aktif" : ""}"><button data-riwayat="${r.id}"><span>${esc(r.judul)}</span><small>${waktu(r.waktu)}</small></button>
  <button class="hapus" data-hapus-riwayat="${r.id}" aria-label="Hapus percakapan ini">×</button></div>`;

function simpanRiwayat() {
  if (!pesan.length) return;
  const judul = (pesan.find(m => m.dari === "user")?.teks || "Percakapan").slice(0, 60);
  riwayat = [{ id: cid, judul, waktu: Date.now(), sesi, pesan: pesan.slice(-40) }, ...riwayat.filter(r => r.id !== cid)].slice(0, 20);
  simpanLS("ad_riwayat", riwayat); simpanLS("ad_cid", cid);
}

function bukaRiwayat(id) {
  const r = riwayat.find(x => x.id === id);
  if (!r || sibuk) return;
  cid = r.id; sesi = r.sesi; pesan = r.pesan;
  simpanLS("ad_sesi", sesi); simpanLS("ad_pesan", pesan); simpanLS("ad_cid", cid);
  renderSidebar(); if (route().nama === "chat") viewChat(); else location.hash = "#/";
}

function hapusRiwayat(id) {
  riwayat = riwayat.filter(x => x.id !== id); simpanLS("ad_riwayat", riwayat);
  if (id === cid) { cid = Date.now(); sesi = {}; pesan = []; simpanLS("ad_sesi", sesi); simpanLS("ad_pesan", pesan); simpanLS("ad_cid", cid); }
  renderSidebar(); if (route().nama === "chat") viewChat();
}

function percakapanBaru() {
  if (sibuk) return;
  simpanRiwayat(); cid = Date.now(); simpanLS("ad_cid", cid);
  sesi = {}; pesan = []; simpanLS("ad_sesi", sesi); simpanLS("ad_pesan", pesan);
  renderSidebar(); location.hash = "#/"; viewChat();
}

// Dari halaman detail: jadikan resep ini "resep nomor 1" di sesi, lalu minta asisten membukanya.
function bukaDiChat(id, tanya) {
  // ditampilkan juga diisi: tanpa itu chatbot menganggap belum ada resep yang sedang dibahas
  sesi = { ...sesi, resep_terakhir: [id], resep_dibahas: id, ditampilkan: [...(sesi.ditampilkan || []).filter(x => x !== id), id] };
  kirim(tanya || "resep nomor 1");
}

// ---------------------------------------------------------------- katalog
const kat = { q: "", kategori: "", kesulitan: "", cocok: false, items: [], total: 0 };

function kartuResep(r) {
  const tag = [r.kesulitan, (r.metode || "").split(",")[0], r.n_bahan + " bahan"].filter(Boolean).map(t => `<span>${esc(t)}</span>`).join("")
    + (r.pedas >= 2 ? `<span class="pedas">pedas</span>` : "");
  return `<a class="kartu" href="#/resep/${r.id}"><div class="sampul" style="background:${warna(r.kategori)}"><b>${huruf(r)}</b><span>${esc(kat1(r.kategori) || "lainnya")}</span></div>
    <div class="badan"><div class="atas"><h3>${esc(r.judul)}</h3>${tombolHati(r)}</div>
    <code>#${r.id} · ${r.n_langkah} langkah${r.dari ? ` · ${r.cocok}/${r.dari} bahanmu` : ""}</code><div class="tag">${tag}</div></div></a>`;
}
const tombolHati = r => `<button class="hati ${tersimpan[r.id] ? "on" : ""}" data-simpan="${r.id}" aria-label="Simpan resep">${IK.hati}</button>`;

async function muatKatalog(tambah = false) {
  const p = new URLSearchParams({ q: kat.q, kategori: kat.kategori, kesulitan: kat.kesulitan, mulai: tambah ? kat.items.length : 0, n: 24 });
  if (kat.cocok) p.set("bahan", (sesi.bahan || []).join(","));
  const r = await api("/api/resep?" + p);
  kat.items = tambah ? kat.items.concat(r.items) : r.items; kat.total = r.total;
  for (const x of r.items) if (tersimpan[x.id]) tersimpan[x.id] = x;
  renderKatalog();
}

function viewKatalog() {
  setNav("resep");
  const kats = Object.entries(INFO.kategori);
  $("#main").innerHTML = `<div class="topbar"><h1>Semua Resep</h1><p>Jelajahi ${INFO.jumlah_resep.toLocaleString("id-ID")} resep masakan rumahan Indonesia</p></div>
  <div class="isi"><div class="cari-baris"><label class="cari">${IK.cari}<input id="q" placeholder='Cari nama masakan atau bahan, mis. "semur", "tahu telur"' value="${esc(kat.q)}"></label>
    <button class="btn-utama ${kat.cocok ? "" : "mati"}" id="cocok">✦ Cocokkan dengan bahanku</button></div>
    <div class="kategori"><button class="kat ${kat.kategori ? "" : "aktif"}" data-kat="">Semua <small>${INFO.jumlah_resep.toLocaleString("id-ID")}</small></button>
      ${kats.map(([k, n]) => `<button class="kat ${kat.kategori === k ? "aktif" : ""}" data-kat="${esc(k)}"><i style="background:${(WARNA[k] || [, "#6B5A3F"])[1]}"></i>${esc(k)} <small>${n.toLocaleString("id-ID")}</small></button>`).join("")}</div>
    <div class="filter"><select id="kesulitan" aria-label="Kesulitan"><option value="">Kesulitan</option>${["mudah", "sedang", "sulit"].map(k => `<option ${kat.kesulitan === k ? "selected" : ""}>${k}</option>`).join("")}</select>
      <span class="info" id="info-kat"></span></div>
    <div id="hasil-kat"><div class="kosong">Memuat…</div></div></div>`;
  let tunda;
  $("#q").oninput = e => { clearTimeout(tunda); tunda = setTimeout(() => { kat.q = e.target.value; muatKatalog(); }, 300); };
  $("#kesulitan").onchange = e => { kat.kesulitan = e.target.value; muatKatalog(); };
  $("#cocok").onclick = () => {
    if (!(sesi.bahan || []).length) { alert("Belum ada bahan tercatat. Sebutkan bahanmu dulu di Tanya Asisten."); return; }
    kat.cocok = !kat.cocok; viewKatalog();
  };
  document.querySelectorAll("[data-kat]").forEach(b => b.onclick = () => { kat.kategori = b.dataset.kat; viewKatalog(); });
  muatKatalog().catch(() => $("#hasil-kat").innerHTML = `<div class="kosong">Gagal memuat resep.</div>`);
}

function renderKatalog() {
  const el = $("#hasil-kat"); if (!el) return;
  $("#info-kat").innerHTML = `Menampilkan <b>1–${kat.items.length}</b> dari <b>${kat.total.toLocaleString("id-ID")}</b> resep` +
    (kat.cocok ? ` · diurutkan menurut bahanmu (${esc((sesi.bahan || []).join(", "))})` : "");
  el.innerHTML = kat.items.length ? `<div class="grid">${kat.items.map(kartuResep).join("")}</div>` +
    (kat.items.length < kat.total ? `<div class="muat"><button class="btn-utama mati" id="lagi">Muat lagi</button></div>` : "")
    : `<div class="kosong">Tidak ada resep yang cocok.</div>`;
  const lagi = $("#lagi"); if (lagi) lagi.onclick = () => muatKatalog(true);
}

function viewTersimpan() {
  setNav("tersimpan");
  const xs = Object.values(tersimpan);
  $("#main").innerHTML = `<div class="topbar"><h1>Tersimpan</h1><p>Disimpan di browser ini saja</p></div>
    <div class="isi">${xs.length ? `<div class="grid">${xs.map(kartuResep).join("")}</div>` : `<div class="kosong">Belum ada resep tersimpan. Tekan ♡ pada kartu resep untuk menyimpannya.</div>`}</div>`;
}

// ---------------------------------------------------------------- detail
async function viewDetail(id) {
  setNav("resep");
  $("#main").innerHTML = `<div class="isi"><div class="kosong">Memuat resep…</div></div>`;
  let r;
  try { r = await api(`/api/resep/${id}`); } catch { $("#main").innerHTML = `<div class="isi"><div class="kosong">Resep #${esc(id)} tidak ditemukan.</div></div>`; return; }
  const punya = sesi.bahan || [];
  const ada = b => punya.some(x => b.toLowerCase().includes(x));
  const sub = b => /:\s*$/.test(b);
  const pedas = ["tidak pedas", "sedikit pedas", "pedas", "sangat pedas"][Math.min(r.pedas, 3)];
  $("#main").innerHTML = `<div class="topbar"><h1>Detail resep</h1><div class="crumb"><a href="#/resep">Semua Resep</a>›<span>${esc(kat1(r.kategori))}</span>›<b>${esc(r.judul)}</b></div></div>
  <div class="isi"><div class="detail"><div>
    <div class="hero" style="background:${warna(r.kategori)}"><span class="besar">${huruf(r)}</span>
      <small>${esc(kat1(r.kategori) || "resep")} · #${r.id}</small><h2>${esc(r.judul)}</h2>
      <div class="tag">${[r.kesulitan, pedas, `${r.n_bahan} bahan · ${r.langkah.length} langkah`, r.metode].filter(Boolean).map(t => `<span>${esc(t)}</span>`).join("")}</div></div>
    <div class="dua"><div class="panel"><h3>Bahan ${punya.length ? `<small>${IK.cek.replace("<svg", '<svg style="width:12px;height:12px"')} hijau = kamu punya</small>` : ""}</h3>
      <ul class="bahan-li">${r.bahan.map(b => sub(b) ? `<li class="sub">${esc(b.replace(/:\s*$/, ""))}</li>`
        : `<li><span class="cek ${ada(b) ? "ya" : ""}">${ada(b) ? IK.cek : ""}</span>${esc(b)}</li>`).join("")}</ul></div>
    <div class="panel"><h3>Cara membuat <small>${r.langkah.length} langkah</small></h3><ol class="langkah-li">${r.langkah.map(l => `<li>${esc(l)}</li>`).join("")}</ol></div></div>
  </div><div>
    <div class="tanya"><h3>Tanya tentang resep ini</h3><p>Asisten menjawab berdasarkan isi resep ini.</p>
      <div class="chips">${["Bahannya bisa diganti apa?", "Bisa tanpa cabai?", "Garamnya berapa?"].map(t => `<button class="chip-gelap" data-tanya="${esc(t)}">${t}</button>`).join("")}</div>
      <button class="btn-utama" data-tanya="">Buka di chat</button></div>
    <div class="panel aksi" style="margin-bottom:16px"><button class="btn-utama mati" id="simpan-detail">${IK.hati}<span>${tersimpan[r.id] ? "Tersimpan" : "Simpan"}</span></button>
      <p class="meta" style="margin:0">Takaran resep apa adanya dari Cookpad. Bumbu pokok dianggap selalu ada.</p></div>
    <div class="label" style="color:var(--rose);opacity:1">Resep serupa</div><div class="serupa" id="serupa"></div>
  </div></div></div>`;
  $("#simpan-detail").onclick = () => { toggleSimpan(r); $("#simpan-detail span").textContent = tersimpan[r.id] ? "Tersimpan" : "Simpan"; };
  document.querySelectorAll("[data-tanya]").forEach(b => b.onclick = () => bukaDiChat(r.id, b.dataset.tanya));
  api("/api/resep?" + new URLSearchParams({ q: r.judul, n: 4 })).then(s => {
    $("#serupa").innerHTML = s.items.filter(x => x.id !== r.id).slice(0, 3).map(x => `<a href="#/resep/${x.id}"><span class="ikon-kat" style="background:${warna(x.kategori)}">${huruf(x)}</span>
      <span><b>${esc(x.judul)}</b><span class="meta">#${x.id} · ${esc(x.kesulitan)} · ${x.n_bahan} bahan</span></span></a>`).join("");
  }).catch(() => {});
  window.scrollTo(0, 0);
}

function toggleSimpan(r) {
  if (tersimpan[r.id]) delete tersimpan[r.id];
  else tersimpan[r.id] = { id: r.id, judul: r.judul, kategori: r.kategori, kesulitan: r.kesulitan, metode: r.metode, n_bahan: r.n_bahan, n_langkah: r.n_langkah, pedas: r.pedas };
  simpanLS("ad_simpan", tersimpan); renderSidebar();
}

// ---------------------------------------------------------------- router & event
function route() {
  const h = location.hash.replace(/^#\/?/, "");
  const m = h.match(/^resep\/(\d+)$/);
  if (m) return { nama: "detail", id: +m[1] };
  return { nama: { resep: "resep", tersimpan: "tersimpan" }[h] || "chat" };
}
function setNav(n) { document.querySelectorAll("[data-nav]").forEach(a => a.classList.toggle("aktif", a.dataset.nav === n)); }
function render() {
  const r = route();
  if (r.nama === "detail") viewDetail(r.id);
  else if (r.nama === "resep") viewKatalog();
  else if (r.nama === "tersimpan") viewTersimpan();
  else viewChat();
}

document.addEventListener("click", e => {
  const t = e.target.closest("[data-kirim],[data-simpan],[data-riwayat],[data-hapus-riwayat],.buka");
  if (!t) return;
  if (t.dataset.riwayat) bukaRiwayat(+t.dataset.riwayat);
  else if (t.dataset.hapusRiwayat) hapusRiwayat(+t.dataset.hapusRiwayat);
  else if (t.dataset.simpan) {
    e.preventDefault(); e.stopPropagation();
    const r = kat.items.find(x => x.id == t.dataset.simpan) || tersimpan[t.dataset.simpan];
    if (r) { toggleSimpan(r); t.classList.toggle("on", !!tersimpan[r.id]); if (route().nama === "tersimpan") viewTersimpan(); }
  } else if (t.classList.contains("buka")) {
    t.dataset.nomor ? kirim(`resep nomor ${t.dataset.nomor}`) : (location.hash = `#/resep/${t.dataset.id}`);
  } else kirim(t.dataset.kirim);
});
$("#baru").onclick = $("#baru-mobile").onclick = percakapanBaru;
addEventListener("hashchange", render);

renderSidebar(); render();
api("/api/info").then(i => { INFO = i; renderLLM(); renderSidebar(); if (["chat", "resep"].includes(route().nama) && !sibuk) render(); })
  .catch(() => { $("#llm-status").innerHTML = "<i></i>Server belum siap"; });
