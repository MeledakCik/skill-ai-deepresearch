# Irisan tiga daftar dan GPT-6 tanpa alat di v19.4.0

## Mulai dari satu contoh

> Hitung kode unik dari A = [“01”, “01”, “P”, “Z”, null], B = [“1”, “P”, “p”, “Z”], C = [“01”, “p”, “P”, “P”]. Abaikan null. Bedakan huruf besar dan kecil, serta pertahankan nol di depan. Tanpa alat, laporkan jumlah kode di ketiga daftar, tepat dua daftar, lalu minimal dua daftar.

| Kode | A | B | C | Jumlah daftar |
| --- | --- | --- | --- | ---: |
| 01 | ✓ | | ✓ | 2 |
| 1 | | ✓ | | 1 |
| P | ✓ | ✓ | ✓ | 3 |
| p | | ✓ | ✓ | 2 |
| Z | ✓ | ✓ | | 2 |

Jawabannya **1, 3, 4**. Kode P masuk sekali ke kelompok ketiga daftar. Kode 01, p, dan Z masuk kelompok tepat dua. Jumlah untuk minimal dua adalah 1 + 3 = 4. Irisan A dan B mencakup P serta Z. Jika C harus dikecualikan, hanya Z yang tersisa.

Jangan menjumlahkan begitu saja ukuran irisan A dengan B, B dengan C, dan A dengan C. Setiap kode yang ada di ketiga daftar akan terhitung tiga kali. Gunakan satu tanda keanggotaan per kode dan daftar. Jika “di dua daftar” belum jelas, tanyakan apakah kode yang ada di ketiga daftar ikut dihitung. Ikuti aturan pengguna untuk normalisasi dan nilai kosong.

## Menggunakan paket

Ke-37 skill berbagi aturan ini di `references/math.md`. Untuk tugas pendek, sebutkan kunci, kebijakan nilai kosong dan urutan hasil. Pertahankan baris berulang saat menghitung transaksi. Untuk himpunan, deduplikasi per daftar. Gunakan skema wajib hanya jika aplikasi membutuhkan bentuk tetap.

```powershell
Get-Content evals/overlap19/example.json -Raw | python scripts/task_plan.py
python scripts/reading_plan.py software-testing "Hitung irisan tiga daftar tanpa alat" --model gpt-6-luna --effort high
```

Perintah tersebut menyiapkan petunjuk lokal. Host tetap menentukan model dan tingkat penalaran. Untuk permintaan umum GPT-6 pada penalaran tinggi, perencana mengingatkan pemeriksaan tiap hasil terhadap data asli. Hanya tugas keanggotaan tiga daftar yang memperoleh pengingat khusus tentang irisan. Permintaan perbaikan bidang dan format tetap diutamakan. Status hasil hitungan manual tetap `unverified`.

Untuk satu kasus dengan 36–48 entri total, profil ringkas GPT-6 tinggi dapat menyarankan satu kasus per permintaan melalui `batch_unit` bernilai `case` dan `batch_size` bernilai 1. Pemilihan rentang ini mengikuti ukuran soal uji daftar panjang. Perencana tidak menjalankan permintaan tambahan. Di atas batas ini, periksa cakupan dahulu. Jika harus membagi data, pertahankan setiap kode beserta seluruh kemunculannya di A, B dan C dalam kelompok yang sama.

### Memeriksa jawaban secara terpisah

Jika pemeriksaan lokal diizinkan sesudah model menjawab, gunakan [data contoh](inputs.json).

```powershell
'{"demo":[1,3,4]}' | python scripts/counting.py demo --verify evals/overlap19/inputs.json
'{"demo":[1,4,3]}' | python scripts/counting.py demo --verify evals/overlap19/inputs.json
```

Contoh pertama cocok. Contoh kedua gagal pada posisi 2 dan 3. Pemeriksa `overlap` menerima tiga daftar string, mengabaikan null, dan membedakan kapitalisasi serta nol di depan. Susun `fields` sesuai permintaan lalu gunakan `--width` bila hasilnya berisi selain tiga angka.

| Pilihan bidang | Arti |
| --- | --- |
| `a_only`, `b_only`, `c_only` | Hanya satu daftar yang ditentukan |
| `ab_only`, `ac_only`, `bc_only` | Pasangan tanpa daftar ketiga |
| `ab`, `ac`, `bc` | Irisan pasangan termasuk anggota ketiga daftar |
| `abc` | Ada di ketiga daftar |
| `exactly_one`, `exactly_two`, `at_least_two` | Jumlah sesuai banyak daftar yang memuat kode |
| `union` | Semua kode unik |

## Hasil pengukuran

| Kelompok | Jumlah soal | Biasa | Panduan ringkas | Berubah benar | Berubah salah |
| --- | ---: | ---: | ---: | ---: | ---: |
| Irisan baru | 74 | 58 | 67 | 14 | 5 |
| ↳ Ketiganya, tepat dua, minimal dua | 37 | 32 | 35 | 5 | 2 |
| ↳ Keanggotaan eksklusif | 37 | 26 | 32 | 9 | 3 |
| Daftar panjang | 37 | 29 | 28 | 6 | 7 |
| Tiga daftar lama | 37 | 37 | 37 | 0 | 0 |
| Hitungan umum lama | 504 | 478 | 489 | 23 | 12 |
| ↳ Bagian proyek | 108 | 97 | 95 | 8 | 10 |
| Soal sesuai bidang | 37 | 35 | 35 | 1 | 1 |
| Batas nilai | 37 | 36 | 33 | 1 | 4 |

Baris bertanda ↳ sudah masuk ke baris induknya. Untuk 74 soal baru, skor naik dari 78,4% ke 90,5%. Jumlah angka tepat naik dari 199 ke 212 dari 222. Untuk 504 soal lama, perbaikan terbesar terjadi pada kode unik dua daftar, dari 23 ke 35 dari 36. Perhitungan pembulatan anggaran per berkas turun dari 18 ke 11 dari 18. Periksa khususnya apakah setiap komponen harus dibulatkan dahulu. Tidak ada perubahan jumlah soal lulus pada 37 soal bidang. Jumlah angka yang benar di sana turun dari 109 ke 108 dari 111.

**Ukuran kelompok.** Pada uji lanjutan berpanduan, pengiriman satu per satu memperbaiki tujuh jawaban daftar panjang dan memperburuk tiga. Skor naik dari 28/37 menjadi 32/37. Jumlah permintaan bertambah dari 13 ke 37 dan token tercatat dari 149.786 ke 403.399. Ini pemeriksaan eksplorasi setelah melihat hasil awal. Kebijakan menyarankan satu kasus ditetapkan setelah pengukuran.

**Format.** Pada 37 soal tiga daftar lama, teks panduan lama v19.3 menghasilkan 28/37 tanpa skema wajib dan 14/37 ketika aplikasi mewajibkan skema. Teks permintaan identik, termasuk permintaan JSON. Kelima respons pada setiap kondisi diterima. Keduanya terpisah dari hasil 37/37 untuk permintaan biasa dan panduan ringkas baru. Percobaan ini menunjukkan bahwa format yang sah belum menjamin isi yang tepat.

**Kelengkapan.** Ada 225 respons akhir, termasuk pengukuran format dan satu per satu. Lima permintaan awal terputus tanpa jawaban dan diulang dengan masukan yang sama. Semua respons akhir diterima. Hasil yang salah tetap masuk skor.

## Rancangan dan keterbatasan

- Model `gpt-6-luna` pada penalaran tinggi menjawab melalui Codex CLI. Pada perbandingan utama, soal, data, urutan keluaran, ukuran kelompok dan tingkat penalaran sama. Kedua sisi meminta JSON melalui teks. Hanya sisi berpanduan menerima petunjuk tambahan. Urutan kondisi bergantian. Tidak ada kunci jawaban atau hitungan awal yang dikirim.
- Seluruh [74 kasus baru](holdout.json) dibekukan sebelum pengubahan petunjuk. Soal berbahasa Indonesia menguji ketiga daftar, tepat dua, minimal dua. Soal bahasa Inggris menguji pasangan eksklusif, hanya C, dan tepat satu. Tiap skill dipasangkan dengan satu soal dari masing-masing kelompok. Nama skill tidak dikirim sebagai sinyal. [37 kasus daftar panjang](long.json) ditambahkan kemudian sebagai tantangan terpisah dengan unit per bidang dan petunjuk yang sama.
- Uji ulang memakai 504 kasus terdahulu, termasuk 108 kasus proyek, ditambah 37 soal bidang, 37 soal batas, dan 37 soal tiga daftar lama. Total 726 ID berbeda. Percobaan format dan pengiriman satu per satu memakai ulang soal yang sudah ada. Angka per bidang hanya mengukur contoh hitungan yang diuji. Seluruh alur kerja atau aplikasi tidak dijalankan oleh benchmark ini.
- Setiap respons harus memuat seluruh ID tepat sekali dan tiga bilangan bulat berurutan per kasus. Ketiga nilai harus tepat agar soal lulus. Format salah atau aktivitas tak terduga menggagalkan satu respons penuh. Percobaan yang terputus tanpa hasil dicatat dan boleh diulang. Pemeriksa terpisah menghitung jawaban lewat operasi himpunan, sedangkan pemeriksa dalam paket memakai tujuh kelompok keanggotaan.
- [Laporan](report.json) menyimpan perubahan per pasangan, angka per posisi, waktu dan token. [Rekaman](runs) menyimpan nilai dan sidik permintaan. Token mencakup konteks aplikasi. Waktu dihitung sebagai jumlah durasi permintaan termasuk percobaan ulang. Tidak tersedia tagihan dan sebagian permintaan gagal tidak memiliki angka token.
- Setiap kondisi diuji sekali. Soal sintetis, pengelompokan respons dan variasi hasil model membatasi generalisasi. Hasil di sini tidak menjamin kenaikan akurasi untuk data baru.

## Memutar ulang penilaian

Pemeriksaan berikut berlangsung lokal dan tidak memanggil model.

```powershell
python -B evals/overlap19/score.py
python -B -m unittest evals.test_overlap19
```

Pengukuran baru membutuhkan akun dengan akses model dan menggunakan kuota. Gunakan folder baru untuk menjaga rekaman lama.

```powershell
python -B evals/overlap19/collect.py --out review-local/ulang
python -B evals/overlap19/long_lists.py --out review-local/ulang/long
python -B evals/overlap19/long_lists.py --single --out review-local/ulang/single
python -B evals/overlap19/ablation.py --out review-local/ulang/schema
python -B -c "from evals.overlap19.score import report,Path,json; print(json.dumps(report(Path('review-local/ulang')),indent=2))"
```
