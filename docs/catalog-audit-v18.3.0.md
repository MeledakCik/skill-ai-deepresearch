# Audit katalog v18.3.0

## Cakupan dan hasil

| Pemeriksaan | Hasil | Batas |
| --- | --- | --- |
| [Keputusan katalog](../evals/catalog-audit/runs/v18.3.0-01/summary.json) | 37/37 tanpa skill, 37/37 dengan skill | Satu pilihan ganda sintetis per skill, model gpt-6-luna, tanpa eksekusi alat |
| [Routing](../evals/catalog-audit/runs/routing-v18.3.0-01/summary.json) | 121/121 cocok | 117 kasus regresi lama dan 4 batas CLI, satu run dengan deskripsi katalog |
| [Jawaban tertulis](../evals/catalog-audit/runs/artifacts-v18.3.0-02/summary.json) | 27/37 tanpa skill, 33/37 dengan skill menurut pola kata | [Tinjauan](../evals/catalog-audit/runs/artifacts-v18.3.0-02/review.md) menemukan kemungkinan salah penilaian. Rubrik disusun setelah run awal |
| Distribusi | 37 skill dan referensi diperiksa pada 5 salinan native serta arsip platform | Pemeriksaan kesamaan berkas dan manifest |
| [CLI–MCP](../evals/cli-mcp/README.md) | 3 tes integrasi lokal lulus | Proses CLI sintetis dan MCP stdio, tanpa layanan produksi |

Kasus keputusan memakai pilihan yang cukup jelas. Kedua kondisi lulus sehingga belum ada bukti peningkatan kualitas dari skill. Routing memakai ulang kasus yang sudah dipakai dalam pengembangan. Perbedaan model, deskripsi dan cara penyajian membuat hasil ini tidak dapat dipakai sebagai estimasi perbaikan kausal terhadap run lama.

## Celah yang ditangani

- Kasus desktop Electron sebelumnya tertukar dengan keamanan aplikasi. Deskripsi desktop kini menyebut batas renderer/main.
- Permintaan membaca tab dan emulator pernah terpilih sebagai no_skill. Deskripsi workspace kini mencakup inspeksi baca saja pada target aktif.
- Pipeline Kubernetes pernah terpilih sebagai release engineering. Deskripsi infrastruktur kini mencakup perencanaan deployment dan rollback.
- Panduan CLI kini menjelaskan pemilihan antarmuka, provenance, argumen tetap, batas proses, izin, revisi dan tanda terima. Kasus negatif memisahkan penggunaan CLI, pembuatan server MCP, audit skill dan penjelasan sederhana.
- Rubrik jawaban awal terlalu umum. Rubrik kedua disesuaikan dengan skenario dan hasilnya ditinjau. Beberapa parafrasa masih gagal pada pemeriksaan kata kunci.
- Pemeriksaan referensi routing menemukan kunci referensi audit yang tidak tersedia pada skill pemilik. Kasus kini menunjuk ke C6 yang tersedia.

## Referensi

[CLI-Anything](https://github.com/HKUDS/CLI-Anything/tree/34f519533bc175d2fe287ab8316b0dd99bb9cc43) dan [HARNESS.md](https://github.com/HKUDS/CLI-Anything/blob/34f519533bc175d2fe287ab8316b0dd99bb9cc43/cli-anything-plugin/HARNESS.md) menjadi rujukan desain antarmuka CLI. Lab memakai implementasi sintetis sendiri. Tidak ada paket upstream yang dipasang atau dijalankan. Proyek upstream berlisensi Apache-2.0.

## Pemeriksaan lanjutan

Kumpulkan tugas nyata yang sudah disanitasi, pisahkan data baru dari regresi, dan nilai hasil bersama peninjau independen. Uji CLI aplikasi tertentu sesuai versi, izin dan lisensinya sebelum menghubungkannya ke lingkungan produksi. Uji autentikasi, isolasi proses dan pembatasan output streaming pada implementasi nyata. Jalankan evaluasi perangkat dan host yang sesuai untuk klaim kemampuan masing-masing.
