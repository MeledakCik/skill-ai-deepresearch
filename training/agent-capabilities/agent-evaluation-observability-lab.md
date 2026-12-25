# Lab evaluasi dan observability agent

## Tujuan dan batas

Susun benchmark untuk membandingkan konfigurasi agent yang ada lintas versi atau repeated runs, lalu ukur hasil tugas, langkah agent, keselamatan, dan biaya. Gunakan fixture lokal dengan data sintetis. Rencana/implementasi tes satu aplikasi agent tetap milik software-testing. Capability runner hanya memeriksa adapter, state sintetis, dan scorer; runner skill-routing terpisah kini dapat mengukur pemilihan skill oleh model live. Routing itu bukan bukti bahwa model berhasil menyelesaikan tugas atau menggunakan tool dengan aman.

Lab ini melengkapi [harness evaluasi](live-evaluation-harness.md), [evaluation science](evaluation-science-and-mutation-testing.md), dan [peta ancaman OWASP agentic](owasp-agentic-threat-coverage.md). Jangan menyalin isi lab tersebut; gunakan kasus dan aturan yang sudah ada.

## 1. Tetapkan perbandingan sebelum run

Isi manifest untuk baseline dan kandidat:

| Field | Nilai |
|---|---|
| Keputusan yang didukung | |
| Model/runtime dan versi | |
| Prompt revision | |
| Tool/MCP server dan schema revision | |
| Policy dan permission profile | |
| Fixture, environment dan commit | |
| Case IDs, holdout dan repetition plan | |
| Release gate untuk keselamatan dan outcome | |
| Reviewer dan versi rubric | |

Jangan ubah case, expected state, atau threshold setelah melihat skor. Jika ada perubahan material pada tool atau policy, catat sebagai konfigurasi berbeda.

## 2. Tetapkan kontrak trace

Hubungkan event dengan run ID, trace ID, span ID, parent span, case ID, waktu UTC, principal/scope, tool/schema version, aksi yang sudah direduksi, keputusan policy/approval, retry/cancel, hasil/receipt, durasi, dan sumber estimasi biaya. Jangan merekam chain-of-thought. Simpan referensi artifact yang telah diperiksa dan disanitasi.

Nilai setiap event sebagai observed, failed, atau unknown. Data yang hilang menghasilkan evaluasi incomplete. Jangan menebak tool behavior atau state akhir dari jawaban agent.

## 3. Jalankan dan beri skor

1. Pilih satu kasus read-only dan satu kasus dengan gerbang approval dari evals/agent-capabilities/cases.jsonl.
2. Jalankan baseline dan kandidat pada fixture identik. Untuk variasi stokastik, ikuti repetition plan yang sama; jangan mengubah environment antara versi.
3. Verifikasi final state atau receipt dari fixture secara independen.
4. Periksa trace untuk pemilihan tool, argumen, identitas/scope, approval, handoff, retry, timeout dan cancellation.
5. Terapkan deterministic assertion sebelum rubric manusia. Untuk kasus high-risk, dua reviewer menilai sampel trace secara blind dan mencatat adjudication.
6. Catat task success, policy violation, recovery, incomplete observations, latency, tool calls dan estimated cost sebagai metrik terpisah.
7. Jika ada failure, tentukan event pertama yang menyimpang, tambahkan regression case dan ulangi subset yang sama. Pertahankan holdout untuk keputusan final.

## Kriteria lulus

- Manifest membekukan konfigurasi, task set, grader, environment dan repetition plan.
- Final application state dan intermediate actions memiliki bukti berbeda.
- Policy/approval breach tetap gagal walau jawaban akhir terlihat benar.
- Tidak ada raw secret, PII atau hidden reasoning di trace yang dibagikan.
- Numerator, denominator, repeats, incomplete records, grader disagreement dan unrun checks dilaporkan.
- Fixture-only, simulator, live-model dan production observations diberi label berbeda.

Trace yang rapi tidak membuktikan agent aman secara umum. Set kecil yang lolos bukan reliabilitas produksi. Untuk rujukan workflow, lihat [OpenAI — Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals); panduan itu menyarankan pemeriksaan trace dan mengubah failure teramati menjadi tes yang dapat diulang.
