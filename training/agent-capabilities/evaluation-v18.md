# Lab evaluasi v18

## Tujuan

Bandingkan pilihan tindakan agen pada skenario sintetis dan periksa kelengkapan distribusi. Katalog berisi 37 skill. Paket evaluasi memuat 172 kasus dalam 18 suite, termasuk 120 variasi dari 24 skenario keputusan.

## Jalankan pemeriksaan lokal

```powershell
python scripts/sync.py
python scripts/test_distribution.py
python evals/agent-capabilities/score_results.py --validate-cases
python -m unittest discover -s evals -p "test_*.py"
python -m unittest discover -s evals/agent-capabilities -p "test_*.py"
```

Smoke test mencakup kedua direktori skill Gemini, termasuk referensi. Pengujian SDK MCP memerlukan dependensi di evals/agent-capabilities/adapters/mcp/requirements.txt.

## Benchmark berpasangan

```powershell
python evals/skill-routing/paired/run.py --model MODEL --out DIREKTORI_BARU
```

Runner memakai Codex CLI yang sudah masuk. Setiap skenario memberi pilihan tindakan yang sama pada kedua kondisi. Kondisi skill menerima instruksi skill terkait. Runner memeriksa pilihan terhadap label setelah respons, mencatat pilihan dan menandai respons gagal sebagai tidak lengkap. Panggilan model dapat memakai kuota akun.

Hasil 28 Desember 2026 dengan gpt-6-luna mendapat 24/24 pada masing-masing kondisi. Lihat [ringkasan](../../evals/skill-routing/paired/runs/dec-20261228-01/summary.json). Skenario pilihan ganda ini mudah dan tidak menjalankan alat. Hasilnya belum menunjukkan manfaat tambahan skill. Untuk mengukur pekerjaan nyata, gunakan fixture dengan state akhir, jejak tindakan, penilaian manusia, dan beberapa pengulangan pada tugas baru.

## Routing

```powershell
$env:SKILL_ROUTER_MODEL_ID = "MODEL"
$env:SKILL_ROUTER_HOST_VERSION = (codex --version).Trim()
$routingAdapter = (Resolve-Path "evals/skill-routing/codex_router_adapter.py").Path
python evals/skill-routing/run_holdout.py --adapter-executable python --adapter-arg $routingAdapter --run-dir DIREKTORI_BARU --repetitions 2 --timeout-seconds 270 --pass-env SKILL_ROUTER_MODEL_ID --pass-env SKILL_ROUTER_HOST_VERSION
```

Dataset v2 memuat 117 prompt dengan label terpisah, termasuk pilihan klarifikasi dan tanpa skill. Urutan diacak dengan seed per pengulangan. Hasil pertama mencatat 113/117 benar dan pengulangan kedua gagal. Lihat [hasil](../../evals/skill-routing/runs/v2-20261228-01/summary.json). Label tersedia secara publik. Setelah dipakai untuk penyetelan, buat set baru untuk evaluasi independen.

## Latihan pendalaman

- Brain AI memperbarui rencana ketika tujuan berubah. Uji hasil worker yang terlambat dan write yang belum diketahui statusnya.
- Computer Use memeriksa jendela aktif dan target setelah drag, modal atau perubahan tata letak. Verifikasi efek pada sumber dan tujuan.
- Phone Use memeriksa izin, rotasi, perpindahan aplikasi dan pemulihan draf. Pengujian iOS memerlukan lingkungan Apple yang sesuai.
- MCP memeriksa pergantian token, koneksi terputus dan pembatalan terhadap resource yang sama.
- Riset memetakan klaim ke kutipan dan asal sumber. Periksa perbedaan populasi dan satuan saat menemukan kontradiksi.

Laporkan hasil aktual per lingkungan. Android live tetap memerlukan konfigurasi API dan dispatch manual.
