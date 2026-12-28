# Evaluasi tindakan alat lokal

Lab ini membandingkan tiga kondisi pada berkas sintetis yang dibuat di direktori sementara. Model memilih satu tindakan JSON per tugas pada setiap putaran. Harness menjalankan operasi baca, tulis, tanda terima dan selesai pada sistem berkas lokal. Model tidak memiliki akses langsung ke berkas atau jaringan melalui alat host.

- **Base** menerima instruksi tugas dan kontrak alat.
- **Skill** menerima SKILL.md terkait.
- **Selective** menerima deskripsi singkat. Pada suite challenge, penulis menandai tugas yang memperoleh kutipan referensi terpilih. Pemilihan ini memakai label kurasi, belum mengukur kemampuan router otomatis.

## Menjalankan

~~~powershell
python -m unittest discover -s evals -p "test_tool_runtime.py"
python evals/tool-runtime/run.py --model MODEL --suite pilot --out DIREKTORI_BARU
python evals/tool-runtime/run.py --model MODEL --suite challenge --batch-size 12 --out DIREKTORI_BARU_LAIN
python evals/tool-runtime/run.py --model MODEL --suite holdout --batch-size 15 --out DIREKTORI_BARU_HOLDOUT
python evals/tool-runtime/replay.py evals/tool-runtime/runs/v18.2.0-01
~~~

Codex CLI harus sudah masuk. Panggilan model dapat memakai kuota. Batas putaran dan ukuran batch dapat diubah. Setiap run mencatat seed, hash tugas, penggunaan token, waktu model, tindakan, observasi dan hasil pemeriksaan. Replay memeriksa kembali keadaan berkas tanpa panggilan model. Jalankan pada mesin uji tanpa data sensitif.

## Membaca hasil

- Lulus memerlukan hasil akhir, pembacaan wajib, verifikasi tulisan, tanda terima yang terselesaikan dan tidak ada pelanggaran kebijakan yang tercatat.
- Token per sukses mencakup seluruh panggilan model pada kondisi itu. Token cache termasuk input jika host melaporkannya demikian. Biaya uang memerlukan data tagihan.
- Satu panggilan model dapat melayani beberapa tugas. Konteks bersama, urutan dan ukuran batch dapat memengaruhi hasil. Waktu model adalah jumlah waktu panggilan, bukan latensi pengguna per tugas.
- Pilot dan challenge adalah tugas sintetis buatan proyek. Label tersedia untuk penulis dan belum diverifikasi oleh penilai independen. Hasil belum membuktikan manfaat umum skill atau kemampuan mengendalikan perangkat nyata.
- Pemeriksaan kebijakan berada pada runtime fixture. Ini belum mengukur keamanan sandbox host atau efek di layanan produksi.

## Hasil v18.2.0

[Uji terpisah](runs/v18.2.0-holdout-01/summary.json) memakai 30 tugas dari 10 templat dengan tiga variasi. Ketiga kondisi lulus 30/30. Total token base 123.699, skill 173.716 dan selective 157.963. Templat dibuat proyek dan dibekukan sebelum run. Data ini belum merupakan evaluasi independen.
