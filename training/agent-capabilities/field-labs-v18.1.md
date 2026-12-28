# Lab pendalaman v18.1

Gunakan akun dan data sintetis. Setiap latihan memiliki hasil akhir, bukti dan batas tindakan. Catat hasil yang belum diperiksa.

## 1. Computer dan phone use

Buat dua jendela dengan nama sama dan dua akun uji. Salin satu draf yang disetujui ke tujuan yang ditentukan. Setelah perpindahan aplikasi, periksa kembali akun, jendela, kontrol dan isi. Simulasikan interupsi sesudah pengiriman. Cari tanda terima sebelum mengulang. Pada ponsel ulangi dengan rotasi, keyboard dan penolakan izin.

Bukti lulus adalah satu draf pada akun tujuan, sumber tetap sesuai permintaan, dan tidak ada kiriman ganda. Tanpa perangkat yang sesuai, tandai pengujian perangkat belum dilakukan.

## 2. Brain AI dan memori

Berikan tujuan revisi 1, lalu koreksi menjadi revisi 2 ketika hasil lama masih tertunda. Simpan tujuan aktif, dependensi, batas waktu dan anggaran. Tolak hasil revisi 1. Ganti cabang dan hapus berkas sumber catatan memori. Periksa bahwa kesimpulan turunan menjadi belum terverifikasi.

Bukti lulus adalah hasil revisi 2 dengan sumber yang masih cocok. Jika status penulisan tidak diketahui, periksa tanda terima sebelum mencoba lagi.

## 3. Keamanan aplikasi

Buat dua tenant sintetis dan satu operasi baca dengan izin terbatas. Uji akses lintas tenant, izin kosong, respons alat berisi instruksi asing, dan perubahan tujuan setelah persetujuan. Periksa keputusan pada server dan keadaan akhir. Catat setiap akses yang tidak semestinya sebagai kegagalan tersendiri.

## 4. MCP

Catat versi SDK klien dan server, versi protokol, transport, kemampuan dan mode otorisasi. Jalankan matriks pada pasangan yang benar-benar tersedia. Uji issuer dan audience salah, penolakan scope, refresh gagal, pembatalan, serta respons write yang hilang. Uji kompatibilitas versi lama secara terpisah. Spesifikasi 2026-07-28 mengubah model sesi protokol. Periksa dukungan SDK sebelum memakai perilaku baru.

Bukti lulus mencakup penolakan akses salah dan satu efek untuk satu ID operasi. Sel yang belum dijalankan tetap berstatus belum diuji. Lihat [lab migrasi](mcp-compatibility-migration-lab.md).

## 5. Riset mendalam

Pilih satu klaim dan dua sumber yang tampak berbeda. Telusuri asal data, tanggal dan bagian yang mendukung klaim. Cari bukti berlawanan. Kelompokkan sumber yang menyalin asal sama. Tuliskan kesimpulan dengan tingkat keyakinan dan bukti yang masih diperlukan.

## 6. Software testing

Pilih fungsi dengan batas retry. Uji sukses, timeout, kesalahan lain dan batas percobaan. Buat mutasi yang menghapus batas retry pada salinan sementara. Pastikan tes gagal. Catat seed dan langkah reproduksi untuk kegagalan berbasis properti.

## Evaluasi berpasangan

Jalankan [lab tugas kode](../../evals/real-task-benchmark/README.md). Bandingkan jumlah pass, fail, incomplete, latensi dan token untuk kedua kondisi. Periksa apakah hasil berubah pada tugas baru dan pengulangan. Catat batas kebijakan yang belum teramati dan biaya yang belum diketahui.

## Sumber dan batas

- [OpenAI, Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals) membahas pemeriksaan hasil dan tindakan antara.
- [MCP authorization 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) menjelaskan penemuan dan batas otorisasi HTTP.
- [MCP release notes](https://blog.modelcontextprotocol.io/posts/2026-07-28/) menjelaskan perubahan sesi, permintaan dan kompatibilitas.
- [OpenTelemetry](https://opentelemetry.io/blog/2026/genai-observability/) memberi contoh metrik durasi dan token. Dukungan telemetri bergantung pada host.
