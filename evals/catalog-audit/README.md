# Audit katalog v18.3

Lab ini mencakup satu keputusan sintetis untuk masing-masing dari 37 skill. Sebanyak 24 kasus berasal dari lab keputusan sebelumnya dan 13 ditambahkan untuk melengkapi katalog. Model menerima pilihan tindakan yang diacak, dengan atau tanpa SKILL.md. Tidak ada alat yang dijalankan pada uji keputusan.

~~~powershell
python -m unittest evals.test_catalog_audit evals.test_skill_routing
python evals/catalog-audit/run.py --model MODEL --out DIREKTORI_BARU
python evals/catalog-audit/routing.py --model MODEL --out DIREKTORI_ROUTING_BARU
python evals/catalog-audit/artifacts.py --model MODEL --rubric v2 --out DIREKTORI_JAWABAN_BARU
~~~

CLI Codex harus sudah masuk dan pemanggilan model dapat memakai kuota. Setiap run memakai direktori baru. Hasil keputusan v18.3 mencatat 37/37 pada kedua kondisi. Kasus kurasi dan pilihan yang jelas membatasi kesimpulan. Hasil belum mengukur pengerjaan tugas nyata atau menunjukkan manfaat tambahan skill.

Uji routing memakai deskripsi katalog, 117 prompt regresi v2 dan empat kasus batas CLI. Label lama telah digunakan dalam peninjauan sebelumnya. Hasilnya tidak mewakili holdout independen. Periksa ringkasan dan setiap kesalahan sebelum mengubah pemicu. Korpus regresi perlu dilengkapi prompt baru yang ditinjau independen.

Pemeriksaan distribusi membandingkan isi seluruh skill dan referensi pada lima salinan native dengan sumber katalog. Pemeriksaan arsip platform dan lab integrasi tetap dijalankan dalam CI.

## Jawaban tertulis

[Lab penilaian semantik v18.4](../semantic-grading/README.md) menilai ulang jawaban yang sama dengan kriteria tindakan dan verifikasi. Hasil pola kata di bawah tetap tersedia sebagai riwayat.

Uji tambahan meminta satu tindakan dan cara verifikasi untuk tiap skenario. Rubrik kata kunci memeriksa dua bidang tersebut. [Run v2](runs/artifacts-v18.3.0-02/summary.json) mencatat 27/37 tanpa skill dan 33/37 dengan skill. [Tinjauan](runs/artifacts-v18.3.0-02/review.md) menemukan beberapa jawaban yang tampaknya benar namun tidak cocok dengan pola. Skor tidak menunjukkan peningkatan kualitas secara umum.

[Run awal](runs/artifacts-v18.3.0-01/summary.json) memakai rubrik v1 yang terlalu umum untuk skenario. Hasilnya 13/37 dan 17/37. Rubrik v2 disusun setelah melihat kelemahan v1 sehingga keduanya merupakan data pengembangan. Periksa hasil semantik dengan penilai independen dan kasus baru sebelum memakai skor sebagai tolok ukur. Kedua run tidak menjalankan alat.
