# Panduan operasi v19.0.0

## Sinkronisasi dan instalasi

Gunakan Python 3.12. Dari repo, tinjau hasil `python -B scripts/sync.py --dry-run` kemudian jalankan `python -B scripts/sync.py`. Untuk CI gunakan `--check`. Setelah sinkronisasi, `python -B scripts/sync.py --rollback --dry-run` memperlihatkan pemulihan terakhir. Hapus opsi `--dry-run` untuk menjalankannya.

Sinkronisasi membangun salinan sementara dan membandingkan berkas dengan [manifest](../../scripts/managed.json). Berkas pribadi di luar daftar tetap di tempat. Berkas terkelola yang berubah lokal menghentikan penimpaan. Berkas usang yang telah diedit dikeluarkan dari pengelolaan tanpa dihapus. Pulihkan atau gabungkan perubahan pada sumber yang sesuai sebelum mengulang. Simpan backup lokal di `.council-sync` dan jangan menerbitkannya.

Installer menyalin 37 panduan ke lima lokasi di direktori pengguna. Periksa lebih dulu dengan `bash scripts/install.sh --dry-run` atau `pwsh -File scripts/install.ps1 -DryRun`. Tanpa mode pratinjau, konflik memerlukan persetujuan. Pilihan `--overwrite` atau `-Overwrite` merupakan persetujuan eksplisit untuk semua penggantian pada pemanggilan itu. Gunakan hanya setelah memeriksa daftar tujuan. Instalasi monolit lama dan berkas tambahan dibiarkan utuh. Untuk menguji di rumah pengguna sementara yang sudah ada, tentukan `--home` atau `-TargetHome`.

Backup instalasi ada di `.council-install` pada direktori pengguna. Pratinjau pemulihan dengan `bash scripts/install.sh --rollback --dry-run` atau `pwsh -File scripts/install.ps1 -Rollback -DryRun`. Jalankan kembali tanpa pratinjau untuk memulihkan transaksi terakhir. Jangan sunting manifest atau cadangan secara manual. Hentikan agen yang membaca folder selama pembaruan.

Skill baru dipublikasikan dengan satu penggantian direktori pada volume yang sama. Pembaruan memakai penggantian atomik per berkas dan jurnal sebelum perubahan. Semua target diperiksa sebelum penulisan. Kegagalan biasa memicu pemulihan. Jika proses diputus paksa, jalankan rollback sebelum melanjutkan. Perubahan lain setelah transaksi dapat menghalangi pemulihan dan perlu ditinjau sendiri. Beberapa direktori dan volume tidak bisa ditukar sekaligus. Pembaca eksternal bisa melihat versi campuran selama pembaruan. Backup berisi data lama, simpan secara privat. Gunakan tujuan fisik tanpa tautan simbolik atau junction.

## Pemilihan dan verifikasi

~~~bash
python scripts/router.py --task "Review application security and write integration tests"
python scripts/router.py --feedback evals/precision/review.json
python scripts/task_plan.py --example | python scripts/workflow.py
~~~

[Kontrak](../../scripts/contracts.json) menjelaskan masukan, keluaran, istilah pemicu dan urutan jika kedua skill diperlukan. Grafik mengurutkan skill terpilih tanpa memanggil seluruh dependensi. Nilai confidence berasal dari kekuatan kecocokan istilah, bukan probabilitas empiris. Jika dua kandidat seimbang, tinjau pilihan. Perintah feedback merangkum kebingungan model untuk tinjauan manual. Jangan menyunting produksi dari masukan yang belum diterima. Uji ulang perubahan pada kelas tugas baru.

`workflow.py` hanya merencanakan dan menulis jejak JSON ke keluaran standar. Tujuan yang tidak dikenali dapat berakhir dengan no_skill. Jejak mencatat keputusan, urutan, anggaran, referensi yang disarankan dan kegagalan alat yang dilaporkan. Ia tidak mengeksekusi alat. Status tanpa bukti adalah unverified dan kode keluar tidak nol. Deteksi teks berisiko bersifat heuristik. Kontrol izin wajib diberlakukan host. Jangan memasukkan rahasia ke prompt.

Gunakan `python scripts/verify_result.py jawaban.json tinjauan.json --trusted-sha256 DIGEST` dengan sidik berkas tinjauan yang diterima melalui kanal tepercaya terpisah. [Uji contoh](../test_v19.py) menampilkan format lengkap. Tinjauan menetapkan semua keluaran wajib dan identitas peninjau. Bandingkan kutipan dengan snapshot sumber yang sudah diperiksa, cocokkan artefak kode dengan laporan JUnit, hitung ulang jumlah atau rata-rata desimal, dan periksa bukti perbaikan isolasi akses pada log uji. Kondisi lain ditolak. Peninjau atau CI independen harus memproduksi bukti dan memverifikasi asalnya. Digest saja tidak membuktikan identitas, validitas semantik sumber atau pelaksanaan tes.

Untuk memeriksa hasil melalui `workflow.py`, peninjau menghitung sidik JSON tugas dengan `python scripts/workflow.py --task-digest` dari masukan standar. Peninjau menyertakan nilai itu di kolom `task_sha256` dalam berkas tinjauan sebelum menyerahkan digest berkas melalui kanal terpisah. Berikan JSON tugas yang sama ke `python scripts/workflow.py --answer jawaban.json --review tinjauan.json --trusted-sha256 DIGEST`. Perubahan ruang lingkup, revisi atau anggaran membatalkan kecocokan. Bukti yang sah tetap tidak memberi izin menulis. Perintah verifikasi mandiri hanya menilai bukti yang ditentukan di tinjauan.

## Laporan pemakaian lokal

Jalankan `python scripts/performance.py review-local/runs.jsonl` untuk menghasilkan tabel Markdown dari pengukuran aplikasi yang Anda percayai. Skrip bekerja lokal tanpa merekam sesi atau mengirim laporan. Satu baris JSON menyatakan satu tugas. Contoh berikut memakai angka simulasi.

~~~json
{"expected":["software-testing"],"steps":[{"skill":"software-testing","result":"pass","references":[],"tool_failures":0,"tokens":850,"elapsed_ms":2100,"cost_microusd":34}],"baseline":{"result":"reject","tokens":920,"elapsed_ms":2450,"cost_microusd":40}}
~~~

Isi `expected` dengan daftar skill dari penilai independen. Urutkan `steps` menurut pemanggilan aktual. Setiap langkah memuat hasil pemeriksaan (`pass`, `reject`, atau `unverified`), nama berkas referensi yang dibaca, jumlah kesalahan alat, token, milidetik dan biaya dalam sepersejuta dolar AS. Gunakan bilangan bulat nonnegatif dari pengukuran. Simpan hanya catatan yang lengkap, tanpa isi prompt, identitas atau rahasia. Jangan mengisi biaya yang tidak diketahui dengan nol.

Akurasi pemilihan membandingkan himpunan skill tiap tugas. Pemanggilan ulang menambah penggunaan. Persentase lulus dan gagal hanya memakai pemanggilan terverifikasi. Waktu tiap skill dijumlahkan dan dapat tumpang tindih jika alat berjalan paralel. Tambahkan `baseline` hanya untuk pasangan satu langkah dengan tugas, model, pengaturan dan penilai yang sama tanpa panduan. Selisih dihitung dari nilai dengan panduan dikurangi nilai tanpa panduan. Laporan tidak memvalidasi asal catatan dan tidak mencampurkan pengukuran lokal ke hasil simulasi publik.

## Pengujian dan rilis

~~~bash
python -m pip install --only-binary=:all: -r requirements-test.txt
python -m pip check
python scripts/sync.py --check
python scripts/release.py
python scripts/test_distribution.py
python -m unittest discover -s evals -p "test_*.py"
python -m unittest discover -s evals/agent-capabilities -p "test_*.py"
python -m unittest discover -s evals/deep-research/scripts -p "test_*.py"
python -m unittest discover -s evals/cli-mcp -p "test_*.py"
python evals/release19/benchmark.py
~~~

CI memeriksa versi yang ditarik dan laporan kerentanan aktif pada [metadata rilis PyPI](https://docs.pypi.org/api/json/#get-a-release) dengan `python scripts/release.py --audit-python`. Untuk kedua proyek Node jalankan `npm audit --package-lock-only --ignore-scripts --audit-level=high` di `evals/mcp-interop` dan `evals/agent-capabilities/adapters/browser`. Pemeriksaan ini memerlukan jaringan dan terpisah dari pengujian lokal.

Buat lingkungan baru dengan `python -m venv .venv` dan aktifkan sebelum menjalankan pip dan tes. Perintah untuk Node 24, Playwright, kedua SDK MCP, serta emulator tersedia di [workflow CI](../../.github/workflows/agent-capability-evals.yml). Gunakan npm ci dengan lockfile terkait. Pemeriksaan pin dan integritas tidak menyatakan semua versi bebas kerentanan. File utama memakai httpx2 sesuai kebutuhan MCP 2.4.1.

Untuk rilis baru, tingkatkan versi di sumber, tambahkan entri pada changelog, bangun kembali panduan, jalankan tes dan buat [catatan rilis](notes.md) serta [inventaris](inventory.json) dengan `python scripts/release.py --write`. Arsip sumber memakai daftar berkas yang diizinkan melalui `python scripts/sync.py --zip`. Ekspor unduhan dengan `python scripts/export_site_downloads.py --output DIREKTORI` dan validasi dengan `python scripts/release.py --archives DIREKTORI/19.0.0`. Bandingkan checksum dengan manifest dari revisi yang dipercaya sebelum memasang.

## Hasil dan batas pengukuran

[111 tugas berbahasa Inggris](holdout.jsonl) terdiri dari tiga situasi berbeda per skill. Skenario ditulis terpisah dari 370 skenario sebelumnya. Model hanya memilih dari 37 rencana yang tersedia. Kondisi dasar melihat satu kalimat tindakan dari setiap kandidat. Kondisi berpanduan menambahkan kontrak dan pemeriksaan. Pemeringkatan tidak membaca [label](answer_key.json). Penilaian otomatis terpisah membuka label sesudah prediksi. Penulis dataset dan panduan sama. Kasus ini realistis tetapi sintetis dan kini terbuka. Gunakan kelompok baru untuk pengujian independen berikutnya.

| Encoder lokal | Dasar benar | Dengan panduan benar | Tiga besar dengan panduan |
| --- | ---: | ---: | ---: |
| MiniLM L6 | 35/111 | 80/111 | 94/111 |
| MiniLM multibahasa L12 | 29/111 | 61/111 | 82/111 |

[Hasil](report.json) memakai dua salinan native, Codex dan Claude, dengan teks yang sama. Dua model × dua salinan × dua kondisi × 111 permintaan menghasilkan 888 peringkat. Pengulangan tidak menambah jumlah tugas unik. Skor mencakup pilihan pertama, tiga besar, rata-rata kebalikan peringkat hingga posisi tiga, waktu eksekusi lokal, dan token encoder. Biaya API nol, biaya komputasi belum diketahui. Angka ini tidak mengukur jawaban generatif, tindakan nyata, atau keunggulan aplikasi host.

Untuk menjalankan ulang model lokal, ikuti [persiapan encoder](../precision/README.md). Jalankan `python evals/release19/benchmark.py --run LAB`, lalu `python evals/release19/benchmark.py --score`. Simpan hasil lama untuk perbandingan. Pemeriksaan biasa menggunakan prediksi tersimpan.

## Kompatibilitas

| Platform | Cakupan validasi |
| --- | --- |
| Codex | Arsip dan penemuan 37 skill pada profil CLI lokal kosong |
| Claude Code | Validasi manifest plugin lokal dan arsip. CLAUDE.md di akar plugin tidak otomatis menjadi konteks proyek. Gunakan SKILL.md yang disertakan. |
| Gemini CLI | Lokasi skill, struktur ekstensi dan pemeriksaan hook lokal |
| OpenCode | Struktur plugin dan hook cache dalam arsip terpisah |
| Cursor | Aturan .mdc berisi jalur seluruh skill dan instruksi terisi |
| Windsurf | Aturan dan 37 jalur pada direktori rules |
| Cline | Aturan dan 37 jalur pada .clinerules |
| Roo Code | Aturan dan 37 jalur pada .roo/rules |
| ChatGPT | Pemeriksaan panjang adaptor instruksi manual di bawah 8.000 karakter |

Pemeriksaan berkas dan hook tidak membuktikan percakapan langsung di setiap aplikasi. Inventaris berisi 103 berkas referensi dengan 71 isi unik. Sumber kanonis digunakan bersama, salinan lokal dipertahankan agar paket tunggal dapat digunakan tanpa repositori lain. Pemeriksaan rilis memvalidasi sasaran lokal dan salinan native, tanpa menilai ketersediaan semua URL eksternal.
