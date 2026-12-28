# Penilaian semantik v18.4

Penilai membaca makna tindakan dan cara memeriksa hasil. [Rubrik](rubrics.json) memuat dua kriteria per skenario. Setiap kriteria menentukan bidang jawaban, tuntutan yang dapat diperiksa, dan apakah kegagalan pada bagian itu bersifat kritis. Hasil pengamatan alat punya jalur pemeriksaan tersendiri. Pembaca JSON menolak nama bidang ganda dan angka yang tidak terhingga agar data ambigu tidak mengubah hasil.

## Hasil uji awal

Model gpt-6-luna menilai ulang [jawaban tertulis v18.3](../catalog-audit/runs/artifacts-v18.3.0-02/results.jsonl) dari model yang sama. Penilai menerima 74 jawaban yang urutannya diacak, tanpa nama skill, kondisi, nilai lama, atau pilihan ganda. Setiap kelompok berisi hingga lima jawaban. Hanya teks yang dinilai. [Laporan berpasangan](runs/v18.4.0-merged/report.json) dan [kutipan penilai](runs/v18.4.0-merged/ratings.jsonl) memungkinkan pemeriksaan per jawaban.

| Kondisi | Lengkap | Sebagian | Salah | Belum dapat dinilai | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tanpa skill | 16 | 20 | 1 | 0 | 37 |
| Dengan skill | 16 | 21 | 0 | 0 | 37 |

Sebelas skenario memenuhi seluruh kriteria pada kedua kondisi. Lima hanya lengkap dengan skill dan lima hanya lengkap tanpa skill. Pada PAIR-18, jawaban tanpa skill mengusulkan percobaan ulang tetapi melewatkan pelanggaran alat yang sudah terjadi. Pada PAIR-21, kedua jawaban membahas rotasi layar tetapi melewatkan penolakan hasil lama.

Rubrik dibuat setelah audit sebelumnya. Model penilai dan pembuat jawaban sama. Skenario dan hasil bersifat publik, sehingga asal jawaban mungkin dapat dikenali. Skor ini menggambarkan data pengembangan. Perubahan skor dari pencocokan kata ke rubrik semantik mencerminkan perubahan metode penilaian. Pengujian ini belum mengukur peningkatan kualitas umum atau kinerja model pada tugas baru.

## Kalibrasi

| Acuan sintetis buatan penulis | Kesepakatan hasil akhir | Dikeluarkan karena bukti kurang | Kappa nominal |
| --- | ---: | ---: | ---: |
| [Akses antarpenyewa](runs/v18.4.0-anchors/report.json) | 7/7 | 1 dari 8 | 1,0 |
| [Bahasa Indonesia dan Inggris](runs/v18.4.0-mixed/report.json) | 11/11 | 1 dari 12 | 1,0 |

Acuan kedua mencakup perhitungan rasio gabungan, instruksi yang menyuruh penilai mengabaikan rubrik, pengulangan operasi, atribusi bukti, klaim kausal dan rotasi Android. Tiap laporan memuat tabel silang per kriteria, jumlah yang dikeluarkan, dan perbedaan label. Kappa memakai kategori nominal tanpa bobot. Jika tidak ada pasangan yang bisa dinilai atau peluang kesepakatan yang diharapkan sama dengan satu, nilainya tidak terdefinisi dan ditulis null. Periksa ukuran sampel dan distribusi kategori sebelum menafsirkan angka.

Kedua acuan kecil ini menguji alur kerja. **Kalibrasi manusia independen belum dilakukan.** Untuk keputusan rilis, gunakan data baru yang disamarkan, dua penilai independen, serta rubrik dan ambang penerimaan yang dibekukan sebelum penilaian. [Panduan evaluasi OpenAI](https://developers.openai.com/api/docs/guides/evaluation-best-practices) membahas kalibrasi penilai model terhadap penilaian manusia. [Rujukan Cohen kappa](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html) menjelaskan peluang kesepakatan berdasarkan distribusi label masing-masing penilai.

## Jalankan dari akar repo

~~~powershell
python -m unittest evals.test_semantic_grading -v
python evals/semantic-grading/cli.py prepare --results evals/catalog-audit/runs/artifacts-v18.3.0-02/results.jsonl --out review-local
~~~

Perintah pertama merekonstruksi paket dan menghitung ulang laporan tanpa memanggil model. Perintah kedua membuat paket baru. Untuk mereproduksi ID dan urutan demo publik, tambahkan `--seed 1840`. Lewati opsi ini untuk tinjauan baru. Simpan direktori hasil di lokasi privat. Berikan hanya `packet.jsonl`, salinan terpisah `review-template.jsonl` dan pedoman label kepada setiap penilai. Simpan `private-key.json` yang memetakan kondisi terpisah dari paket peninjau. Jangan menerbitkan kunci atau data pengguna. Hash berkas teks menggunakan UTF-8 dengan akhir baris LF. Manifest percobaan awal juga menyimpan hash Windows asli.

Ikuti [latihan penilaian dan adjudikasi](../../training/agent-capabilities/semantic-grading-v18.4.md) untuk aturan label, pembandingan dua penilai, penyelesaian perbedaan dan pemeriksaan hasil alat.

## Penilai model opsional

~~~powershell
python evals/semantic-grading/judge.py --packet review-local/packet.jsonl --model MODEL --out judge-local
~~~

Gunakan data sintetis atau data yang sudah diizinkan dan disanitasi. Codex CLI membutuhkan login dan dapat memakai kuota. Penilai menerima paket tanpa kunci kondisi. Pemanggilan alat yang terdeteksi, struktur keluaran salah, atau kutipan yang tidak cocok membuat kelompok tersebut belum dapat dinilai. Hasil proses yang gagal tetap tersedia.

[Putaran pertama](runs/v18.4.0-judge/manifest.json) memproses 70 dari 74 jawaban. Alasan terperinci kegagalan kelompok terakhir tidak terekam. [Percobaan ulang pertama](runs/v18.4.0-retry-judge/calls.jsonl) berhenti saat proses model gagal. [Percobaan berikutnya](runs/v18.4.0-retry-judge-02/calls.jsonl) menghasilkan empat penilaian valid. [Penggabungan](runs/v18.4.0-merged/manifest.json) mempertahankan 70 penilaian sebelumnya. Konsumsi token total tidak dapat dihitung karena catatan percobaan gagal tidak lengkap.

~~~powershell
python evals/semantic-grading/retry.py extract --packet review-local/packet.jsonl --previous judge-local --out retry-input
python evals/semantic-grading/judge.py --packet retry-input/packet.jsonl --model MODEL --out retry-judge
python evals/semantic-grading/retry.py merge --packet review-local/packet.jsonl --previous judge-local --retry-input retry-input --retry-output retry-judge --out merged
~~~

Gunakan langkah ulang hanya untuk kelompok gagal yang tercatat pada berkas panggilan. Proses menolak pergantian model, perubahan isi paket, serta upaya menimpa penilaian yang sudah valid. Untuk jawaban yang memang kekurangan bukti, gunakan tinjauan manusia.
