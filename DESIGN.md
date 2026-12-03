# Design — Resepin (website)

Dunia: **nota belanja pasar**. Yang dipunya dicentang, yang kurang jadi daftar belanja. Tata letak mengikuti pola chat (ChatGPT/Claude): sidebar terang dengan riwayat, satu kolom percakapan di tengah. Sumber: `public/style.css` (token di `:root`).

## Warna
Palet marun/rose dipertahankan. Marun hanya untuk aksi utama (tombol kirim, "Buka di chat"), logo, dan tombol aktif.

| Peran | Token | Nilai |
|---|---|---|
| Sidebar (lembar nota rangkap) | `--side` | #F6EFEE |
| Kanvas | `--ground` | #FFFCFC |
| Permukaan kartu | `--surface` | #FFFFFF |
| Hover / gelembung pengguna | `--raised` | #F8F2F1 |
| Item nav aktif | `--active` | #EEE3E1 |
| Garis kartu / baris / kontrol | `--border` / `--rule` / `--control` | #EADFDD / #F1E8E7 / #D9C8C5 |
| Teks utama / kedua / samar | `--text` / `--muted` / `--faint` | #2B1A17 / #6A4C47 / #7D625D |
| Aksi utama | `--maroon` (`--maroon-2` hover) | #4A1212 (#6B2420) |
| Potongan "kurang" | `--nota` / `--nota-ink` / `--perfo` | #FCEDEC / #7A2A22 / #D7B3AE |
| Bisa langsung dimasak | `--siap-bg` / `--siap` | #E7F0E5 / #2C6338 |

Warna kategori (Ayam, Sapi, …) hanya titik 8px di depan nama kategori.

## Tipografi
- UI: **Schibsted Grotesk** 400/500/600. Body 15/24, meta 13/20, label grup 13/16 500, judul halaman 20/28 600.
- Sapaan dan judul resep: **Bricolage Grotesque** 600 (32/40 sapaan, 30/38 judul resep; HP 28 dan 26).
- Angka di kolom (nomor baris, titik kecocokan, nomor langkah): `tabular-nums`. Chip memakai angka proporsional.
- Kapital hanya di awal kalimat; tanpa label huruf kapital berspasi.

## Ciri khas
- **Potongan nota "Kurang n"**: latar `--nota`, tepi kiri perforasi titik-titik (`::before`, `border-left: 2px dotted`). Hanya untuk bahan yang kurang.
- **Salin daftar belanja** di detail resep: menyalin bahan yang kurang (tanpa bumbu pokok dari API `pokok`).
- **Titik kecocokan**: satu titik per bahan pengguna, terisi marun bila dipakai resep (`.titik`).
- **Bahan dihindari** tetap tampil sebagai chip dicoret bergaris putus-putus, tidak dihapus.

## Komponen
- Radius: kartu 14, kontrol 10, chip penuh. Border 1px, tanpa bayangan kecuali komposer (melayang) dan lembar menu HP.
- Tombol: `.btn` (putih, garis `--control`), `.btn.utama` / `[aria-pressed=true]` (marun). Tinggi 44 (36 di dalam panel).
- Baris hasil chat: `<button class="baris">` seluruh baris bisa diklik; nomor, judul, meta, titik, status.
- Kartu katalog: judul `h2` dengan tautan menutup seluruh kartu; tombol hati `aria-pressed`.
- Status kosong: kotak garis putus-putus `.kosong` dengan satu kalimat langkah berikutnya. Memuat: kerangka `.kerangka` tanpa shimmer.

## Responsif
- ≤860px: sidebar menjadi lembar menu (lebar min(320px, 86vw)) dibuka dari top bar 52px; tirai gelap 28%; Esc menutup.
- Baris hasil menyembunyikan kolom titik; komposer menempel di bawah dengan `safe-area-inset-bottom`.

## Gerak
Hanya umpan balik: warna/border 150ms, tekan tombol kirim scale .96, lembar menu 250ms. `cubic-bezier(.2,.7,.2,1)`. `prefers-reduced-motion` mematikan semua transisi.
