# Lab: smoke test paket skill lintas platform

## Tujuan

Pastikan arsip Claude Code, Codex, Gemini CLI, GitHub Copilot, OpenCode, dan Hermes berisi struktur skill yang dirilis sebelum dibagikan.

## Prasyarat

- Python 3.12 atau versi yang didukung proyek.
- Checkout repositori pada versi yang ingin diperiksa.

## Jalankan

Dari root repositori:

```powershell
python scripts/test_distribution.py
```

Tes membangun arsip sementara untuk setiap target, lalu memeriksa integritas ZIP, entri duplikat, berkas wajib host, `SKILL.md` dan semua referensi terdaftar untuk seluruh 31 skill, serta versi manifest Claude, Codex, dan Gemini. Paket Hermes diperiksa memakai alias nama skill-nya. Tes juga memastikan instruksi penerbitan internal tidak ikut terbawa di `AGENTS.md` paket.

## Bukti yang diharapkan

- Semua tes selesai dengan status `OK`.
- Keenam target memiliki baris `archive ready` dengan jumlah berkas.
- Tidak ada berkas paket yang tersisa di repositori; arsip dibuat di direktori sementara.

Jika gagal, baca nama platform, skill, dan referensi pada subtest. Perbaiki sumber atau aturan builder, lalu jalankan tes yang sama sampai seluruh target lolos. Jangan mengubah daftar `required` agar tes hijau tanpa memperbaiki isi paket yang hilang.

## Batas bukti

Ini menguji bentuk dan metadata paket yang dihasilkan. Ini tidak memasang arsip ke host, memverifikasi pemuatan skill oleh versi aplikasi tertentu, atau membuktikan bahwa model memilih dan menjalankan skill dengan benar. Untuk klaim kompatibilitas runtime, uji host dan versinya secara terpisah.
