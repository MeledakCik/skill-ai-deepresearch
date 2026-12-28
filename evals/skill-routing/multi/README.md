# Routing beberapa skill

24 prompt kurasi menguji pemilihan himpunan skill terkecil. Sebanyak 18 prompt memiliki dua label, lima memiliki satu label, dan satu tidak memerlukan skill. Label terpisah dari prompt yang diterima model.

~~~powershell
python evals/skill-routing/multi/run.py --model MODEL --out DIREKTORI_BARU --repetitions 2
~~~

Runner memakai Codex CLI yang sudah masuk dan dapat memakai kuota. Setiap batch berisi katalog deskripsi dan prompt. Tidak ada alat yang dijalankan oleh model. Hasil mencatat pilihan berlebih, pilihan yang hilang, presisi dan recall mikro, kecocokan penuh, waktu serta penggunaan token.

[Run v18.2](runs/v18.2.0-01/summary.json) mencatat 44/48 kecocokan penuh. Empat hasil yang berbeda berasal dari dua prompt yang sama di kedua pengulangan. Presisi mikro 1,00 dan recall mikro sekitar 0,951. Label kurasi belum dinilai oleh penilai independen.

## Tinjauan label

- M01 meminta riset kelayakan migrasi. Platform Migration sudah mencakup riset kelayakan. Label Deep Research Council mungkin berlebihan jika tidak ada laporan riset terpisah.
- M17 meminta investigasi dan dokumentasi pemulihan insiden. Incident Response and Forensics mencakup runbook insiden. Technical Docs and ADR mungkin dibutuhkan bila pengguna meminta dokumen teknis mandiri.

Label asli dipertahankan untuk audit. Buat prompt baru yang menjelaskan hasil terpisah sebelum mengukur perbaikan. Pengulangan pada prompt yang sama tidak menambah jumlah kasus independen.
