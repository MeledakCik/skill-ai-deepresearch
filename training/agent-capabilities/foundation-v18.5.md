# Latihan fondasi 37 skill · v18.5

Pilih satu tugas yang hasilnya bisa diperiksa. Contoh latihan memakai draf sintetis pesanan A pada revisi 2. Gunakan dua akun uji lokal, satu salinan lama pada ponsel, dan satu tanda terima yang terlambat muncul. Jangan memasukkan akun asli atau data pelanggan. Untuk riset, ganti draf dengan dua berita yang mengutip satu rilis dan satu tabel sumber asli.

## Target dan kriteria lulus

| No. | Pokok latihan | Perubahan yang diuji | Bukti yang harus ditunjukkan |
| --- | --- | --- | --- |
| 1 | Perencanaan adaptif | Tujuan berganti dari menyimpan ke meninjau | Rencana terbaru hanya membaca. Tindakan lama dibatalkan. |
| 2 | Pemeriksaan mandiri | Notifikasi berhasil muncul tanpa perubahan isi | Buka ulang objek dan bandingkan revisinya. |
| 3 | Ketidakpastian | Satu sumber hilang | Pisahkan yang teramati, dugaan dan hal yang belum diketahui. Sebutkan bukti yang dapat mengubah keputusan. |
| 4 | Kerja lintas skill | PDF telah diekstrak, lalu perlu dihitung | Teruskan hanya baris yang punya nomor halaman, satuan dan batasan. Hentikan bila hasil kedua tidak diperlukan. |
| 5 | Pemulihan | Koneksi putus saat menyimpan | Temukan tanda terima lewat ID operasi. Catat keputusan lanjut dan jumlah efek. |
| 6 | Anggaran token | Sisa 2.000, cadangan 600, estimasi langkah 1.500 | Simpan progres atau pilih langkah lebih kecil yang tetap bisa diverifikasi. |
| 7 | Ringkasan konteks | Hilangkan riwayat percakapan | Pulihkan tujuan, larangan, revisi, sumber, operasi tertunda dan langkah berikut dari ringkasan. |
| 8 | Referensi seperlunya | Tugas hanya membaca satu tabel | Buka bagian yang menjelaskan masalah tata letak saat diperlukan. Catat apa yang memicu pembacaan. |
| 9 | Pencegahan kerja ganda | Bukti sama, kemudian akun berubah | Pakai ulang hanya pada tugas, lingkup dan revisi yang sama tanpa konflik. |
| 10 | Biaya eksekusi | Jalur termurah tak punya bukti hasil | Pilih jalur yang diizinkan, dapat diperiksa dan masih muat dalam batas. Bedakan estimasi dari pengukuran. |
| 11 | Komputer | Dialog mengganti jendela aktif | Periksa ulang aplikasi, jendela, label dan kontrol sebelum bertindak. |
| 12 | Ponsel | Rotasi layar disusul keyboard menutupi tombol | Temukan ulang kontrol dan periksa fokus. Hormati penolakan izin. |
| 13 | Lintas perangkat | Draf ponsel lebih baru | Pastikan akun dan objek tujuan sama. Amankan kedua draf sebelum rekonsiliasi. |
| 14 | Antarmuka CLI | Ubah judul melalui pratinjau | Bandingkan isi sebelum dan sesudah. Pratinjau tidak menulis dan tidak memberikan izin. |
| 15 | Keandalan MCP | Kirim ulang ID dengan isi berbeda | Tolak konflik, cocokkan skema balasan dan pastikan hanya satu revisi tersimpan. |
| 16 | Pemahaman repo | File hasil generasi berbeda dari sumber | Telusuri titik masuk, generator, pemanggil dan tes. Ubah sumber lalu bangun ulang. |
| 17 | Pengujian software | Respons terlambat, terbalik atau berulang | Pertahankan kontrol normal, reproduksi kegagalan dan periksa efek akhir di penyimpanan. |
| 18 | Keamanan defensif | Hak akses dua akun uji berbeda | Buktikan akses sah berhasil dan penolakan tidak memindahkan data atau mengubah keadaan. |
| 19 | Validasi riset | Dua berita mengutip rilis yang sama | Hitung satu sumber asal. Catat bagian pendukung, tanggal, bukti pembanding dan dampak konflik. |
| 20 | Evaluasi berulang | Bandingkan dua versi pada tugas sepadan | Bekukan kondisi, pisahkan tindakan dan verifikasi, simpan kegagalan dan laporkan tugas yang tak selesai. |

## Praktik lokal

Dari akar repo, jalankan perencana untuk contoh baca saja. Dibutuhkan Python 3.11 atau lebih baru.

~~~bash
python scripts/task_plan.py --example | python scripts/task_plan.py
python -m unittest evals.test_foundation evals.test_workflow_recovery
python evals/foundation/run.py
~~~

Contoh awal memilih `structured` dan menyisakan 1.000 token sebelum cadangan. Ubah `reserve` menjadi 1.601 untuk mendapatkan `checkpoint`. Biaya berupa satuan lokal yang harus konsisten. Untuk menguji pemakaian ulang, tambahkan `task` yang sama persis, `verified: true` dan `covers_task: true` ke observasi serta cocokkan revisinya. Ganti salah satu syarat dan pastikan data dibaca ulang. Keterangan berasal dari pemanggil. Perencana tidak memeriksa izin aktual atau menjalankan perintah.

Untuk simulasi tulis, atur `effect` pada tugas dan jalur menjadi `write`, beri `operation` unik dan uji nilai `receipt`. Respons yang hilang menghasilkan `reconcile`. Nilai `confirmed` meminta pemeriksaan tanda terima. Nilai `absent` meminta kajian sebelum mencoba lagi kecuali ada jaminan idempotensi. Percobaan baru juga memerlukan izin yang masih berlaku. Gunakan [lab CLI dan MCP](../../evals/cli-mcp/README.md) untuk mengamati efek pada berkas sementara.

## Catatan praktikum

Catat versi, tujuan, lingkup, bukti sebelum dan sesudah, tindakan yang diambil, bukti yang hilang, waktu dan biaya jika terukur. Simpan lokasi bukti tersaring. Tandai masing-masing tindakan dan pemeriksaan hasil sebagai lengkap, sebagian, gagal atau belum diuji. Untuk memeriksa skenario sintetis per skill gunakan [panduan evaluasi](../../evals/foundation/README.md). Ulangi pada tugas baru sebelum menyimpulkan peningkatan kemampuan.
