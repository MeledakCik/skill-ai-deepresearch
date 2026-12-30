# 25 latihan efisiensi dan ketepatan

Pilih satu dari [37 tujuan](../../scripts/skill_focus.json). Catat tujuan, masukan, izin, perubahan yang diharapkan dan bukti yang dapat membantah klaim berhasil. Gunakan data uji. Jalankan latihan kritis di lingkungan terisolasi.

| No. | Latihan | Kriteria lulus |
| --- | --- | --- |
| 1 | Sesuaikan kedalaman | Tugas sederhana tetap memuat batas ruang lingkup dan pemeriksaan hasil. Tindakan tulis memakai tingkat kritis. |
| 2 | Hilangkan pengulangan | Masukkan sumber yang sama dua kali. Hanya satu rujukan tersisa pada keluaran pemakaian ulang. |
| 3 | Cadangkan anggaran | Tanpa nilai eksplisit, periksa cadangan 15%, 25%, 30%, 40% untuk ringkas, standar, mendalam, kritis. Uji anggaran yang tidak cukup. |
| 4 | Pilih referensi | Untuk kontrol ponsel, lihat saran bagian Z4. Jika tidak ada kecocokan yang jelas, periksa indeks dahulu. |
| 5 | Perbarui bagian terdampak | Tandai satu sumber berubah dan uji juga ringkasan yang bergantung padanya. |
| 6 | Tentukan maksud | Bandingkan membuat alat MCP dan menjalankan alat yang tersedia. Periksa batas dua kandidat. |
| 7 | Kenali ambiguitas | Dua akun memiliki objek bernama sama. Hentikan tindakan sampai tujuan diketahui. |
| 8 | Catat asumsi | Isi daftar asumsi dan ubah satu kondisi. Pisahkan asumsi yang belum terbukti dari hasil teramati. |
| 9 | Temukan kontradiksi | Berikan dua revisi dengan nilai berbeda. Rekonsiliasi sebelum memakai ulang atau menulis. |
| 10 | Ukur ketidakpastian | Periksa jumlah kesepakatan kedua model, frekuensi salah bersama, dan kasus yang membutuhkan tinjauan. |
| 11 | Bandingkan alat | Ubah prioritas biaya menjadi waktu. Jalur tanpa izin atau bukti tetap tidak boleh dipilih. |
| 12 | Kelompokkan pembacaan | Dua pembacaan independen boleh satu kelompok. Pisahkan dependensi dan semua penulisan. |
| 13 | Tangani kegagalan | Uji alat baca gagal, izin ditolak dan hasil tulis hilang. Hanya yang pertama boleh langsung memilih alternatif. |
| 14 | Berhenti saat cukup | Gunakan bukti terverifikasi dengan akun, tugas dan revisi sama. Untuk risiko kritis, minta bukti independen. |
| 15 | Prediksi biaya | Bandingkan perkiraan dengan penghitung aktual. Laporkan selisih waktu dan token secara terpisah. |
| 16 | Hubungkan bukti | Kaitkan setiap keluaran yang diminta dengan lokasi bukti yang bisa diperiksa ulang. |
| 17 | Verifikasi independen | Isi dua lokasi yang sama untuk hasil kritis. Pemeriksaan kedua harus tetap diminta. Tinjau independensi sumber secara manual. |
| 18 | Pelajari kegagalan | Kelompokkan kesalahan pada daftar tinjauan menurut penyebab dan simpan contoh minimal tanpa data pribadi. |
| 19 | Kenali data usang | Ubah cabang Git, revisi sumber, akun atau ID tujuan dan uji invalidasi. |
| 20 | Periksa kelengkapan | Hapus satu bukti penerbitan. Keluaran tetap belum lengkap meskipun perubahan lokal selesai. |
| 21 | Ukur per skill | Bandingkan sepuluh skenario milik tiap skill dan pisahkan kasus yang semestinya dialihkan. |
| 22 | Uji lintas model | Bekukan masukan, model dan katalog. Bandingkan peringkat pertama dan tiga teratas per bahasa. |
| 23 | Cek hasil pekerjaan | Gunakan repositori sementara, catatan izin, data waktu cache dan urutan persetujuan aset. Periksa juga kontrol negatif. |
| 24 | Cegah regresi | Jalankan suite, bandingkan laporan dan salinan paket. Pertahankan riwayat kegagalan untuk pengujian berikutnya. |
| 25 | Tutup siklus masukan | Tinjau kesalahan, perbaiki instruksi terkecil yang relevan, lalu nilai pada keluarga tugas baru sebelum merilis klaim peningkatan. |

## Praktik

~~~bash
python scripts/reading_plan.py mcp-workspace "phone controls" --depth deep
python scripts/task_plan.py --example | python scripts/task_plan.py
python -m unittest evals.test_precision
python evals/precision/run.py
~~~

`reading_plan.py` menyusun teks untuk aplikasi yang memuat instruksi sendiri. Batas lokal memakai perkiraan satu unit per tiga byte UTF-8. Jika tidak muat, simpan progres. Rujukan dipilih dari kata yang cocok pada indeks. Periksa saran sebelum membukanya. Host yang sudah memuat seluruh SKILL.md tidak otomatis menghemat token dari fungsi ini.

Untuk perencana lokal, tambahkan `changed` berisi ID sumber yang berubah, `depends_on` pada pengamatan, `failed` berisi jalur gagal dan `priority` bernilai `cost`, `time`, atau `tokens`. Tandai `denied`, `ambiguous` atau `conflict` jika relevan. Angka cadangan merupakan asumsi awal yang dapat ditimpa. Rencana tidak memberi izin atau mengirim operasi.

Untuk memeriksa bukti, fungsi `scripts.reading_plan.decide` menerima kamus hasil wajib dengan penanda kritis dan kamus catatan per hasil. Isi `verified`, `locator`, dan untuk hasil kritis `independent_locator`. Fungsi memeriksa struktur. Peninjau tetap harus membuka bukti dan menilai independensi. [Metode dan batas evaluasi](../../evals/precision/README.md).
