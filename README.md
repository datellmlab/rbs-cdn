# RBS CDN — CDN gratis multi-storage

Satu URL stabil untuk foto, video, dan dokumen Ruang Buku Saya (dan proyek lain),
di-serve dari storage gratis berlapis supaya tidak tergantung satu provider.

## Arsitektur

| Lapisan | Peran | URL pola |
|---|---|---|
| GitHub + jsDelivr | Serving utama (edge CDN global, gratis) | `https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/public/covers/<slug>.jpg` |
| Vercel | Serving + proxy fallback `/cdn/*` | `https://rbs-cdn.vercel.app/cdn/covers/<slug>.jpg` |
| Google Drive | Vault + mirror (`RBS CDN/covers`) | `https://lh3.googleusercontent.com/d/<file_id>=w1600` |
| chacha-vm | Backup origin (Tailscale Funnel `/cdn`) | `https://chacha-vm.tail8c9c34.ts.net/cdn/covers/<slug>.jpg` |
| Telegram | Vault terakhir (Bot API `file_id`) | via proxy Vercel (link Telegram kedaluwarsa ±1 jam) |

Urutan fallback proxy: jsDelivr → Drive → VM → Telegram. Semua respons
`Cache-Control: immutable` 1 tahun + CORS `*`, jadi aman di-hotlink dari website mana pun.

## Cara pakai di website

```html
<img src="https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/public/covers/bumi-manusia-800.webp"
     alt="Cover Bumi Manusia" loading="lazy">
```

Varian per cover: `<slug>.jpg` (original kualitas terbaik), `<slug>-800.webp`, `<slug>-400.webp`.

## Upload file baru

1. Taruh file di `public/<folder>/` lalu commit+push (jsDelivr langsung bisa serve; pin `@main`).
2. Mirror ke Drive folder `RBS CDN/<folder>` dan catat `file_id` di `data/manifest.json`.
3. Sync ke VM: `rsync` ke `chacha-vm:~/cdn/public/`.
4. Vault Telegram: jalankan `scripts/telegram-vault.py` di VM, catat `file_id` di manifest.

## Kredit gambar

Cover buku bersumber dari Periplus (periplus.com) untuk keperluan ulasan di
ruangbukusaya.blog. Hak cipta cover milik penerbit masing-masing; kredit sumber
dicatat per file di `data/manifest.json`.
