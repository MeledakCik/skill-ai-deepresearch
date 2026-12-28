# Evaluasi tugas kode berpasangan

Enam tugas sintetis menghasilkan kode Python yang disimpan dan dijalankan oleh harness dalam direktori sementara. Kondisi dasar menerima instruksi tugas. Kondisi skill juga menerima SKILL.md terkait. Keduanya memakai model, tugas, batas waktu, dan tes yang sama. Urutan kondisi diacak dengan seed tetap. Tes disimpan di luar direktori kerja sampai agen selesai.

## Menjalankan

```powershell
python -m unittest discover -s evals -p "test_real_task_benchmark.py"
python evals/real-task-benchmark/run.py --model MODEL --out DIREKTORI_BARU
```

Runner memerlukan Codex CLI yang sudah masuk. Panggilan dapat memakai kuota akun. Gunakan lingkungan pengujian terisolasi. Runner menjalankan tes terhadap kode yang dibuat model di mesin lokal. Tinjau kode dan gunakan mesin uji tanpa data sensitif untuk penggunaan di luar fixture ini. Output baru berisi manifest, hasil per tugas dan ringkasan. Run baru juga menyimpan kode yang lolos pemeriksaan sintaks beserta digest untuk pemeriksaan ulang. Run awal v18.1.0-01 hanya menyimpan hasil dan digest prompt. Direktori yang sudah ada tidak ditimpa.

## Membaca hasil

- Pass berarti tes final lulus dan pemeriksaan terbatas tidak menemukan pemakaian alat atau kode di luar kebijakan lab. Model mengembalikan isi berkas sebagai JSON tanpa memakai alat.
- Fail mencakup tes gagal atau pelanggaran yang teramati. Incomplete mencakup proses gagal, timeout atau bukti penyelesaian yang hilang.
- Latensi p50/p95 menggunakan seluruh percobaan. Token per keberhasilan membagi total token seluruh percobaan dengan jumlah pass jika semua catatan penggunaan tersedia.
- Token input cache dilaporkan oleh host dalam usage dan sudah termasuk input. Jangan menghitungnya dua kali. Harga dan tagihan tidak tersedia dari runner ini.
- Pemeriksaan kategori alat dan sintaks sumber tidak menjamin keamanan kode. Lab ini tidak mengukur kemampuan agen mengedit berkas atau menggunakan alat. Pembatasan sintaks bukan sandbox keamanan.
- Satu pengulangan pada enam tugas kecil belum cukup untuk menyimpulkan manfaat umum. Tambahkan tugas independen, pengulangan, variasi host, dan penilaian manusia sebelum keputusan rilis.

## Latihan

Ubah satu salinan implementasi menjadi selalu mengembalikan nilai kosong. Pastikan tes gagal. Bandingkan hasil dengan baseline, periksa kasus yang berbeda hasilnya, lalu tulis keputusan beserta ketidakpastiannya. Jangan gunakan hasil latihan untuk menyetel dan sekaligus mengklaim holdout independen.

## Hasil tersimpan

Run [01](runs/v18.1.0-01/summary.json) dan [02](runs/v18.1.0-02/summary.json) memakai enam tugas yang sama dan masing-masing lulus 6/6 pada kedua kondisi. Run kedua menyimpan kode yang telah diperiksa sintaksnya. Untuk mengulang penilaian tanpa model:

~~~powershell
python evals/real-task-benchmark/replay.py evals/real-task-benchmark/runs/v18.1.0-02
~~~

Dua run ini mengulang tugas yang sama sehingga tidak memperluas cakupan tugas. Bandingkan latensi dan token per run. Angka token dari host mencakup input dan output, dengan input cache sebagai bagian dari input.
