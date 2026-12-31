# Hitung bersyarat dan data unik di v19.3.0

## Memilih cara menjawab

Untuk soal singkat, tulis satuan, batas, arti nilai kosong, dan urutan hasil. Hitung baris berulang setiap kali muncul bila yang ditanya jumlah baris. Jika yang diminta jumlah kode unik, pertahankan huruf besar dan nol di depan lalu tandai keanggotaan tiap kode sekali per daftar. Tanyakan kembali bila pengertian kunci atau aturan pengecualian bisa mengubah hasil.

> Tanpa alat, hitung nilai aktif di bawah 0, dari 0 sampai 3 termasuk kedua batas, lalu di atas 3. Abaikan nilai kosong. Data aktif adalah −1, 0, 0, 3, kosong, dan 4. Ada satu nilai nonaktif sebesar 5.

Hasilnya **1, 3, 1**. Lima nilai memenuhi syarat. Dua baris bernilai nol tetap dihitung. Periksa kelompok tengah dengan mengurangi kelompok bawah dan atas dari lima.

Untuk daftar, coba [data contoh](inputs.json). Kode `01` dan `1` hanya ada di A. Kode `P` ada di A, B dan C. Kode `p` ada di B dan C. Jumlah kode yang hanya di A, di A sekaligus B, dan di setidaknya dua daftar adalah **2, 1, 2**. Tiga jumlah ini saling tumpang tindih sehingga tidak boleh dijumlahkan untuk mencari banyak kode unik.

### Memakai format tetap

Contoh PowerShell berikut menyiapkan panduan. Host meneruskan pertanyaan, data dan `instructions` ke model. Pasang `response_schema` pada opsi keluaran terstruktur host bila tersedia. Perencana lokal tidak mengirim data atau memanggil model.

```powershell
Get-Content evals/count19/example.json -Raw | python scripts/task_plan.py
python scripts/counting.py ujiA --width 3
'{"ujiA":[2,1,2]}' | python scripts/counting.py ujiA --validate
```

Gunakan `without_tools: true` atau tulis permintaan menghitung tanpa alat. `case_ids` dan `answer_width` bersifat opsional dan harus berpasangan. ID harus unik dan setiap kasus memiliki 1 sampai 32 bilangan bulat. Untuk jawaban bebas, hilangkan keduanya. Pemeriksaan format menolak ID ganda, ID yang hilang, bidang tambahan, pecahan dan boolean. Status `unverified` berarti nilai masih belum terverifikasi. Jangan mengisi data yang hilang dengan nol. `unclear_key`, `unclear_bounds` atau `unclear_nulls` menghentikan hitungan sampai arti data jelas.

Jika diizinkan memeriksa **setelah** model menjawab, jalankan perhitungan terpisah berikut.

```powershell
'{"ujiA":[2,1,2]}' | python scripts/counting.py ujiA --verify evals/count19/inputs.json
'{"ujiA":[2,2,1]}' | python scripts/counting.py ujiA --verify evals/count19/inputs.json
```

Contoh kedua memberi kode keluar 1 dan menandai posisi 2 dan 3. Pemeriksa terbatas pada dua definisi tadi. Untuk interval, gunakan masukan seperti `{"method":"bands","lower":0,"upper":3,"cases":{"ujiA":[[true,-1],[true,0],[true,0],[true,3],[true,null],[true,4],[false,5]]}}`. Untuk tiga daftar, gunakan `method` bernilai `membership` seperti pada contoh. Pencocokan hanya membuktikan kesesuaian dengan masukan tersebut. Pastikan sumber dan makna data secara terpisah.

Pilih `count_variant` bernilai `bands` dengan `math_method` bernilai `classify` atau `membership` dengan `sets` hanya untuk definisi dan urutan tiga hasil di atas. Kirim satu kasus per permintaan pada kedua varian ini. Untuk banyak kasus, gunakan mode umum atau pisahkan jika anggaran cukup. Tidak ada pemanggilan per kasus secara otomatis.

## Hasil uji GPT-6

Model `gpt-6-luna` pada Codex CLI, tanpa alat untuk menjawab. Angka menunjukkan kasus yang ketiga hasilnya tepat, dalam urutan yang diminta. Kolom biasa dan panduan memakai tingkat penalaran yang sama. Permintaan biasa sudah menyebut bentuk JSON. Kondisi panduan menambahkan arahan sesuai tugas sekaligus skema keluaran wajib. Uji ini tidak memisahkan pengaruh kedua perubahan.

| Kelompok | Kasus | Tinggi biasa | Tinggi panduan | Rendah biasa | Rendah panduan |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uji ulang | 504 | 486 | 469 | 324 | 350 |
| Proyek | 108 | 93 | 90 | 45 | 53 |
| Bersyarat | 126 | 122 | 112 | 69 | 78 |
| Data unik | 54 | 50 | 48 | 12 | 23 |
| Soal sesuai bidang | 37 | 36 | 35 | 24 | 33 |
| Batas baru | 37 | 36 | 35 | 11 | 13 |
| Tiga daftar baru | 37 | 26 | 2 | 2 | 1 |

Kelompok bersyarat, unik dan proyek merupakan bagian dari 504 kasus. Uji ulang itu terdiri dari 108 kasus proyek dan 396 contoh sintetis. Sebanyak 72 kasus yang dahulu disisihkan sudah pernah dipakai. Sebuah percobaan awal memakai ulang 12 kasus perbandingan skor bahasa Inggris dan tidak dihitung sebagai putaran tambahan.

Pada penalaran rendah, panduan membantu pada hitung bersyarat dan data unik dalam uji ulang. Pada penalaran tinggi, skor utama justru turun. Untuk kebutuhan ketepatan umum, gunakan permintaan singkat pada penalaran tinggi. Pilih skema tetap bila aplikasi memerlukannya. Jika host menentukan `model` sebagai `gpt-6-luna` dan `effort` sebagai `high`, perencana memberi profil `plain` untuk permintaan umum. Profil ini mengingatkan urutan hasil tanpa petunjuk operasi. Permintaan format, aturan khusus atau perbaikan angka tetap diutamakan. Pilihan profil ini dibuat setelah evaluasi. Skor di atas mengukur dua kondisi uji, bukan pengujian baru atas kebijakan pemilihan profil. Tidak ada pengalihan tingkat penalaran atau perubahan model otomatis.

### Format dan kelengkapan

| Penalaran dan data | Respons biasa diterima | Respons panduan diterima | Pasangan sah | Tepat biasa | Tepat panduan |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tinggi, 504 lama | 44/45 | 43/45 | 474 | 465 | 460 |
| Rendah, 504 lama | 43/45 | 45/45 | 480 | 324 | 333 |
| Tinggi, 37 bidang | 5/5 | 5/5 | 37 | 36 | 35 |
| Rendah, 37 bidang | 4/5 | 5/5 | 30 | 24 | 28 |
| Tinggi, 74 baru | 9/10 | 9/10 | 58 | 57 | 37 |
| Rendah, 74 baru | 10/10 | 10/10 | 74 | 13 | 14 |

Satu permintaan menghasilkan beberapa jawaban. Format salah atau kejadian CLI yang tidak diizinkan menggagalkan satu kelompok penuh. Tabel utama mempertahankan semua kasus tersebut di penyebut. Kolom pasangan sah hanya menghitung kasus ketika kedua respons diterima. Ini analisis tambahan yang mengecualikan kegagalan. Kejadian yang ditolak mencakup `error` dari CLI dan rekaman awal tanpa rincian jenis kejadian. Penyebab kejadian awal tidak dapat dipastikan. Permintaan yang putus tanpa hasil disimpan dalam berkas `.failures` dan diulang. Jawaban salah, format salah dan kejadian yang ditolak tidak diulang.

### Cakupan dan biaya

- Ada satu soal khusus per skill. Arahan bidang memakai pemeriksaan angka untuk skill itu. Model hanya menerima teks yang dipilih untuk soal hitung. Ini tidak mengukur keberhasilan menyeluruh dalam pekerjaan pengguna.
- [74 kasus baru](new.json) dibekukan sebelum pengujian dan diperiksa lewat [sidik berkas](new.sha256). Tiap skill dipasangkan dengan dua contoh sintetis untuk cakupan. Nama skill tidak dikirim pada dua kelompok baru. Keduanya menguji aturan hitung bersama.
- Setelah melihat hasil rendah, kami memakai kembali 74 kasus itu satu per satu dengan petunjuk lebih spesifik pada penalaran rendah. Batas nilai naik dari **13 ke 20 dari 37**, tiga daftar dari **1 ke 12 dari 37**. Dua respons tunggal ditolak. Ini pengujian eksplorasi pada data yang sudah dilihat. Ukuran kelompok dan petunjuk sama-sama berubah.
- Jumlah permintaan berpanduan untuk 74 kasus naik dari 10 menjadi 74. Token masukan dan keluaran tercatat naik dari 110.944 menjadi 762.357 termasuk konteks host. Waktu permintaan dijumlahkan dari 62,1 menjadi 754,4 detik. Pekerjaan berjalan paralel sehingga durasi ini berbeda dari waktu tunggu pengguna. Penggunaan token sebagian permintaan gagal tidak tersedia. Tidak ada data tagihan.
- Satu pengamatan per kondisi dan pertanyaan. Hasil dalam satu permintaan dapat saling terkait. Tidak ada jaminan kenaikan akurasi pada tugas baru, aplikasi lain atau model lain.

## Memeriksa bukti

[Laporan angka](report.json) memuat hasil per kelompok, per soal bidang, perubahan per pasangan, token, waktu, dan pemeriksaan format. [Rekaman](runs) menyimpan nilai, metadata dan sidik prompt. Kunci jawaban dihitung oleh pemeriksa di luar sesi model. Pemeriksa data baru menggunakan operasi himpunan dan komplemen terpisah dari penghitung dalam paket.

```powershell
python -B evals/count19/score.py
python -B -m unittest evals.test_count19
```

Untuk pengukuran baru gunakan folder kosong dan akun Codex yang memiliki akses model. Perintah ini melakukan permintaan model berbayar atau memakai kuota. Uji standar di atas berjalan lokal.

```powershell
python -B evals/count19/collect.py --effort high --out review-local/retest/high
python -B evals/count19/collect.py --effort low --out review-local/retest/low
python -B evals/count19/collect.py --effort low --single --out review-local/retest/single
python -B -c "from evals.count19.score import report,Path,json; print(json.dumps(report(Path('review-local/retest')),indent=2))"
```
