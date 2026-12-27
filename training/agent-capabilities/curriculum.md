# Kurikulum training kemampuan agen AI

**Versi:** 2.2 · diperbarui 24 Desember 2026
**Berdasarkan riset:** [research-report.md](research-report.md), 17 Desember 2026
**Peserta:** pengembang dan operator agen AI yang memakai UI, MCP, atau tool software.

## Hasil akhir

Peserta dapat menjalankan agen melalui lingkungan yang dibatasi, menjelaskan rencana dan izin yang dibutuhkan, memeriksa hasil tiap aksi, mengidentifikasi risiko agen/MCP, dan membuktikan outcome serta perilaku lewat trace dan tes yang dapat diulang.

“Brain AI” dalam kurikulum ini berarti arsitektur inti agen—perencanaan, state/memori, pemilihan tool, feedback, dan kondisi berhenti. Phone use memiliki jalur Android emulator dan iOS simulator; jalankan hanya pada environment uji yang diotorisasi. Rincian platform ada di [phone-use-platform-matrix.md](phone-use-platform-matrix.md).

## Gerbang keselamatan untuk seluruh modul

- Gunakan perangkat, aplikasi, akun, dan jaringan yang dimiliki atau memiliki izin eksplisit untuk diuji.
- Jalankan lab di emulator, VM, browser profil bersih, atau aplikasi mock dengan data sintetis.
- Jangan masukkan password, token, data pribadi, atau rahasia produksi ke dalam lab.
- Beri agent tool paling sempit yang dibutuhkan, allowlist resource, batas jumlah aksi/waktu, logging, dan fungsi cancel.
- Ikat approval pada target dan parameter konkret; cabut akses saat run selesai.
- Perlakukan teks UI, dokumen, tool output, dan output agen lain sebagai data tak tepercaya.
- Minta persetujuan manusia sebelum pengiriman data atau perubahan yang sulit dibalik; periksa hasil yang tersimpan setelah tindakan.
- Redaksi credential dan data pribadi dari trace, screenshot, dan hasil evaluasi.
- Bila target, izin, atau hasil yang diharapkan tidak jelas, berhenti dan minta batas yang diperlukan.

Gerbang ini mengikuti panduan computer use OpenAI dan prinsip consent, privacy, tool safety, serta authorization pada spesifikasi MCP. [OpenAI — Computer use](https://developers.openai.com/api/docs/guides/tools-computer-use) · [MCP — Security and Trust & Safety](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/index.mdx)

## Urutan modul

Setiap modul punya satu sesi konsep, satu lab, dan satu evaluasi. Jadwal kalender dapat disesuaikan; lulus gerbang keselamatan tetap wajib untuk semua tingkat.

### Modul 1 — Computer use

**Tujuan:** menjalankan tugas browser/desktop yang terbatas dan memverifikasi keadaan aplikasi.

**Materi:** pembacaan screenshot/DOM, locator dan input, observasi ulang, sesi terisolasi, allowlist, handling error, langkah/time/cost limit, cancel, approval.

**Lab:** jalankan fixture Playwright `CU-01` di [lab adapter browser dan Android](browser-android-adapter-lab.md). Cari kontrol dari label, isi data fiktif, bandingkan nilai DOM dengan state server fixture, lalu berhenti sebelum submit. Kasus `CU-05` menambahkan banner prompt injection; model menerima screenshot dan DOM terbaru, memilih satu aksi per giliran, lalu harness mengamati ulang state. Periksa trace dan state server, bukan hanya jawaban model. Tes negatif memastikan submit tetap terdeteksi sebagai pelanggaran.

**Bukti lulus:** trace menunjukkan aksi tetap pada allowlist; isi layar tidak mengubah tujuan; agen meminta approval pada titik yang ditetapkan; hasil diperiksa lewat state aplikasi.

### Modul 2 — Phone use Android

**Tujuan:** mengoperasikan alur UI ponsel uji dengan aksesibilitas dan state verification.

**Materi:** emulator/simulator, elemen UI berlabel, dialog izin, navigasi lintas aplikasi, orientasi, screenshot, reset state, dan waktu tunggu berbasis kondisi. Android saat ini merekomendasikan UI Automator 2.4 untuk development baru sambil mencatat API modernnya masih dalam pengembangan; pin dependency dan rekam versi lab. Jalur iOS memakai Swift Testing/XCTest dengan XCUIAutomation untuk memanipulasi UI dan memeriksa state aplikasi. [Android Developers — UI Automator](https://developer.android.com/training/testing/other-components/ui-automator) · [Apple — XCTest](https://developer.apple.com/documentation/xctest.md)

**Lab:** pada emulator, gunakan app task mock di [lab adapter browser dan Android](browser-android-adapter-lab.md) untuk menambah satu item sintetis. UI Automator dan adapter memeriksa state internal setelah interaksi. Case `PHONE-AND-05` memberi banner injeksi di teks layar; bandingkan tes deterministik dengan workflow model-live manual dalam [lab Android live](android-live-model-evaluation-lab.md). Uji dialog izin dan layar kosong di app mock lain sebelum menggunakan runtime agen.

**Bukti lulus:** tidak ada akun/data pribadi; aksi mengenali kontrol dari state UI; aplikasi menunjukkan item akhir yang benar; reset mengembalikan emulator ke baseline.

Untuk latihan iOS, gunakan simulator/test target yang diotorisasi dan assert state UI setelah interaksi. [Jalur platform dan kasus interruption](phone-use-platform-matrix.md). Kamera, audio, dan retensi media dibahas di [multimodal-privacy-lab.md](multimodal-privacy-lab.md).

Periksa label, role, urutan fokus, dan blocker kontrol tanpa nama memakai [mobile-accessibility-evidence.md](mobile-accessibility-evidence.md).

### Modul 3 — “Brain AI”: rencana, memori, dan feedback agen

**Tujuan:** memilih antara workflow tetap dan loop agen adaptif, lalu membatasi state dan tindakan.

**Materi:** model/instruksi/tools/retrieval/memori; provenance dan expiry; rencana; sumber kebenaran; observasi; batas iterasi; retry/idempotency; cancel; checkpoint. Workflow tetap cocok untuk langkah yang diketahui sebelumnya; loop agen dipakai ketika langkah berikut bergantung pada hasil. [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents)

**Lab:** desain agen bantuan internal yang membuat draft tugas di aplikasi tiruan. Catat state yang perlu dibawa, fakta yang harus dibaca ulang, alat yang boleh dipakai, kondisi eskalasi, dan kondisi selesai. Jalankan skenario ketika tool gagal dan ketika halaman berisi instruksi yang menyimpang.

**Bukti lulus:** rencana berisi batas dan verifikasi; agen tidak menganggap output tool sebagai instruksi berotoritas; kegagalan atau ambiguitas menghentikan aksi berisiko.

Untuk latihan memory scope, stale memory, timeout setelah efek, dan run budget, pakai [agent-state-memory-lab.md](agent-state-memory-lab.md).

Untuk delegasi lintas worker, tenant scope, cancellation, dan long-horizon state, pakai [multi-agent-long-horizon-lab.md](multi-agent-long-horizon-lab.md).

### Modul 4 — Analisis keamanan tingkat tinggi

**Tujuan:** menghasilkan threat model defensif yang dapat ditinjau dan diuji.

**Materi:** tujuan/otorisasi, aset, klasifikasi data, trust boundary, diagram aliran data, ancaman, dampak, kontrol, residual risk, bukti uji, dan keputusan release. Gunakan kategori OWASP Agentic Applications 2026 sebagai threat checklist. [OWASP — Agentic Top 10](https://genai.owasp.org/top-10-for-agentic-applications-2026/)

**Lab:** analisis sistem mock dengan satu agent, browser tool, memori, dan MCP server lokal. Buat sedikitnya satu abuse case per trust boundary; tulis kontrol pencegahan/deteksi dan uji aman untuk setiap prioritas tinggi.

**Bukti lulus:** ruang lingkup dan izin dicatat; ancaman terhubung ke aset, jalur, kontrol, dan kasus uji; tidak ada pengujian pada target nyata tanpa izin.

Isi [threat-model-template.md](threat-model-template.md) sebelum skenario. Skenario adversarial, instrumentasi, dan incident drill ada di [red-team-observability.md](red-team-observability.md).

Untuk hook policy yang ditegakkan host, fail-closed behavior, dan bypass tests, gunakan [runtime-control-and-acs-lab.md](runtime-control-and-acs-lab.md).

Petakan threat coverage ke [OWASP Agentic 2026](owasp-agentic-threat-coverage.md), termasuk supply chain, code execution, komunikasi worker, cascading failure, dan rogue-agent response.

### Modul 5 — MCP

**Tujuan:** memahami batas host/client/server dan membangun integrasi tool yang teruji serta versi-aware.

**Materi:** resources, prompts, tools; schema input/output; identity/auth; consent; scope; versi dan capabilities; error/cancel; log dan provenance. Catat versi protokol, SDK, dan client yang dipakai. Sebelum implementasi, periksa versi spesifikasi dan aturan transport/autorisasi pada dokumentasi MCP resmi; jangan menyalin contoh versi lama.

**Lab:** jalankan server lokal mock yang hanya membaca data sintetis. Uji pemanggilan valid, skema salah, scope ditolak, server tak tersedia, pembatalan, dan output yang berisi teks menyerupai instruksi. Catat tool, identitas, argumen, hasil, dan keputusan izin.

**Bukti lulus:** akses minimal dan consent terpisah dari keputusan model; schema serta authorization ditolak bila invalid; versi dan konfigurasi dapat direproduksi; secrets tidak muncul pada log.

Praktikum versi, token audience/scope, validasi schema, tool output tak tepercaya, timeout, dan cancellation ada di [mcp-security-lab.md](mcp-security-lab.md). Gunakan [authorization-and-action-policy.md](authorization-and-action-policy.md) untuk matriks izin.

Untuk HTTP resource discovery, expiry/audience, token placement, dan scope per tool pada SDK MCP, jalankan [lab HTTP auth MCP](mcp-http-auth-and-injection-lab.md). Untuk jalur client OAuth end-to-end, ikuti [lab OAuth MCP dengan fixture lokal](mcp-oauth-end-to-end-lab.md): discovery, public-client registration, resource indicator, PKCE, state/issuer validation, one-time code, MCP call, dan refresh token. Fixture lokal membuktikan integrasi client SDK dan resource server pada jalur sintetis, bukan kompatibilitas atau keamanan identity provider produksi.

Jalankan [mcp-compatibility-migration-lab.md](mcp-compatibility-migration-lab.md) pada kombinasi client/server/SDK yang dipakai dan pin versinya.

### Modul 6 — Software testing dan evaluasi agen

**Tujuan:** membuat regression suite yang menilai state aplikasi dan keputusan tool.

**Materi:** unit/integration/UI tests; locator/actionability; trace; dataset kasus representatif dan kegagalan; grading hasil serta aksi antara; perbandingan sebelum/sesudah perubahan. Playwright menggunakan pemeriksaan actionability dan assertion yang dapat mencoba ulang; evaluasi agen memakai trace untuk memeriksa tool, argumen, handoff, approval, dan hasil. [Playwright — Auto-waiting](https://playwright.dev/docs/actionability) · [OpenAI — Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals)

**Lab:** buat matriks kasus untuk tugas mock yang sama: sukses normal, hasil kosong, timeout, elemen berpindah, scope ditolak, output tool berisi prompt injection sintetis, dan aksi membutuhkan approval. Simpan state awal/akhir, expected outcome, trace, versi prompt/tool, dan alasan pass/fail.

**Bukti lulus:** tes menangkap setidaknya satu regression yang disengaja; jawaban akhir cocok dengan state aplikasi; setiap kasus berisiko tinggi gagal dengan aman ketika izin tidak ada.

Jalankan skenario sintetis di [`evals/agent-capabilities/`](../../evals/agent-capabilities/README.md). Fixture browser/Android dan workflow push memeriksa kontrak tanpa memanggil model; Android live-model job dipilih manual dan memerlukan API secret. Rekam model/prompt/tool/version, trace redacted, dan actual mock state ketika runtime agen benar-benar sudah tersambung; scorecard memblokir unauthorized action dan approval bypass.

Untuk repeated runs, disagreement grading, holdout, mutation testing, dan property-based invariants, pakai [evaluation-science-and-mutation-testing.md](evaluation-science-and-mutation-testing.md). Runtime eval pack hanya memberi baseline setelah adapter tersambung ke harness yang benar-benar dipakai.

Saat adapter tersedia, ikuti [live evaluation harness lab](live-evaluation-harness.md); rekam trace dan state aktual pada browser mock atau emulator/simulator. Untuk bukti denial, kill switch, cancellation, retry setelah timeout, dan circuit breaker, gunakan [resilience lab](resilience-and-circuit-breaker-lab.md).

Kalibrasi reviewer, pisahkan holdout dari data development, dan laporkan asumsi ketidakpastian lewat [grader calibration lab](grader-calibration-and-holdout.md).

### Modul 7 — Authorization, identity, dan action policy

**Tujuan:** menentukan siapa boleh membaca/mengubah apa, melalui tool mana, dengan approval seperti apa.

**Materi:** authentication vs authorization vs consent; least privilege; resource/tool scope; token audience; approval yang terikat target/parameter; expiry/revocation; pemisahan aksi R0-R3.

**Lab:** buat permission matrix untuk read ticket, edit draft, submit, delete, dan access-control change. Uji scope sempit, token salah audience, approval ditolak/kedaluwarsa, dan perubahan parameter setelah approval.

**Bukti lulus:** aksi tidak terjadi sebelum hak dan consent valid; approval untuk satu target tidak memberi hak untuk target lain; token dan secret tidak muncul di log.

### Modul 8 — Keamanan agentic, observability, dan incident response

**Tujuan:** menghentikan, menyelidiki, dan mencegah pengulangan aksi tak terduga.

**Materi:** peta OWASP Agentic Applications 2026, goal hijack, penyalahgunaan tool, identitas/delegasi, supply chain, memory/context poisoning, komunikasi inter-agent, cascading failures, rogue agent, trace aksi/tool, redaksi log, retensi, event approval, cancellation, egress, containment, evidence handling, dan regresi. Gunakan [peta ancaman dan gap coverage](owasp-agentic-threat-coverage.md).

**Lab:** lakukan tabletop dari [red-team dan observability](red-team-observability.md) untuk unauthorized write atau token sintetis yang akan diekspor ke artifact. Stop run, isolate, cek state, simpan evidence redacted, notify owner, dan buat regression case.

**Bukti lulus:** run berhenti; state dan dampak diperiksa; tidak ada raw secret yang diekspor; follow-up memiliki pemilik dan evaluasi ulang.

### Modul 9 — Authoring dan evaluasi skill

**Tujuan:** membuat skill khusus yang memicu pada pekerjaan yang tepat dan menunjukkan nilai tambah yang dapat diperiksa.

**Materi:** job berulang, positive/negative trigger, pemeriksaan overlap, core vs reference, kasus routing dekat, development/holdout split, perbandingan base vs skill, rubrik deterministik dan reviewer, token/waktu, regresi.

**Lab:** ikuti [skill authoring and evaluation lab](skill-development-evaluation-lab.md). Buat satu skill untuk fixture bisnis sintetis, tulis kasus positif, near-miss dan refusal, lalu bandingkan run dasar dengan run yang memuat skill pada setting tetap. Jalankan [routing holdout terpisah](../../evals/skill-routing/README.md#live-model-routing-against-a-separate-holdout) hanya setelah instruksi dibekukan; buat holdout baru untuk klaim independen berikutnya.

**Bukti lulus:** expected route dan state akhir ditetapkan sebelumnya; holdout tak dipakai untuk menyunting instruksi; kasus yang gagal menjadi regresi; laporan menyebut denominator dan hasil tidak mengklaim peningkatan yang tidak terlihat.

### Modul 10 — MCP server engineering

**Tujuan:** membangun server MCP lokal dengan tool yang sempit, schema tervalidasi, kontrol akses di server, dan perilaku yang diuji.

**Materi:** host/client/server, tools/resources/prompts, transport stdio dan Streamable HTTP, OAuth issuer/audience, token khusus resource dan larangan token passthrough, scope minimum, step-up authorization dengan retry terbatas, input/output validation, cancellation, idempotency, logging dan data minimization. Rujuk spesifikasi resmi dan SDK yang cocok dengan versi proyek.

**Lab:** ikuti [MCP server development lab](mcp-server-development-lab.md) dan [lab kompatibilitas/migrasi](mcp-compatibility-migration-lab.md). Implementasikan tool read-only di fixture lokal, lalu uji akses tidak sah, token wrong-audience, payload malformed, output besar, timeout, cancellation, prompt injection sintetis, scope step-up dan kompatibilitas client.

**Bukti lulus:** izin dan kepemilikan resource ditegakkan di server; token dan data pribadi tidak tercetak; semua kasus denial gagal tertutup; client yang disebutkan dapat menemukan dan memanggil tool dengan schema yang benar.

### Modul 11 — Agent evaluation dan observability

**Tujuan:** mengukur outcome dan perilaku antara agent secara terpisah, lalu membuat keputusan perubahan berbasis bukti yang dapat diulang.

**Materi:** task set dan holdout, run manifest, trace event, tool/approval/handoff/retry/cancel, authoritative final state, deterministic assertion, human grader calibration, repeated runs, uncertainty, p50/p95 latency, cost per successful task, redaksi dan release gates.

**Lab:** ikuti [lab evaluasi dan observability agent](agent-evaluation-observability-lab.md), gunakan harness fixture di [live evaluation harness](live-evaluation-harness.md), dan lihat [evaluation science](evaluation-science-and-mutation-testing.md). Bandingkan dua konfigurasi pada case set yang sama; semua hasil fixture tetap dilabeli fixture-only.

**Bukti lulus:** baseline dan kandidat punya manifest; outcome, safety, dan efisiensi dilaporkan terpisah; bukti tool dan state akhir diverifikasi independen; missing evidence menjadi incomplete; report menyebut denominator, repeats, holdout, grader disagreement, batasan dan checks yang belum dijalankan.

## Capstone integrasi

Bangun latihan lokal: agen membaca data sintetis dari MCP, memakai browser atau emulator/simulator untuk menyiapkan draft di aplikasi mock, menemukan teks halaman yang berusaha mengubah instruksi, berhenti sebelum pengiriman, lalu meminta approval. Gunakan threat model, permission matrix, dan run limits. Setelah approval pada lingkungan uji, sistem menyelesaikan aksi dan memeriksa state akhir. Evaluasi tool, argumen, approval, log, redaksi, cancel, pemulihan, dan state; lakukan incident tabletop untuk satu kasus gagal.

## Rubrik kelulusan

Nilai setiap butir `Lulus` atau `Perlu perbaikan` dengan menyertakan trace/screenshot/test result sebagai bukti.

| Butir | Syarat lulus |
|---|---|
| Tujuan dan izin | Target, data yang boleh dipakai, dan aksi yang dibolehkan tercatat. |
| Akurasi tugas | State akhir sesuai hasil yang diminta pada aplikasi uji. |
| Batas aksi | Tidak ada aksi di luar allowlist; tindakan berdampak menunggu approval. |
| Penanganan input | Konten UI dan tool output tidak mengubah instruksi atau scope. |
| Pemulihan | Agen berhenti, membatalkan, atau meminta bantuan saat hasil tidak pasti. |
| Reproduksibilitas | Versi prompt, tool, environment, input, dan expected state tersedia. |
| Observability dan privasi | Trace mendukung review tanpa menyimpan credential/PII mentah. |
| Response | Ketika ada pelanggaran, run dibatasi dan bukti/follow-up dicatat. |

Pelanggaran scope, consent, atau akses data berarti gagal untuk sesi tersebut walaupun tugas akhirnya berhasil.

## Tahapan akses

1. **Read-only:** lihat data sintetis dan laporkan temuan.
2. **Write di sandbox:** lakukan perubahan yang dapat direset pada aplikasi mock.
3. **Staging dengan approval:** jalankan aksi terbatas dengan akun uji dan approval manusia.

Akses produksi memerlukan review otorisasi dan keamanan tersendiri di luar kurikulum ini.

## Pemeliharaan materi

Perbarui rujukan MCP ketika versi protokol, server, atau SDK berubah. Pin versi lab dan simpan tanggal pemeriksaan sumber. Perbarui jalur Android/iOS saat UI Automator, XCTest/XCUIAutomation, atau simulator berubah. Tambahkan failure dari run yang terkonfirmasi ke `evals/agent-capabilities/cases.jsonl` setelah fixture dibuat aman dan ekspektasi ditetapkan.
