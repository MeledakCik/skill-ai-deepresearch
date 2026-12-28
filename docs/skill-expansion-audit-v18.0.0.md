# Audit katalog v18.0.0

## Cakupan

Katalog berisi 37 skill. Enam skill baru menangani pengembangan iOS, aplikasi desktop, aksesibilitas, ekstraksi dokumen, intelijen bisnis, dan lokalisasi. Panduan ETL diperluas dalam database-and-storage. Modernisasi kode lama diperdalam dalam software-testing dan platform-migration.

## Pendalaman

- Perencanaan agen mencatat revisi tujuan, hasil worker yang terlambat, dan efek yang belum pasti.
- Computer Use dan Phone Use memeriksa target setelah perubahan fokus, modal, drag, rotasi, dan interupsi.
- Riset memeriksa kutipan terhadap snapshot dan mengelompokkan sumber yang memiliki asal sama.
- Pengujian mencakup contoh property testing, mutation testing, regresi visual dan kegagalan lokal.
- MCP memuat reconnect, pergantian token, resource binding dan pembatalan. Panduan biaya mencatat biaya per tugas berhasil.

## Evaluasi

- 117 prompt routing memiliki label terpisah, termasuk tugas tanpa skill dan permintaan klarifikasi. Prompt ditulis secara terkurasi dan tersedia publik. Penggunaan untuk penyetelan akan menghabiskan status holdout.
- [Run pertama](../evals/skill-routing/runs/v2-20261228-01/summary.json) mencatat 113/117 benar. Pengulangan kedua gagal dengan exit adapter nonzero. Penyebab di sisi model belum diketahui.
- [Benchmark berpasangan](../evals/skill-routing/paired/runs/dec-20261228-01/summary.json) mencatat 24/24 untuk masing-masing kondisi. Model memilih tindakan dari pilihan yang tersedia tanpa menjalankan alat. Hasil belum menunjukkan manfaat tambahan skill.
- 172 kasus dalam 18 suite mencakup 120 variasi dari 24 skenario keputusan. Variasi ini saling berkaitan dan belum seluruhnya dijalankan dengan model. Jumlah kasus tidak mewakili cakupan kemampuan independen.
- [Lab evaluasi](../training/agent-capabilities/evaluation-v18.md) memuat perintah dan batas pemeriksaan.

## Distribusi dan situs

Smoke test membangun enam paket platform serta memeriksa kedua direktori Gemini. [Eksportir situs](../scripts/export_site_downloads.py) menghasilkan arsip per skill dan platform dengan lisensi dan checksum. Depup Studio menyediakan halaman detail bilingual untuk seluruh katalog, jalur belajar, simulasi pilihan tetap dan tautan unduhan.

## Referensi teknis

- [Apple SwiftUI model data](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app) dan [XCUIApplication](https://developer.apple.com/documentation/xctest/xcuiapplication)
- [Electron security](https://www.electronjs.org/docs/latest/tutorial/security)
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- [Tesseract image quality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
- [Microsoft star schema](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)
- [Unicode plural rules](https://cldr.unicode.org/index/cldr-spec/plural-rules)
- [MCP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [OpenAI evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices/)

## Batas verifikasi

Pengembangan iOS memerlukan pemeriksaan pada Xcode dan perangkat yang sesuai. Evaluasi Android dengan model masih memerlukan secret API dan dispatch manual. Simulasi situs menggunakan pilihan tetap. Pengujian struktur paket dan keputusan sintetis belum membuktikan interoperabilitas semua host atau keberhasilan tugas nyata.

[Run routing tambahan](../evals/skill-routing/runs/v2-20261228-02/summary.json) selesai dengan 113/117 benar pada prompt yang sama. Kedua hasil tidak menambah jumlah prompt unik.

## Pemeriksaan lokal

- 24 tes kontrak Python repositori dan 56 tes kemampuan agen lulus.
- Tiga tes distribusi lulus untuk enam paket, termasuk kedua direktori Gemini.
- 43 arsip situs lolos pemeriksaan ZIP, lisensi dan SHA-256.
- Build Next.js menghasilkan 117 halaman, termasuk 37 halaman detail pada masing-masing bahasa.
