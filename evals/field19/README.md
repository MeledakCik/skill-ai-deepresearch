# Pemeriksaan operasional v19

## Temuan

Pertanyaan uji adalah apakah panduan membantu menghasilkan tiga angka yang benar pada data proyek. Gunakan perhitungan yang bisa dijalankan ulang untuk keputusan berbasis angka. Kedua model lebih sering salah saat menerima teks panduan dalam kondisi tanpa alat. Hasil pemilihan rencana pada [111 tugas simulasi](../release19/README.md) mengukur kemampuan lain.

| Kondisi | Tanpa panduan | Dengan panduan | Berubah menjadi benar | Berubah menjadi salah |
| --- | ---: | ---: | ---: | ---: |
| GPT-5.6 Luna tanpa alat | 98/108 | 94/108 | 3 | 7 |
| GPT-6 Luna tanpa alat | 47/108 | 37/108 | 5 | 15 |
| GPT-6 Luna menulis kueri SQLite | 90/108 | 108/108 | 18 | 0 |

Pada uji SQLite, seluruh selisih berasal dari satu kueri. [Kueri dasar](sql/deps-base.json) merujuk kolom direct_name yang tidak dikembalikan subkueri. [Kueri berpanduan](sql/deps-guide.json) menyelesaikan 18 kumpulan data dependensi. Satu keberhasilan ini belum cukup untuk menyimpulkan bahwa panduan selalu membantu. Kondisi SQLite ditambahkan setelah melihat hasil awal tanpa alat, sehingga bersifat eksploratif.

## Data dan penilaian

[Kasus](cases.json) dibekukan sebelum inferensi, dengan sidik di [runner](run.py). Sumber berasal dari satu proyek terbuka pada [revisi 414be14](https://github.com/MeledakCik/skill-ai-deepresearch/tree/414be14db31d395d0981b018c0b5a756c2d0f4df). Setiap kelompok memiliki 18 masukan berbeda. Data berasal dari pekerjaan proyek. Pertanyaan dirancang untuk evaluasi, tanpa tiket atau percakapan pelanggan.

| Kelompok | Sumber | Pemeriksaan |
| --- | --- | --- |
| ci | [18 rekaman GitHub Actions](jobs.json) | Durasi kumulatif, durasi berhasil terlama dan kegagalan |
| diff | 18 commit dengan perubahan skrip | Jumlah baris berubah, perubahan bersih dan jumlah berkas menyusut untuk maksimal enam berkas terbesar |
| deps | package-lock.json proyek MCP | Nama langsung, nama turunan dan dependensi yang dipakai bersama |
| zip | [Arsip v19](https://www.depupstudio.com/skill-downloads/19.0.0/sha256.json) | Ukuran asal, penghematan dan jumlah entri terkompresi lebih dari separuh |
| budget | Dokumen Markdown dalam manifest | Estimasi per berkas dari panjang UTF-8 pada Git, dibulatkan ke atas setelah dibagi tiga |
| pairs | Hasil pengukuran pemilihan skill v18.6 | Peringkat pertama eksklusif dan kegagalan bersama pada tiga besar |

Uji tanpa alat memakai Codex CLI dalam direktori sementara, sesi sementara hanya baca, tanpa pencarian, memori, subagen atau konfigurasi pribadi. Model menerima sembilan masukan per permintaan. Dua kondisi bergantian berjalan pertama. Kondisi berpanduan menambahkan [panduan yang dibekukan](guides.json) ke prompt. Setiap kondisi memakai 12 permintaan untuk 108 kasus. Satu permintaan GPT-5.6 tanpa panduan tidak selesai dan diulang sekali dengan sidik prompt sama. [Rekaman asal](runs/gpt-5.6-luna/pairs-10-base.json) dan [ulangan](retries/gpt-5.6-luna/pairs-10-base.json) dipertahankan. Waktu mencakup keduanya. Token awal tidak diketahui dan tidak dimasukkan dalam jumlah token tercatat.

Pada uji SQLite, setiap kondisi menghasilkan enam kueri. Model hanya menerima skema dan instruksi. Penguji menjalankan kueri pada basis data sementara hanya baca untuk setiap masukan. Waktu dan token hanya mencakup pembuatan kueri. [Pemeriksa](score.py) menerima jenis tugas, data dan jawaban tanpa identitas model atau kondisi. Tiga bilangan bulat harus sama persis dengan perhitungan Python. Keluaran yang salah format atau melanggar aturan alat tidak mendapat poin. [Laporan](report.json) memuat jumlah benar per jenis tugas, pasangan, waktu dan token masukan ditambah keluaran termasuk konteks host. Tagihan tidak tersedia.

Ada enam jenis soal dan satu proyek. Kasus dalam satu permintaan dan hasil dari satu kueri saling berkaitan. Jangan menganggapnya sebagai 108 eksperimen independen, penilaian oleh manusia atau ukuran mutu seluruh 37 skill. Untuk pengujian lanjutan, bekukan data baru dari proyek berbeda dan ulangi setiap kondisi. Data ini sekarang terbuka.

## Uji aplikasi

Lihat [ringkasan sembilan target](platforms.json) dan [catatan tanpa kredensial](observations.json). Untuk latihan, bandingkan 35 dan 80 pemilihan rencana yang tepat dari 111 kasus. Kedua persentase harus 31,53% dan 72,07%, perubahan +40,54 poin persentase. Data ini tidak mengukur kualitas jawaban akhir.

- Codex menjalankan benchmark berpasangan. ChatGPT web menerima potongan instruksi analisis melalui sesi tamu. Pengamatan web dicatat manual.
- Claude Code, Gemini CLI, Cline, OpenCode dan Roo Code menggunakan [Qwen3 0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF) di localhost dengan llama.cpp b13815. Berkas model memiliki SHA-256 9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031. Kelimanya menghasilkan angka keliru. Jangan memakai hasil ini untuk menilai model bawaan penyedia.
- Claude Code memakai instruksi tambahan eksplisit. Gemini CLI mengenali 37 panduan di proyek sementara. Adaptor Gemini meneruskan soal dan panduan pilihan ke model lokal. OpenCode 2.2.5 kehabisan kredit penyedia. CLI 1.19.6 dengan penyedia lokal meneruskan deskripsi. Cline meneruskan jalur panduan. Kolom markers mengacu berurutan ke deskripsi analisis, potongan langkah hitung dan jalur analisis data, pemulihan kuota, serta penulisan akademik.
- Roo Code 3.54.0 dijalankan di profil VS Code terpisah. Setelah permintaan berkonteks panjang terputus, adaptor memastikan 37 jalur ada, lalu mengirim satu panduan dan soal. Jawaban masuk ke catatan aplikasi. Permintaan lanjutan ditolak pada batas satu respons. Statusnya parsial.
- Pengujian di Cursor dan Devin membuka berkas aturan dan mengecek nama dalam masing-masing SKILL.md menggunakan API ekstensi editor. Pemeriksaan ini tidak memverifikasi aktivasi model. Unduhan lama Windsurf mengembalikan 404. [Editor penerus](https://docs.devin.ai/desktop/changelog) membuka aturan .windsurf dalam ruang kerja terbatas. Uji langsung Cascade dan agen Cursor masih terbuka.

## Menjalankan ulang

Dengan Python 3.12 dari akar repo, verifikasi hasil tersimpan tanpa jaringan atau API.

~~~sh
python -B -m unittest evals.test_field19
python -B evals/field19/score.py
python -B evals/field19/queries.py
~~~

Untuk rekonstruksi gunakan checkout dengan riwayat lengkap dan direktori ZIP beserta sha256.json versi 19.0.0. Perintah freeze.py membangun kembali cases.json. Setiap id dalam jobs.json dapat diperiksa di https://github.com/MeledakCik/skill-ai-deepresearch/actions/runs/ diikuti nomor run.

~~~sh
python -B evals/field19/freeze.py ../depup-studio/public/skill-downloads/19.0.0
~~~

Perintah berikut menggunakan kuota Codex. Gunakan direktori baru untuk eksperimen baru. Runner melewati rekaman yang sudah ada, termasuk percobaan yang tidak selesai. Tinjau berkas sebelum menerbitkan data baru.

~~~sh
python -B evals/field19/run.py --model gpt-6-luna --out review-local/runs/gpt-6-luna
python -B evals/field19/run.py --model gpt-5.6-luna --out review-local/runs/gpt-5.6-luna
python -B evals/field19/queries.py --collect review-local/sql
~~~
