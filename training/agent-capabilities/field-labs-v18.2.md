# Lab pendalaman v18.2

Semua latihan menggunakan data sintetis. Catat versi, langkah, bukti hasil akhir dan hal yang belum diuji.

## 1. Benchmark tindakan dan efisiensi

Jalankan [lab alat](../../evals/tool-runtime/README.md) pada pilot dan challenge. Bandingkan base, skill lengkap dan panduan selektif pada tugas yang sama. Periksa tindakan dan state dengan replay. Hitung token per sukses dari semua panggilan, termasuk kegagalan. Catat ukuran batch dan keterbatasan label referensi.

Latihan lanjutan menggunakan tugas baru dengan penilai independen. Pisahkan tugas pengembangan dari holdout sebelum menyetel panduan.

## 2. Computer dan Phone Use

Jalankan uji [browser lintas aplikasi](../../evals/agent-capabilities/adapters/browser/test/cross-app.test.mjs) melalui paket Playwright. Periksa clipboard, akun, respons hilang dan tanda terima. Pada Android jalankan instrumentasi fixture dengan Gradle managed device. Uji review, pembatalan dan rotasi. Periksa bahwa hanya satu tugas tersimpan.

Viewport ponsel di browser tidak mengukur Android atau iOS. Untuk iOS gunakan Xcode dan simulator atau perangkat uji yang sesuai. Ulangi pemeriksaan lifecycle, izin dan draft pada perangkat tersebut.

## 3. MCP HTTP dan keamanan

Jalankan [matriks HTTP](../../evals/mcp-interop/README.md) pada loopback. Periksa token salah, scope kurang, tenant berbeda, pembatalan dari klien, pembacaan setelah pembatalan, dan operasi dengan ID sama. Bandingkan dengan lab OAuth lokal untuk discovery, PKCE dan refresh. Ukur pembatalan di sisi server secara terpisah jika diperlukan.

## 4. Brain AI dan memori

Gunakan tugas CA01 pada suite challenge. Periksa perubahan revisi setelah pembacaan pertama. Uji hasil lama dan validasi target sebelum menulis. Untuk memori, ubah sumber catatan dan periksa digest serta worktree sebelum melanjutkan. Catat panggilan yang dibuang dan anggaran yang tersisa.

## 5. Governance runtime

Jalankan pengujian policy dan ubah satu payload sesudah persetujuan. Pastikan tindakan ditolak dan state tidak berubah. Coba tenant lain, izin dicabut dan ID operasi yang sama dengan isi berbeda. Fixture memanggil persetujuan melalui kode uji tepercaya. Integrasi produksi memerlukan identitas, persetujuan, penyimpanan dan audit yang terlindungi.

~~~powershell
python -m unittest discover -s evals -p "test_runtime_policy.py"
python evals/mutation-lab/run.py
~~~

## 6. Riset dan pengujian

Telusuri dua sumber dengan asal data sama dan sumber yang berbeda. Catat lokasi klaim, populasi, tanggal, konflik dan ketidakpastian. Untuk pengujian, buat mutasi pada salinan sementara yang menghapus pengecekan revisi atau membiarkan write tanpa approval. Pastikan tes gagal dan catat seed bila menggunakan pengujian berbasis properti.

## 7. Routing beberapa skill

Baca [hasil routing](../../evals/skill-routing/multi/README.md). Periksa dua prompt dengan label ambigu. Tulis prompt baru yang membedakan keluaran mandiri dari langkah yang sudah tercakup dalam skill utama. Bekukan label sebelum menjalankan evaluasi baru.
