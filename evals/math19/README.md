# Hitung tanpa alat di v19.2.0

## Cara mencoba

Contoh permintaan untuk skill Business Intelligence

> Hitung saldo bersih tanpa alat. Pemasukan 325 dan 275, pengeluaran 125 dan 75. Laporkan pemasukan, pengeluaran, dan saldo dalam urutan itu. Periksa kembali setiap angka.

Acuannya adalah 600, 200 dan 400. Periksa saldo dengan menambahkan kembali biaya ke saldo akhir. Ini adalah pemeriksaan konsistensi. Untuk keputusan penting, gunakan bukti dari pihak atau proses terpisah.

Dari direktori repo, jalankan salah satu contoh berikut di PowerShell dengan Python 3.12.

```powershell
python scripts/reading_plan.py business-intelligence "Hitung persentase tanpa alat"
Get-Content evals/math19/example.json -Raw | python scripts/task_plan.py
Get-Content evals/math19/example.json -Raw | python scripts/workflow.py
```

Perencana Python memilih instruksi. Saat menjawab soal, model tidak diberi alat untuk menjalankan kode atau mencari data. Angka di atas merupakan jawaban acuan bagi pembaca. Model tidak menerima kunci saat diuji.

- [Contoh perbaikan](example.json) menandai biaya sebagai keliru. Karena saldo bergantung pada biaya, perencana meminta pemeriksaan ulang untuk `cost` dan `net` saja. Jika salah satu masih bermasalah setelah satu perbaikan, proses berhenti di `checkpoint`.
- `without_tools: true` mengaktifkan rencana hitung manual. Perintah yang secara jelas meminta perhitungan tanpa alat juga dikenali dalam bahasa Indonesia atau Inggris. Nama operasi eksplisit pada `math_method` mengalahkan pencocokan kata kunci. Contoh pilihan meliputi `sets`, `classify`, `round`, `balance`, `ratio`, `stats`, `units`, `locale`, `product`, `division`, dan `sum`.
- Tugas yang berisiko tinggi, memiliki konflik bukti, atau melampaui batas masukan tidak mendapatkan jalan pintas lewat hitungan manual. Gunakan `unknown_base`, `unclear_units`, atau `missing_inputs` bila konteks aplikasi menunjukkan ketidakjelasan. `draft` dan `await_review` tetap belum terverifikasi. Permintaan yang ditolak tidak boleh dialihkan menjadi operasi lain.
- Profil standar adalah `compact`. Profil `audit` menambahkan pemeriksaan tiap kolom. Pemilihan profil spesifik model hanya aktif bila `math_profile` bernilai `experiment`. Uji di sini menggunakan compact untuk GPT-5.6-Luna dan audit untuk GPT-6-Luna. Batas 3 atau 5 baris per kelompok dalam saran perencana adalah heuristik. Uji jumlah *kasus per permintaan* di bawah mengukur hal berbeda.

## Hasil berpasangan

| Model | Kondisi | Kasus tepat / 504 | Angka tepat / 1.512 | Total token | Token per kasus tepat |
| --- | --- | ---: | ---: | ---: | ---: |
| GPT-5.6-Luna | Dasar | 464 | 1.444 | 512.049 | 1.103,6 |
| GPT-5.6-Luna | Compact | 486 | 1.488 | 513.959 | 1.057,5 |
| GPT-6-Luna | Dasar | 328 | 1.201 | 490.546 | 1.495,6 |
| GPT-6-Luna | Audit | 328 | 1.199 | 493.159 | 1.503,5 |

Pada GPT-5.6-Luna, 31 kasus membaik dan 9 memburuk. Perbandingan skor naik dari 25 ke 35 dari 36 dan penghitungan kode unik dari 24 ke 34. Konversi durasi naik dari 34 ke 36. Tambahan 22 kasus tepat berasal dari data sintetis. Total token naik sekitar 0,4%, sedangkan token per kasus tepat turun 4,2%. Pada GPT-6-Luna, 45 kasus membaik dan 45 memburuk. Dua angka lebih sedikit cocok dengan acuan. Konsumsi token per kasus tepat naik sekitar 0,5%.

| Sumber | GPT-5.6 dasar | GPT-5.6 panduan | GPT-6 dasar | GPT-6 panduan |
| --- | ---: | ---: | ---: | ---: |
| Proyek, 108 | 93 | 93 | 48 | 47 |
| Sintetis, 324 | 299 | 321 | 223 | 220 |
| Cadangan sintetis, 72 | 72 | 72 | 57 | 61 |
| Soal terpisah per skill, 37 | 32 | 29 | 26 | 23 |

Khusus proyek, hasil berpanduan sebelumnya adalah 99/108 untuk GPT-5.6 dan 44/108 untuk GPT-6. Kondisi dasar juga berubah antara rilis. Pengulangan ini belum membuktikan kenaikan pada pekerjaan proyek. GPT-6 pada tingkat penalaran sedang mencapai 56 tanpa panduan dan 49 dengan panduan dari 108 kasus. Token per kondisi berturut-turut 134.247 dan 133.259. Percobaan tambahan ini dijalankan terpisah setelah melihat hasil utama.

Pada pengujian per skill, satu respons dengan format tidak valid menggagalkan tujuh soal GPT-5.6 dengan panduan. Pada GPT-6 ini terjadi pada kelompok yang sama di kedua kondisi. Skor dihitung tanpa mencoba ulang jawaban yang salah. Karena hasil beragam, profil menurut model tetap bersifat eksperimen. Jangan jadikan skor gabungan sebagai jaminan untuk skill tertentu.

Pada uji privat, 60 dari 72 jawaban per model dapat dinilai. GPT-5.6 menjawab 60 dengan tepat dan GPT-6 menjawab 44. Semua 16 jawaban GPT-6 yang salah memiliki keyakinan yang dilaporkan minimal 90%. Abaikan keyakinan sebagai pengganti bukti. Respons yang tidak valid tetap dilaporkan dan tidak dimasukkan ke skor Brier.

## Interpretasi

Satu contoh dengan tiga jawaban integer lulus jika ketiganya tepat. Jika format satu respons tidak sesuai, seluruh kasus di dalam respons tersebut gagal. Perhitungan akurasi per angka memasukkan kegagalan format ke penyebut. Laporan memisahkan pergeseran urutan, tanda, selisih satu, kesalahan satu angka, kesalahan beberapa angka, dan format tidak valid. Kategori tersebut menggambarkan keluaran yang terlihat. Penyebab internal kesalahan model tidak diketahui.

[Perbandingan utama](report.json) terdiri dari 504 masukan yang sidiknya dibekukan sebelum pengumpulan. Sebanyak 108 kasus mengulang [data proyek](../field19/README.md) untuk regresi. Sebanyak 396 kasus sintetis terdiri dari 11 kelompok × 3 bahasa × 12 kasus. Dua kelompok berisi 72 soal stok dan rata-rata tertimbang disisihkan dari penyetelan. Setelah publikasi, gunakan soal baru untuk pengujian tertutup. Skor berbahasa Inggris juga memuat kasus proyek, sehingga perbedaan bahasa tidak bisa diisolasi dari perbedaan soal.

[Pengumpul](collect.py) menjalankan Codex CLI dalam sesi sementara tanpa memori, subagen, pencarian, atau konfigurasi pengguna. Setiap kondisi utama berisi 12 permintaan atas data proyek dan 33 permintaan sintetis per model. Urutan kondisi bergantian. Kondisi dasar dan berpanduan memakai masukan dan tingkat penalaran rendah yang sama. Eksperimen tambahan GPT-6 mengulang 108 kasus proyek pada tingkat sedang. Penilai Python membandingkan angka dengan perhitungan terpisah tanpa menerima nama model atau kondisi saat memberi nilai. Sidik permintaan, versi aplikasi, jumlah token masukan dan keluaran, serta waktu per respons tercatat. Durasi mencakup waktu tunggu layanan dan beberapa permintaan berjalan bersamaan. Jumlah durasi bukan waktu kalender. Tagihan tidak tersedia.

Untuk menilai konsistensi, dua permintaan berpanduan memakai awalan data yang identik pada ukuran 1, 3, 5, 9 dan 12. Satu rekaman 12 kasus berasal dari uji utama. Pengulangan lain tidak menambah penyebut. Percobaan ini terbatas pada satu jenis perbandingan skor, sehingga belum menentukan ukuran kelompok optimal untuk semua tugas.

| Kasus per permintaan | GPT-5.6 uji 1 / uji 2 | GPT-6 uji 1 / uji 2 |
| ---: | ---: | ---: |
| 1 | 1 / 1 | 0 / 1 |
| 3 | 3 / 3 | 0 / 2 |
| 5 | 4 / 5 | 0 / 1 |
| 9 | 9 / 8 | 0 / 1 |
| 12 | 12 / 11 | 2 / 4 |

Setiap sel memuat dua jumlah jawaban benar. Ukuran kecil tidak menjamin jawaban yang konsisten. Pada 12 kasus, 11 jawaban GPT-5.6 identik dan tidak ada jawaban GPT-6 yang identik. Durasi dan token hanya mencakup rekaman yang dinilai. Pengumpul paralel tambahan dihentikan saat mencapai bagian ulangan yang juga dijadwalkan pengumpul utama.

## Pemeriksaan terpisah

- [37 soal bidang](domain.py) memakai satu tugas sederhana per skill. Pada kondisi berpanduan, model menerima petunjuk alat dan pemeriksaan angka khusus bidang. Hasil [per skill](domain.json) mencatat 0–3 angka tepat. Satu contoh tidak cukup untuk menilai keseluruhan kompetensi skill.
- [1.110 pemeriksaan lokal](controls.py) mencakup 11 pemeriksaan rute dan aritmetika v19.1 serta 19 pemeriksaan pemilihan metode dan batas penggunaan per skill. Ini mengukur perilaku program, terpisah dari respons model.
- [Kalibrasi](calibration.json) menggunakan 72 masukan sintetis privat tambahan yang berbeda dari 504 masukan utama. Model melaporkan tingkat keyakinan untuk ketiga angka sekaligus. Rata-rata keyakinan dan skor Brier dihitung hanya untuk respons berformat valid. Skor Brier adalah rata-rata kuadrat selisih probabilitas dengan kejadian benar (1) atau salah (0). Data mentah berada di direktori lokal yang diabaikan Git. Ringkasan publik tidak cukup untuk mereproduksi angka privat tanpa masukan dan respons tersebut.
- [Versi sebelumnya](../focus19/README.md) tetap menjadi sumber eksperimen SQL v19.1.0. Riwayat sembilan aplikasi berasal dari v19.0.0. Pengujian saat ini tidak mengulang tugas pada sembilan platform.
- Jumlah karakter pada instruksi hasil perencana untuk tugas `Review evidence` di seluruh 37 skill turun dari 80.134 ke 58.770 pada mode cepat dan dari 84.094 ke 62.730 pada mode standar dibanding [v19.1.0](https://github.com/MeledakCik/skill-ai-deepresearch/tree/854bdbec744477faed07efc9bdce8be7e82e9197). Mode ini melewati metadata penemuan dan petunjuk angka yang tidak relevan. Total karakter berkas inti turun dari 102.176 ke 101.788. Pengukuran memakai akhir baris LF. Angka ini tidak mengukur penghematan token pada API.

## Reproduksi dan batas rilis

Dari akar repo dengan Python 3.12, nilai ulang rekaman publik tanpa memanggil model.

```sh
python evals/math19/score.py
python evals/math19/context.py
python evals/math19/domain.py --out evals/math19/domain-runs
python -m unittest evals.test_math19
```

Untuk pengumpulan baru, gunakan direktori kosong. Langkah berikut memakai kuota Codex dan membutuhkan akses kedua model. Ulangi dua perintah pertama dengan `gpt-5.6-luna`, kemudian jalankan percobaan tingkat sedang dan perbandingan.

```sh
python evals/math19/collect.py gpt-6-luna --out review-local/new-run
python evals/math19/domain.py --model gpt-6-luna --out review-local/new-domain
python evals/math19/collect.py gpt-6-luna --project-medium --out review-local/new-run
python evals/math19/score.py --folder review-local/new-run --compare evals/math19/report.json
```

Perbandingan keluar dengan kode 1 bila jumlah kasus atau angka tepat dengan panduan turun pada salah satu kelompok proyek, sintetis, atau cadangan. Tinjau perubahan berpasangan, biaya token per jawaban benar, kesalahan format, serta variasi ulangan sebelum mengaktifkan konfigurasi baru. CI memeriksa rekaman tetap dan tidak mengirim permintaan berbayar.

Untuk kalibrasi, jalankan `python evals/math19/calibration.py --freeze` lalu `--model` untuk masing-masing model dan terakhir jalankan tanpa opsi untuk mencetak ringkasan. Instalasi baru menghasilkan data privat berbeda. Simpan folder aslinya jika perlu menilai ulang percobaan yang sama.
