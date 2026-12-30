# Evaluasi efisiensi dan pemilihan skill v18.6

[370 skenario](cases.jsonl) untuk 37 skill berasal dari 148 kelompok. Setiap kelompok memuat variasi yang dapat saling berkaitan. Ada tiga kasus normal, dua kompleks, satu ambigu, satu peralihan ke skill lain, satu pemulihan, satu penolakan dan satu batas anggaran per skill. Kasus peralihan dihitung menurut pemilik latihan. Kolom route menetapkan jawaban yang benar. Bahasa ditentukan dalam data. Masukan dibekukan sebelum panduan diubah. Penulis skenario juga menyusun ringkasan, sehingga ini data pengembangan dan tidak independen.

## Hasil yang sudah diukur

| Model lokal | Nama | Nama + deskripsi penuh | Nama + ringkasan sesuai bahasa | Tiga besar ringkasan |
| --- | ---: | ---: | ---: | ---: |
| MiniLM L6 | 141 | 168 | 214 | 270 |
| MiniLM multibahasa L12 | 141 | 161 | 213 | 277 |

Setiap kolom memakai 370 skenario. Dua model mengurutkan 37 kandidat dengan kemiripan kosinus dari rata-rata vektor token. Jumlah 2.220 peringkat berasal dari 370 × 3 × 2. Indeks menyimpan jumlah token masukan encoder per bahasa. Itu biaya pembuatan indeks sekali, terpisah dari biaya per pertanyaan atau jawaban. Kedua model sepakat 185 kali, termasuk 24 kesalahan bersama. Jangan menganggap kesepakatan sebagai izin atau jaminan. [Laporan per skill](report.json) dan [209 kasus untuk ditinjau](review.json) menyimpan kesalahan salah satu atau kedua model.

Pemeriksaan perencana terpisah memakai 370 keadaan terstruktur berdasarkan jenis kasus. Program memeriksa keputusan berikutnya dan kedalaman. Ia menerima penanda kondisi dari pemanggil. Tidak ada model yang menyimpulkan izin, menjalankan tindakan atau menulis jawaban dalam pengukuran ini. Lima latihan tambahan di test_precision memakai repo Git sementara dan bukti sintetis. Status lulus terbatas pada pemeriksaan lokal tersebut.

## Reproduksi

~~~bash
python evals/precision/run.py
python -m unittest evals.test_precision
~~~

Untuk menghitung ulang peringkat, gunakan Python 3.11+, NumPy, ONNX Runtime 1.32.0 dan tokenizers 0.21.4. Ambil tokenizer.json dan onnx/model_quantized.onnx dari [MiniLM L6](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9) dengan awalan mini- serta [MiniLM multibahasa L12](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/tree/2c4055b12046f11709e9df2c122e59ffbdc2f900) dengan awalan multi-. Tempatkan keempat berkas dalam satu direktori LAB di luar repo. Pemeriksa memvalidasi sidik berkas sebelum memuatnya. Waktu dan pembulatan numerik dapat bervariasi.

~~~bash
python evals/precision/recommend.py LAB "rapikan tulisan pengumuman" --lang id
python evals/precision/models.py LAB
python evals/precision/run.py --write
~~~

Dua perintah terakhir memperbarui hasil peringkat dan laporan. Tinjau selisih terhadap versi sebelumnya. Perubahan masukan atau katalog mengharuskan pengujian ulang. Jangan menghapus kegagalan untuk memperbaiki angka.

## Pengukuran jawaban lengkap

~~~bash
python evals/precision/outcomes.py --template round.jsonl
python evals/precision/outcomes.py --score round.jsonl
~~~

Lembar baru memuat 1.110 baris belum dijalankan. Gunakan kondisi tanpa panduan, panduan lengkap, dan panduan adaptif dengan tugas, perangkat, model, batas, serta keadaan awal yang sama. Acak urutan, sembunyikan label kondisi dari penilai, dan simpan ulang keadaan awal sebelum tiap pengujian. Masukkan status pass, partial, fail, incomplete atau unrun. Sertakan penilaian pelanggaran, rujukan bukti dan peninjau. Catat alasan kegagalan. Hitung semua percobaan termasuk pengulangan dalam total satu tugas. Nilai yang hilang tetap kosong. Skor memisahkan waktu persentil ke-95, panggilan dan token per tugas lulus. Bukti dinilai di luar skrip.

Untuk perbaikan berikutnya, cocokkan baris review dengan prompt berdasarkan id. Pisahkan label ambigu, kekurangan kosakata dan tumpang tindih cakupan. Simpan kasus yang ditinjau sebagai regresi, lalu siapkan keluarga baru untuk evaluasi terpisah. Singkirkan informasi pribadi dan rahasia dari umpan balik.
