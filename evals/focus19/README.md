# Pemilihan alat dan verifikasi angka di v19.1.0

Untuk tugas hitung, gunakan data asli, pilih alat yang diizinkan, lalu cek kembali hasilnya. Dalam uji ini, kedua model mencapai 108/108 saat menulis kueri dengan panduan ringkas. Panduan ringkas saja belum memperbaiki hitungan tanpa alat dalam perbandingan berpasangan.

## Coba dari direktori repo

```powershell
Get-Content evals/focus19/example.json -Raw | python scripts/task_plan.py
Get-Content evals/focus19/example.json -Raw | python scripts/number_check.py --auto
```

[Contoh](example.json) memuat dua proporsi, 35/111 dan 80/111. Selisihnya dikalikan 100 menjadi **40,54 poin persentase** setelah pembulatan. Coba ganti nilai yang diajukan dari `"40.54"` menjadi `"41.10"` pada salinan masukan. Pemeriksa akan memberi status `reject` dan kode keluar 1. Tanpa `value`, status `computed` berarti angka baru dihitung dan belum dibandingkan dengan jawaban.

- [Perencana](../../scripts/task_plan.py) menerima nama skill dan daftar alat yang disediakan aplikasi. [Aturan](../../scripts/tool_policy.py) menyaring kemampuan yang relevan. Perencana mengecek izin, jenis tindakan, cakupan, revisi, kegagalan sebelumnya, batas waktu, biaya, dan sisa token untuk verifikasi. Jika tak ada pilihan yang sesuai, hasilnya `checkpoint`. Aplikasi tetap bertanggung jawab atas izin dan kebenaran metadata alat.
- Untuk menghindari salah tafsir kata kunci, tetapkan `calculation` ke `scalar` atau `aggregate` bila jenis hitungan sudah diketahui. Instruksi pendek hanya tersedia untuk satu skill pada tugas baca biasa. Risiko tinggi, konflik, atau kegagalan sebelumnya tetap memerlukan panduan lengkap.
- [Pemeriksa lokal](../../scripts/number_check.py) dengan `--auto` hanya menjalankan metode bawaan Decimal atau SQLite dalam memori. Tidak ada perintah pengguna yang dieksekusi. Gunakan `sum` atau `mean` dengan satuan yang konsisten, `percent` dengan pasangan pembilang dan penyebut (penyebut harus positif) serta satuan `%`, atau `change_pp` dengan dua pasangan dan satuan `pp`. SQLite hanya untuk jumlah dan rata-rata yang muat dalam bilangan bulat 64 bit setelah penskalaan.
- Masukkan bilangan bulat atau string desimal dengan maksimal 14 digit sebelum koma dan 6 digit setelah titik desimal. Maksimum 100.000 nilai. Hasil dibandingkan dengan perhitungan pecahan dari bilangan bulat berskala. Gunakan `places` dari 0 hingga 6 untuk pembulatan sekali di akhir, dengan nilai tengah dibulatkan ke angka genap terdekat. Tanpa aturan pembulatan, hasil harus tepat.
- [Pemeriksa bukti](../../scripts/verify_result.py) menghitung ulang dari berkas yang sidiknya terikat pada tinjauan independen. Aplikasi perlu menyuplai tinjauan tepercaya. Kecocokan aritmetika tidak menjamin populasi, periode, atau data sumber sudah benar.

## Cakupan 37 skill

[Matriks](decisions.json) memuat satu contoh pilihan alat per skill. Setiap skill menjalani 11 pemeriksaan sintetis, total **407 lulus**. Uji mencakup alat relevan melawan pilihan murah yang keliru, enam alasan penolakan, hasil numerik benar dan salah, agregasi SQLite dan penghentian saat izin ditolak. Ini mengukur perilaku aturan lokal. Mutu jawaban model diuji terpisah pada enam jenis hitungan.

Semua 37 berkas inti `skills/*/SKILL.md` lebih pendek dibanding [revisi sebelumnya](https://github.com/MeledakCik/skill-ai-deepresearch/tree/f17c4b2ee5045a04b469046aaf0598b896c5429e/skills). Jumlah karakter setelah normalisasi akhir baris turun dari 111.026 menjadi 102.176 atau sekitar 8%. Instruksi pencarian web umum dihapus dan tiap skill mendapat petunjuk sumber atau alat yang relevan.

## Hasil uji ulang

| Model dan metode | Tanpa panduan | Panduan ringkas | Selisih kasus tepat |
| --- | ---: | ---: | ---: |
| GPT-5.6-Luna langsung | 100/108 | 99/108 | −1 |
| GPT-6-Luna langsung | 44/108 | 44/108 | 0 |
| GPT-5.6-Luna dengan SQLite | 108/108 | 108/108 | 0 |
| GPT-6-Luna dengan SQLite | 90/108 | 108/108 | +18 |

Saat menghitung langsung, panduan mengubah empat jawaban GPT-5.6 menjadi benar dan lima menjadi salah. Untuk GPT-6, tujuh berubah menjadi benar dan tujuh menjadi salah. Pada [uji v19.0.0](../field19/README.md) dengan panduan lama, masing-masing mendapat 94 dan 37. Kedua uji berjalan pada waktu berbeda sehingga kenaikan dari skor lama tidak dapat diatribusikan hanya pada pemangkasan instruksi.

Teks panduan tambahan untuk 12 permintaan langsung berkurang dari 32.640 menjadi 3.356 karakter (89,7%). Total token termasuk konteks aplikasi tetap lebih tinggi daripada tanpa panduan, masing-masing 141.072 dibanding 140.424 serta 132.840 dibanding 132.165. [Laporan](report.json) memuat durasi serta token per kondisi. Biaya tagihan tidak tersedia.

Pada SQLite, seluruh selisih GPT-6 berasal dari [satu kueri](sql/gpt-6-luna/deps-base.json) yang meminta kolom di luar cakupan subkueri. [Kueri berpanduan](sql/gpt-6-luna/deps-guide.json) menghasilkan tiga angka yang sesuai pada semua 18 data dependensi. Penguji awal keliru menolak dua kueri GPT-5.6 karena SQLite melaporkan kolom kosong tanpa basis data untuk `COUNT(*)` pada hasil sementara. Setelah memperbaiki pemeriksa dan menambah [uji regresi](../test_field19.py), kami menilai ulang semua kueri asli tanpa mengubah jawaban model.

## Metode dan batas interpretasi

[108 kasus publik](../field19/cases.json) berasal dari satu proyek dan dipakai ulang untuk regresi. Ini bukan data uji baru yang dirahasiakan. Enam kelompok mencakup waktu CI, perubahan kode, dependensi, kompresi ZIP, anggaran konteks dan peringkat model. Setiap kondisi langsung memakai 12 permintaan berisi sembilan kasus. Pada kondisi SQL, model menerima skema dan pertanyaan lalu menulis enam kueri. Penguji lokal menjalankan setiap kueri pada 18 basis data sementara hanya baca. Token dan durasi SQL mencakup pembuatan kueri saja. Hasil dalam satu kelompok saling berkaitan.

Codex CLI menjalankan 72 permintaan sementara dengan tingkat penalaran rendah tanpa akses alat oleh model. Penguji memisahkan kedua metode secara sengaja. Perencana memilih instruksi SQL dari daftar alat yang disimulasikan. [Penilaian](../field19/score.py) membandingkan ketiga bilangan bulat dengan perhitungan Python tanpa identitas model atau kondisi. Setiap angka harus cocok. Uji ulang ini tidak mencakup eksekusi di sembilan aplikasi. [Bukti aplikasi](../field19/platforms.json) berasal dari v19.0.0.

## Reproduksi

Jalankan dari akar repo dengan Python 3.12. Dua perintah pertama memeriksa rekaman lokal tanpa memanggil model. Perintah terakhir memeriksa pemeriksa SQL dan hasil lama.

```sh
python evals/focus19/assess.py --routes
python evals/focus19/assess.py
python -m unittest evals.test_focus19 evals.test_field19
```

Untuk mengumpulkan hasil baru dengan akun Codex yang memiliki akses model, jalankan `python evals/focus19/collect.py gpt-5.6-luna --out review-local/focus-new` dan ulangi dengan `gpt-6-luna`. Pakai direktori baru agar rekaman lama tidak digunakan kembali. Langkah ini memakai kuota model dan hasil dapat berubah. Simpan keluaran mentah secara terpisah dari bukti rilis.
