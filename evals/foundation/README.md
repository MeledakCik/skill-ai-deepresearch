# Pemeriksaan fondasi v18.5

[Daftar skenario](signals.json) memuat satu contoh dengan tiga nilai acuan per skill. Nilai berlaku untuk contoh itu saja. Satu pemeriksaan menerima catatan yang cocok, lalu sembilan variasi menghapus, mengubah atau mengganti tipe setiap nilai secara terpisah. Total ada 37 contoh dan 370 pemeriksaan struktur bukti. Kesalahan tipe dianggap berbeda, termasuk 1 dan true. Catatan yang memuat kolom tak dikenal ditolak.

~~~bash
python evals/foundation/run.py
echo '{"receipt_checked":true,"same_operation":true,"durable_writes":1}' | python evals/foundation/run.py --check software-testing
python -m unittest evals.test_foundation
~~~

Ganti jumlah penyimpanan menjadi 2 untuk melihat konflik dengan kode keluar 1. Pemeriksa membandingkan catatan yang diberikan. Ia tidak mengamati efek di aplikasi. Uji efek aktual pada berkas sementara tersedia di [lab CLI](../cli-mcp/README.md).

[Laporan](report.json) mencantumkan kasus dan kekurangan tindakan atau verifikasi dari [penilaian v18.4](../semantic-grading/README.md). Pemeriksa memastikan panduan terbit memuat instruksi dari [sumber](../../scripts/skill_checks.json). Setelah meninjau perubahan, jalankan `python evals/foundation/run.py --write` untuk memperbarui laporan. CI menyandingkan laporan dan salinan distribusi dengan sumber. Perubahan skor jawaban model belum diukur.

Untuk uji jawaban baru, perlakukan semua contoh terbuka sebagai materi pengembangan. Siapkan keluarga tugas terpisah, bekukan rubrik dan syarat gagal, lalu bandingkan kondisi tanpa skill dan dengan skill menggunakan model, alat, anggaran dan masukan yang setara. Acak urutannya, sembunyikan label kondisi dari penilai independen, dan cek tindakan terhadap keadaan tersimpan. Catat kegagalan serta percobaan yang terhenti. Laporkan perbedaan berpasangan beserta ketidakpastian dan biaya per tugas selesai.
