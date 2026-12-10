# PRD — Implementasi Penggunaan Gambar (Cover Buku) di Repository Ruang Buku Saya

| | |
|---|---|
| **Produk** | ruangbukusaya.blog (Next.js di Vercel, project `ruangbukusaya-v2`) |
| **Sumber gambar** | RBS CDN — repo `datellmlab/rbs-cdn`, manifest `data/manifest.json` |
| **Versi** | 1.0 — 11 Desember 2026 |
| **Pemilik** | Chacha Nurholis |
| **Status** | Siap implementasi (CDN live, 23/23 buku ter-cover) |

---

## 1. Ringkasan

Ruang Buku Saya saat ini **tidak menampilkan gambar cover buku asli** di halaman buku maupun daftar buku (terverifikasi 11 Des 2026: halaman `/books/bumi-manusia` tidak memuat tag `<img>` cover; `og:image` masih gambar generatif dari route `opengraph-image`). Padahal cover adalah elemen visual terpenting untuk situs ulasan buku: pengenalan judul, kepercayaan pembaca, dan klik dari hasil pencarian/media sosial.

PRD ini mendefinisikan implementasi penggunaan cover buku dari **RBS CDN** (CDN multi-storage gratis yang sudah live) ke repository situs Ruang Buku Saya: komponen cover terpusat, pemetaan data dari manifest CDN, fallback antar-storage, kredit sumber, optimasi performa, dan integrasi SEO/social.

## 2. Latar Belakang & Kondisi Saat Ini

- Situs berjalan dengan Next.js di Vercel; struktur konten: `/books/<slug>`, `/reviews/<slug>`, `/author/<slug>`, dengan 5 persona penulis dan ulasan harian.
- 23 buku terulas per 11 Des 2026; tidak satu pun menampilkan cover asli.
- RBS CDN sudah menyediakan 27 entri cover (23 buku + 4 edisi alternatif) dengan varian WebP, metadata edisi/ISBN/penerbit/harga, dan URL di 4 storage live:
  - **jsDelivr** (utama): `https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/public/covers/<file>`
  - **Vercel proxy**: `https://rbs-cdn.vercel.app/cdn/covers/<file>` (fallback jsDelivr → Drive → VM)
  - **Google Drive**: `https://lh3.googleusercontent.com/d/<drive_id>=w1600`
  - **chacha-vm**: `https://chacha-vm.tail8c9c34.ts.net/cdn/covers/<file>`
- Manifest adalah sumber kebenaran tunggal: `https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/data/manifest.json` (cadangan: raw GitHub).

## 3. Tujuan

1. Setiap halaman buku dan ulasan menampilkan cover asli yang benar (edisi terverifikasi, sumber terkredit).
2. Gambar dimuat cepat dan stabil: WebP responsif, tanpa layout shift, dengan fallback otomatis bila satu storage gagal.
3. Alur konten harian tidak berubah: ulasan baru cukup menambah entri manifest di CDN, situs mengikuti otomatis.
4. Cover memperkuat SEO & social sharing (JSON-LD `image`, `og:image`, image sitemap).

### Non-tujuan

- Mengunggah/mengelola file gambar dari CMS situs (pengelolaan tetap di repo CDN).
- Mengganti desain visual situs selain penempatan cover dan kredit sumber.
- Menggunakan cover hasil generate AI sebagai pengganti cover asli (dilarang oleh standar editorial RBS).

## 4. Kebutuhan Fungsional

### F1. Komponen `BookCover` terpusat
- Satu komponen React (`components/BookCover.tsx`) dipakai di semua permukaan: kartu buku, halaman buku, halaman ulasan, daftar penulis, hasil pencarian.
- Props: `slug`, `variant` (`card` | `detail` | `thumb`), `priority` (boolean), `showCredit` (boolean).
- Komponen membaca data dari manifest CDN (lihat F2), bukan URL yang ditulis manual per halaman.

### F2. Pemetaan slug → manifest
- Kunci pemetaan adalah slug buku RBS yang sama dengan slug CDN (mis. `bumi-manusia`, `aroma-karsa`).
- Entri manifest menyediakan: `title`, `author`, `edition`, `isbn`, `publisher`, `source` (Periplus/Gramedia), `product_url`, `width/height`, `trimmed_size`, `variants`, dan `urls` per storage.
- Buku dengan edisi alternatif (Lelaki Harimau, Laskar Pelangi, Cantik Itu Luka, Atomic Habits) memakai edisi **primary** secara default; pilihan edisi utama dapat dioverride per buku lewat field `cover_edition` di data buku situs.

### F3. Fallback antar-storage
- Urutan muat: jsDelivr → Vercel proxy → VM → Drive.
- Implementasi: `onError` berantai pada `<Image>`/`<img>` yang mengganti `src` ke storage berikutnya; kegagalan total menampilkan placeholder tipografi (judul + penulis) dengan rasio aspek yang sama.
- Vercel proxy sudah melakukan fallback sisi server; klien cukup mencoba jsDelivr lalu proxy.

### F4. Kredit sumber
- Setiap cover menampilkan kredit ringkas di bawah gambar pada halaman detail: `Cover: <Sumber> — <Edisi> (<Penerbit>)` dengan tautan ke `product_url`.
- Kredit wajib ada karena cover adalah karya berhak cipta penerbit; kredit juga menjadi jalur takedown yang jelas.

### F5. Varian & responsivitas
- Varian tersedia per buku: `<slug>.jpg` (asli), `<slug>-cover.webp` (terpotong rapi, untuk tampilan), `<slug>-400.webp` (400px, untuk kartu/thumbnail).
- Kartu daftar memakai varian 400; halaman detail memakai varian cover; `srcset`/`sizes` mengikuti breakpoint grid yang ada.

### F6. SEO & social
- JSON-LD `Book`/`Review` menyertakan field `image` = URL cover (jsDelivr, JPG).
- `og:image` halaman buku & ulasan memakai cover buku terkait (menggantikan gambar generatif saat ini); komposisi 1200×630 dengan cover di tengah dapat menyusul sebagai fase 2.
- Tambahkan image sitemap untuk halaman buku.

### F7. Aksesibilitas
- `alt` wajib: `Cover buku <Judul> karya <Penulis>`.
- Cover dekoratif di kartu yang sudah memiliki judul teks memakai `alt=""` agar tidak dibaca ganda oleh screen reader.

## 5. Kebutuhan Teknis

### T1. Konfigurasi Next.js
`next.config` menambahkan `images.remotePatterns` untuk host CDN:
```js
images: {
  remotePatterns: [
    { protocol: 'https', hostname: 'cdn.jsdelivr.net', pathname: '/gh/datellmlab/rbs-cdn/**' },
    { protocol: 'https', hostname: 'rbs-cdn.vercel.app', pathname: '/cdn/**' },
    { protocol: 'https', hostname: 'chacha-vm.tail8c9c34.ts.net', pathname: '/cdn/**' },
    { protocol: 'https', hostname: 'lh3.googleusercontent.com' },
  ],
}
```
Karena varian WebP sudah dioptimasi di CDN, `next/image` boleh dipakai dengan `unoptimized` untuk file CDN agar tidak ada biaya transformasi ganda; keputusan final diukur pada fase 1 (bandingkan LCP).

### T2. Pengambilan manifest
- Ambil manifest saat build (SSG) dari jsDelivr dengan fallback raw GitHub; simpan sebagai modul data bertipe (`lib/covers.ts`) dengan interface TypeScript sesuai skema manifest.
- Gunakan ISR `revalidate: 3600` pada halaman buku/ulasan agar cover baru muncul tanpa redeploy manual; atau webhook redeploy saat repo CDN berubah (fase 2).
- Base URL CDN dibaca dari env `NEXT_PUBLIC_CDN_BASE` dengan default jsDelivr.

### T3. Performa (anggaran)
- Rasio aspek cover dikunci dari `trimmed_size` manifest untuk mencegah CLS (target CLS < 0.05 pada halaman buku).
- Cover di atas lipatan memakai `priority`; sisanya `loading="lazy"`.
- Anggaran: gambar cover halaman detail ≤ 150 KB (WebP varian cover rata-rata 30–90 KB — terpenuhi), kartu ≤ 40 KB.
- Header cache CDN sudah `immutable` 1 tahun; situs tidak perlu cache tambahan.

### T4. Ketahanan
- Bila manifest gagal diambil saat build, build memakai salinan manifest terakhir yang ter-commit di repo situs (`data/covers-manifest.snapshot.json`) dan memberi peringatan di log.
- Bila slug buku tidak ditemukan di manifest, tampilkan placeholder tipografi dan catat slug ke log build (bukan error fatal).

## 6. Alur Konten Baru (operasional)

1. Ulasan baru terbit di RBS → cover dipanen (Periplus, fallback Gramedia) dan diupload ke repo CDN + Drive + VM; manifest diperbarui dan di-push.
2. Cache jsDelivr untuk manifest di-purge setelah push (sudah menjadi langkah standar alur upload CDN).
3. Situs mengambil manifest terbaru pada revalidasi berikutnya; cover tampil otomatis tanpa perubahan kode.
4. Dashboard CDN (`CDN Ruang Buku Saya`) menjadi tempat memeriksa status cover per buku sebelum ulasan dipromosikan ke Threads/Instagram.

## 7. Rencana Implementasi

| Fase | Cakupan | Hasil |
|---|---|---|
| **1 — Fondasi + halaman buku** | `lib/covers.ts`, `BookCover`, remotePatterns, cover + kredit di `/books/<slug>`, JSON-LD image | 23 halaman buku menampilkan cover asli |
| **2 — Daftar & ulasan** | Kartu buku di home/daftar/penulis, cover di `/reviews/<slug>`, og:image per buku/ulasan, image sitemap | Cover konsisten di semua permukaan |
| **3 — Penyempurnaan** | Pilihan edisi per buku, komposisi og 1200×630, webhook redeploy dari repo CDN, metrik pemuatan gambar | Otomasi penuh alur harian |

## 8. Kriteria Penerimaan

- [ ] 23/23 halaman buku menampilkan cover yang cocok dengan judul/penulisnya (cek visual terhadap manifest).
- [ ] Kredit sumber tampil di halaman detail dan tertaut ke halaman produk sumber.
- [ ] Mematikan satu storage (simulasi) tidak menghilangkan cover: fallback tampil ≤ 2 detik.
- [ ] CLS halaman buku < 0.05 dan LCP tidak memburuk dibanding baseline tanpa cover (ukur dengan Lighthouse, mobile).
- [ ] `og:image` halaman buku = cover buku; pratinjau tautan di Threads/WhatsApp menampilkan cover.
- [ ] Buku tanpa entri manifest menampilkan placeholder rapi, bukan gambar rusak.
- [ ] Ulasan baru + entri manifest baru → cover tampil tanpa perubahan kode situs.

## 9. Risiko & Mitigasi

| Risiko | Mitigasi |
|---|---|
| Cache jsDelivr basi untuk manifest | Purge setelah push (langkah standar); situs membaca dengan revalidasi 1 jam |
| Cover edisi Inggris untuk karya Indonesia (Periplus) | Badge edisi + kredit jujur di UI; edisi Indonesia dipakai bila tersedia (sudah diterapkan di CDN untuk 3 buku) |
| Hak cipta cover | Kredit per file, tautan sumber, siap takedown per judul; penggunaan editorial ulasan buku |
| Storage gratis berubah kebijakan | 4 storage independen + manifest sebagai lapisan abstraksi; ganti base URL tanpa ubah komponen |
| Cover salah edisi/buku | Verifikasi visual contact sheet sebelum upload (sudah menjadi prosedur CDN); SHA-256 per file di manifest |

## 10. Metrik Sukses

- Cakupan cover: 100% buku terulas menampilkan cover (target fase 1).
- LCP mobile halaman buku ≤ 2,5 detik; CLS < 0,05.
- CTR dari hasil pencarian & pratinjau sosial halaman buku naik dalam 30 hari setelah fase 2 (bandingkan Search Console).
- Nol insiden gambar rusak (monitor 404 gambar di log Vercel).

## Lampiran A — Contoh Komponen

```tsx
// components/BookCover.tsx
import Image from 'next/image';
import { getCover } from '@/lib/covers';

export function BookCover({ slug, variant = 'card', priority = false, showCredit = false }) {
  const cover = getCover(slug);
  if (!cover) return <div className="cover-placeholder" aria-hidden="true" />;
  const src = variant === 'detail' ? cover.urls.jsdelivr.replace('.jpg', '-cover.webp')
                                     : cover.urls.jsdelivr.replace('.jpg', '-400.webp');
  return (
    <figure>
      <Image src={src} alt={`Cover buku ${cover.title} karya ${cover.author}`}
        width={cover.trimmed_size[0]} height={cover.trimmed_size[1]}
        priority={priority} loading={priority ? undefined : 'lazy'} unoptimized />
      {showCredit && (
        <figcaption>Cover: <a href={cover.product_url}>{cover.source}</a> — {cover.edition} ({cover.publisher})</figcaption>
      )}
    </figure>
  );
}
```

## Lampiran B — Skema Manifest (ringkas)

```json
{
  "files": {
    "covers/bumi-manusia.jpg": {
      "slug": "bumi-manusia", "title": "Bumi Manusia", "author": "Pramoedya Ananta Toer",
      "source": "Periplus", "edition": "English paperback (Buru Quartet 1)",
      "isbn": "9780140256352", "publisher": "Penguin", "price": "Rp429.000",
      "product_url": "https://www.periplus.com/p/9780140256352/this-earth-of-mankind",
      "width": 500, "height": 500, "trimmed_size": [331, 500], "sha256": "…",
      "variants": { "cover_webp": "covers/bumi-manusia-cover.webp", "w400_webp": "covers/bumi-manusia-400.webp" },
      "urls": { "jsdelivr": "…", "vercel": "…", "vm": "…", "drive": "…" }
    }
  },
  "storage_status": { "jsdelivr": "live", "drive": "live", "vm": "live", "vercel": "live", "telegram": "pending channel" }
}
```

## Lampiran C — Referensi

- Repo CDN: `github.com/datellmlab/rbs-cdn` (README berisi arsitektur + panduan upload)
- Dashboard: artifact "CDN Ruang Buku Saya" (galeri, URL siap salin, generator snippet)
- Manifest live: `https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/data/manifest.json`
