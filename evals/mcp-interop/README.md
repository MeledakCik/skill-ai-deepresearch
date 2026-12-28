# Matriks interoperabilitas MCP

Fixture stdio lokal menguji klien dan server Python serta TypeScript dalam empat pasangan. Setiap pasangan memeriksa discovery tool, pembacaan record sintetis yang diizinkan, dan penolakan tenant lain pada server.

```powershell
python -m pip install -r evals/agent-capabilities/adapters/mcp/requirements.txt
npm ci --prefix evals/mcp-interop
python evals/mcp-interop/run_matrix.py --out DIREKTORI_BARU/hasil.json
python evals/mcp-interop/run_http_matrix.py --out DIREKTORI_BARU/http.json
```

Gunakan lokasi keluaran baru. Hasil [v18.1.0](results/v18.1.0.json) mencatat versi SDK yang dipakai. Paket TypeScript dikunci dalam package-lock.json. Python memakai versi yang dipin pada requirements lab MCP.

## Batas

Pengujian ini memakai satu transport lokal dan identitas sintetis yang diperiksa oleh fungsi server. Otorisasi HTTP OAuth, issuer, audience, refresh, pembatalan dan efek write belum diuji dalam matriks ini. Lihat [lab OAuth](../../training/agent-capabilities/mcp-oauth-end-to-end-lab.md) dan [panduan migrasi](../../training/agent-capabilities/mcp-compatibility-migration-lab.md) untuk latihan terpisah. Periksa ulang setiap pasangan SDK dan transport yang dipakai di produksi.

## Latihan

Ubah tenant pada salah satu klien. Pastikan server menolak dan tidak mengembalikan record. Setelah itu jalankan kembali seluruh matriks. Catat perubahan versi dan hasil setiap pasangan.

## Streamable HTTP

[Hasil v18.2](results/v18.2.0-http.json) mencatat empat pasangan SDK pada loopback. Uji memeriksa token hilang, audience dan issuer salah, scope kurang, tenant berbeda, pembatalan dari klien, pembacaan sesudah pembatalan dan pengulangan operasi dengan tanda terima yang sama. Token bersifat sintetis dan statis. Penerbitan serta refresh OAuth dan pembatalan di sisi server memerlukan pengujian tambahan. Lihat lab OAuth Python yang ditautkan di atas.
