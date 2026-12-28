# Audit pendalaman v18.1.0

## Cakupan

Katalog tetap berisi 37 skill. Pendalaman meliputi perencanaan dan memori agen, tindakan komputer dan ponsel lintas aplikasi, batas otorisasi, kompatibilitas MCP, pemeriksaan sumber riset, serta pengujian berbasis state dan pemulihan.

## Bukti

| Pemeriksaan | Hasil dan batas |
| --- | --- |
| [Tugas kode berpasangan](../evals/real-task-benchmark/runs/v18.1.0-02/summary.json) | 6/6 tanpa skill dan 6/6 dengan skill pada masing-masing dari dua run. Model mengembalikan kode, lalu harness menjalankan tes. Run kedua menyimpan kode untuk pemeriksaan ulang. |
| [MCP lintas SDK](../evals/mcp-interop/results/v18.1.0.json) | Empat pasangan Python 2.4.1 dan TypeScript 1.32.3 lulus discovery, baca diizinkan dan penolakan tenant melalui stdio lokal. |
| [Routing](../evals/skill-routing/cases.jsonl) | Dua belas kasus pengembangan baru memeriksa batas rute dan referensi. Validasi struktur tidak mengukur akurasi model. |
| [Pemulihan lintas aplikasi](../evals/workflow-recovery/workflow.py) | Fixture deterministik memeriksa frame, izin, revisi, persetujuan dan tanda terima. Belum menguji perangkat nyata. |

Benchmark mencatat p50/p95 dan token dari host. Jumlah token per sukses mencakup semua percobaan. Tidak ada data tagihan terverifikasi. Hasil setara pada sampel kecil dengan tugas yang sama ini belum menunjukkan peningkatan kualitas. Pemeriksaan sintaks dan kategori alat memiliki batas dan tidak menjamin keamanan kode.

## Keputusan perluasan

| Kandidat | Tempat yang dipakai | Batas untuk menilai kembali |
| --- | --- | --- |
| Workflow automation | mcp-workspace dan ai-llm-engineering | Buat skill baru bila ada alur berulang dengan pemicu serta hasil tersendiri yang tidak tercakup operasi alat dan perencanaan. |
| Knowledge graph | ai-llm-engineering dan codebase-memory | Pisahkan bila kebutuhan pemodelan graf dan pemeliharaan provenance menjadi alur utama yang berbeda. |
| Simulation and optimization | research-data-analysis | Pisahkan bila optimasi berkendala dan validasi simulasi memiliki alur berulang yang berbeda dari analisis. |
| Data warehouse engineering | database-and-storage dan business-intelligence | Pisahkan bila operasi gudang data memiliki cakupan tersendiri di luar desain penyimpanan dan KPI. |

Penilaian ini bersifat kualitatif. Sesuai aturan katalog, gabungkan alur yang lebih dari 40% tumpang tindih ke referensi skill yang ada dan tambah kasus negatif. Belum ada pengukuran persentase overlap yang independen. Kasus batas baru disimpan di korpus pengembangan dan tidak menambah hasil holdout sebelumnya.

## Catatan sumber

| Klaim | Sumber dan bagian yang diperiksa | Dukungan |
| --- | --- | --- |
| Otorisasi HTTP MCP memakai discovery dan pemeriksaan batas token | [MCP Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), Purpose and Scope, Security Considerations | Spesifikasi menyebut resource metadata, issuer dan audience. |
| Model sesi berubah pada revisi protokol | [MCP release notes](https://blog.modelcontextprotocol.io/posts/2026-07-28/), Stateless dan Authorization | Permintaan mandiri dan perubahan validasi issuer. |
| Evaluasi memeriksa tindakan antara dan hasil | [OpenAI agent workflows](https://developers.openai.com/api/docs/guides/agent-evals), Build a repeatable evaluation | Pemeriksaan hasil dan tindakan alat dalam evaluasi berulang. |
| Token dan durasi dapat dicatat melalui instrumentasi | [OpenTelemetry GenAI observability](https://opentelemetry.io/blog/2026/genai-observability/), Explore metrics | Contoh metrik durasi dan token. Ketersediaan tergantung host. |

## Langkah berikutnya

Tambahkan tugas independen dan pengulangan, pengujian interaksi perangkat nyata yang berizin, matriks HTTP lintas SDK, serta penilaian manusia untuk kualitas yang tidak dapat diukur dengan tes deterministik. Simpan versi model, SDK dan kondisi pelaksanaan. Tinjau kegagalan dan penggunaan biaya sebelum keputusan rilis.
