# Deep Research Domain Council

**Koleksi 37 skill untuk agen AI** bagi riset, analisis, desain, rekayasa perangkat lunak, keamanan, operasi, dan alur kerja agen. Rilis **19.4.0**.

Skill adalah panduan kerja yang dipilih sesuai tugas. Koleksi ini tidak menyediakan model AI, mesin pencari, API, atau layanan runtime; hasil mengikuti model, tools, dan izin yang tersedia di aplikasi AI Anda.

| Informasi | Detail |
| --- | --- |
| Versi | 19.4.0 |
| Koleksi | 37 skill fokus; referensi dimuat saat diperlukan |
| Format | Agent Skills dan adaptor instruksi lintas platform |
| Lisensi | MIT — [teks lisensi](LICENSE) |
| Pemegang hak cipta | Cikawan (Kasyaf) dan Ival Ramzi |

## Kegunaan

- Menyusun riset berbasis sumber, tinjauan literatur, perbandingan, dan brief keputusan.
- Menganalisis data, menulis dokumen akademik, serta merumuskan kebutuhan produk.
- Merancang antarmuka, membuat tulisan yang jelas, dan merencanakan produksi video AI.
- Membangun, menguji, mengamankan, merilis, dan memelihara software serta infrastruktur.
- Mengembangkan dan mengevaluasi agen AI, server MCP, dan workflow berbasis komputer atau ponsel.

## Fitur utama

- **Instalasi aman** dengan pratinjau, persetujuan, backup otomatis dan pemulihan.
- **Pemilihan beberapa skill** berdasarkan tujuan dan dependensi, lengkap dengan pemeriksaan bukti terpisah. Lihat [panduan v19](evals/release19/README.md) dan [hasil 111 tugas](evals/release19/report.json).
- **Pemilihan alat** menyesuaikan kemampuan, izin, cakupan dan anggaran yang diberikan aplikasi. Untuk mencoba verifikasi angka di PowerShell, jalankan `Get-Content evals/focus19/example.json -Raw | python scripts/number_check.py --auto`. Hasil yang sesuai adalah `matched` dengan perubahan 40,54 poin persentase.
- **Hitung tanpa alat** memakai petunjuk sesuai operasi. Contoh permintaan langsung, “Hitung saldo bersih dari pemasukan 325 dan 275 serta biaya 125 dan 75. Tanpa alat, cek pendapatan, biaya dan saldo secara terpisah.” Hasil acuannya 600, 200, dan 400. Untuk mencoba rencana perbaikan di PowerShell, jalankan `Get-Content evals/math19/example.json -Raw | python scripts/task_plan.py`. Status `draft` berarti angka masih memerlukan pemeriksaan.
- **Hitung bersyarat dan data unik** membedakan baris dari kode, mempertahankan nol di depan, dan memeriksa batas inklusif. Gunakan `case_ids` dan `answer_width` bila setiap kasus harus dijawab dengan jumlah bilangan bulat yang sama. [Lihat contoh, hasil uji GPT-6 dan batasannya](evals/count19/README.md).
- **Irisan tiga daftar** memakai tanda keanggotaan per kode. Satu kode yang ada di ketiga daftar masuk sekali dalam kelompok minimal dua dan dikeluarkan dari kelompok tepat dua. [Lihat contoh dan hasil GPT-6 pada penalaran tinggi](evals/overlap19/README.md).
- **Arsip v19.3.0 GPT-6 tanpa alat** memakai arahan singkat saat host mengirim `model: gpt-6-luna` dan `effort: high`. Dalam 504 kasus, permintaan biasa unggul pada penalaran tinggi (486 lawan 469). Panduan dengan skema wajib unggul pada penalaran rendah (350 lawan 324). Hasil ini terbatas pada pengujian tersebut.
- **Bukti v19.2.0** mencakup [504 kasus tanpa alat, 37 soal khusus skill, dan 1.110 pemeriksaan otomatis](evals/math19/README.md). Gunakan [laporan v19.1.0](evals/focus19/README.md) untuk hasil SQLite sebelumnya dan [catatan v19.0.0](evals/field19/platforms.json) untuk cakupan sembilan aplikasi.
- **Empat tingkat pemeriksaan** menyesuaikan kedalaman dengan risiko dan kompleksitas. Pelajari [25 latihan](training/agent-capabilities/precision-v18.6.md) dan [hasil dua model pemilihan skill](evals/precision/README.md).
- **Cara mengecek hasil** di setiap skill menjelaskan tindakan, bukti yang harus dicari dan kapan tugas perlu diteruskan ke skill lain.
- **Perencana lokal** membandingkan estimasi waktu, token dan biaya, serta menandai penyimpanan yang belum terkonfirmasi. Lihat [contoh penggunaan dan 20 latihan](training/agent-capabilities/foundation-v18.5.md).
- **Skill fokus:** 37 panduan dengan pemicu positif dan batas cakupan yang jelas.
- **Referensi on-demand:** detail mendalam dipisah dari instruksi inti agar hanya dimuat saat relevan.
- **Dukungan lintas host:** direktori native dan adaptor instruksi; kemampuan tiap host dapat berbeda.
- **Riset yang dapat diperiksa:** sumber primer, pemeriksaan silang, bukti berlawanan, batasan, dan tautan pendukung.
- **Evaluasi tugas kode:** enam tugas berpasangan memeriksa kode hasil model dengan tes lokal, waktu dan token.
- **MCP lintas SDK:** matriks stdio Python dan TypeScript memeriksa discovery dan batas tenant.
- **Training dan evaluasi:** eval kemampuan agen memiliki 172 kasus sintetis dalam 18 suite, dengan materi untuk browser, Android, MCP, dan metode evaluasi.
- **Pemeriksaan distribusi:** uji paket memeriksa keenam arsip platform, seluruh skill dan referensi, berkas host wajib, serta versi manifest.
- **OAuth MCP:** fixture end-to-end lokal memeriksa discovery, PKCE, state/issuer, resource binding, penggunaan kode satu kali, panggilan tool, dan refresh token.
- **Audit seluruh katalog:** 37 keputusan berpasangan, pemeriksaan salinan native, serta regresi routing lintas skill. [Lab audit](evals/catalog-audit/README.md).
- **CLI dan MCP:** panduan pemilihan CLI, validasi izin dan tanda terima, serta [lab jembatan lokal](evals/cli-mcp/README.md) yang merujuk [CLI-Anything](https://github.com/HKUDS/CLI-Anything).
- **Distribusi dari satu sumber:** generator menyelaraskan salinan skill, adaptor, manifest, dan arsip platform.

## Katalog skill

### Riset, analisis, dan produk

| Skill | Kegunaan |
| --- | --- |
| `deep-research-council` | Riset mendalam, tinjauan literatur, pemeriksaan fakta, dan brief keputusan. |
| `research-data-analysis` | Kualitas data, statistik, rancangan studi, ketidakpastian, dan sensitivitas. |
| `academic-writing` | Skripsi, tesis, disertasi, paper, proposal, dan laporan akademik. |
| `product-discovery-and-specs` | PRD, prioritas fitur, metrik, dan kriteria penerimaan. |

### Desain dan komunikasi

| Skill | Kegunaan |
| --- | --- |
| `web-ui-design` | UI halaman produk, responsivitas, aksesibilitas, dan adaptasi screenshot. |
| `ui-component-motion` | Komponen interaktif, animasi, dan akses keyboard. |
| `natural-writing` | Penulisan dan penyuntingan yang jelas, spesifik, dan alami. |
| `ai-video-production` | Brief, storyboard, shot list, prompt, iterasi, dan pemeriksaan hak penggunaan. |

### Rekayasa perangkat lunak

| Skill | Kegunaan |
| --- | --- |
| `project-scaffolding` | Fondasi proyek baru, keputusan arsitektur, quality rails, dan vertical slice. |
| `platform-migration` | Riset kelayakan migrasi web, Android, iOS, desktop, dan macOS. |
| `database-and-storage` | Model data, query, indeks, migrasi, cache, dan pemulihan. |
| `api-backend-architecture` | Kontrak API, pagination, idempotency, rate limit, retry, dan evolusi layanan. |
| `debugging-and-observability` | Diagnosis lewat log, metrik, trace, dan profiling. |
| `software-testing` | Strategi, implementasi, review, dan diagnosis tes unit sampai mobile. |
| `android-compose` | Arsitektur Android dengan Kotlin dan Jetpack Compose. |
| `technical-docs-and-adr` | ADR, RFC, diagram, runbook, dan dokumentasi engineering. |
| `performance-and-cost-engineering` | Latensi, bottleneck, sumber daya, dan biaya per unit. |
| `release-engineering` | Versi, artefak, pemeriksaan rilis, rollout, dan rollback. |
| `ios-development` | SwiftUI, siklus scene, penyimpanan dan pemulihan draf. |
| `desktop-development` | Jendela, IPC, akses berkas dan pemulihan aplikasi desktop. |
| `accessibility-engineering` | Audit alur keyboard dan teknologi bantu beserta pemeriksaan ulang. |
| `document-intelligence` | OCR, tabel dan verifikasi data dengan lokasi halaman. |
| `business-intelligence` | Definisi KPI, dashboard dan rekonsiliasi sumber. |
| `localization-engineering` | Katalog pesan, plural, arah teks dan format lokal. |

### Keamanan dan operasi

| Skill | Kegunaan |
| --- | --- |
| `application-security` | Threat model dan review keamanan aplikasi web/API milik pengguna. |
| `skill-security-audit` | Audit skill, plugin, dan skrip untuk akses rahasia, eksekusi, dan supply chain. |
| `incident-response-and-forensics` | Preservasi bukti dan respons atas dugaan kompromi. |
| `infrastructure-iac` | Infrastruktur cloud, IaC, CI/CD, observability, backup, dan DR. |

### Agen dan alur kerja

| Skill | Kegunaan |
| --- | --- |
| `ai-llm-engineering` | Aplikasi LLM, RAG, kebijakan tool, structured output, dan routing model. |
| `agent-evaluation-observability` | Benchmark dan trace konfigurasi agen lintas versi atau run. |
| `skill-development-and-evaluation` | Pembuatan skill, routing, pembanding, holdout, dan regresi perilaku. |
| `mcp-server-development` | Server MCP, tool, resource, transport, autentikasi, dan otorisasi. |
| `mcp-workspace` | Operasi MCP, CLI, browser, komputer, ponsel, dan file yang diizinkan. |
| `codebase-memory` | Catatan proyek yang dapat diverifikasi antar sesi dan worktree. |
| `hermes-agent` | Konfigurasi Hermes Agent, profil, skill, memori, dan MCP. |
| `token-efficiency` | Mengurangi konteks yang terbuang tanpa kehilangan bukti atau hasil. |
| `usage-limit-recovery` | Checkpoint dan pemulihan pekerjaan setelah sesi atau kuota terputus. |

## Cara memakai

1. Pilih skill berdasarkan hasil kerja yang dibutuhkan.
2. Berikan tujuan, konteks, batasan, dan format hasil. Sertakan repo, data, sumber, atau lingkungan uji yang boleh dipakai.
3. Jika host mendukung pemanggilan eksplisit, sebut ID skill, misalnya `$deep-research-council` atau `$software-testing`. Jika tidak, minta tugasnya dengan jelas dan biarkan host memilih skill.
4. Tinjau hasil, bukti, batasan, dan dampak tindakan sebelum menggunakannya.

Contoh riset:

> Deep research: bandingkan dua layanan hosting untuk situs dokumentasi statis tim kami. Batas anggaran Rp150.000 per bulan. Tabelkan harga dan batas pemakaian dengan tautan ke dokumentasi resmi.

Contoh review keamanan:

> Threat-model API ini dan review otorisasi lintas tenant pada kode lokal. Tunjukkan bukti file/baris dan sarankan perbaikan yang dapat diuji.

Panduan Q/S/D/X mengatur kedalaman **tugas riset**: Quick untuk satu fakta, Standard untuk pertanyaan terbatas, Deep untuk keputusan atau klaim yang diperdebatkan, dan Extended untuk tinjauan sistematis dengan cakupan yang eksplisit.

## Instalasi

### Pasang satu skill di proyek

Salin folder skill lengkap dari `skills/`, termasuk `SKILL.md` dan referensi yang dipakai, ke direktori platform:

| Host | Direktori proyek |
| --- | --- |
| OpenCode | `.opencode/skills/<skill-id>/` |
| Codex | `.agents/skills/<skill-id>/` |
| Claude Code | `.claude/skills/<skill-id>/` |
| Gemini CLI | `.gemini/skills/<skill-id>/` atau `.agents/skills/<skill-id>/` |
| GitHub Copilot | `.github/skills/<skill-id>/` |
| Cursor, Windsurf, Cline, Roo Code | Gunakan rule/adaptor yang dijelaskan di [panduan platform](adapters/PLATFORMS.md). |

Untuk ChatGPT, Gemini app, DeepSeek, atau API, gunakan adaptor instruksi di `adapters/`. Lihat [adapters/PLATFORMS.md](adapters/PLATFORMS.md) untuk rincian host dan batas dukungan.

### Pasang koleksi untuk CLI

Siapkan Python 3.12 dan tinjau daftar perubahan di Windows PowerShell.

~~~powershell
pwsh -File scripts/install.ps1 -DryRun
pwsh -File scripts/install.ps1
~~~

Di macOS, Linux atau WSL jalankan pratinjau sebelum pemasangan.

~~~bash
bash scripts/install.sh --dry-run
bash scripts/install.sh
~~~

Berkas lama dicadangkan sebelum penggantian. Konflik memerlukan persetujuan. Skill pribadi dan direktori lama tetap dipertahankan. [Panduan pemulihan, instalasi dan batas atomisitas](evals/release19/README.md).

### Buat arsip platform

~~~bash
python scripts/sync.py --claude
python scripts/sync.py --codex
python scripts/sync.py --gemini
python scripts/sync.py --copilot
python scripts/sync.py --opencode
python scripts/sync.py --hermes
~~~

Arsip platform ditulis ke direktori induk repositori. Gunakan `python scripts/sync.py --zip` untuk arsip penuh.

## Batas penggunaan

- Skill tidak menjamin kebenaran, keamanan, atau kualitas hasil. Periksa bukti dan keluaran sebelum bertindak.
- Skill tidak memberikan akses baru. Akses web, kode, file, aplikasi, komputer, dan ponsel mengikuti kemampuan serta izin host.
- Gunakan hanya akun, perangkat, repo, dan sistem yang memang diizinkan. Ikuti gerbang approval untuk tindakan berdampak.
- Verifikasi dokumentasi resmi sebelum memakai instruksi yang bergantung pada versi.

## Struktur repositori

~~~text
deep-research-domain-council-plugin/
├── skills/                         # 37 skill dan referensinya
├── deep-research-domain-council/   # spesifikasi induk untuk generator
├── adapters/                       # adaptor lintas platform dan chat
├── evals/                          # evaluasi routing dan kemampuan agen
├── training/                       # kurikulum, lab, dan materi belajar
├── docs/                           # audit dan dokumentasi
├── scripts/sync.py                 # bangun ulang distribusi
├── scripts/install.ps1             # instalasi Windows
├── scripts/install.sh              # instalasi macOS/Linux/WSL
└── LICENSE                         # MIT dan atribusi
~~~

## Pemeriksaan lokal

~~~bash
python scripts/test_distribution.py
python scripts/release.py
python evals/release19/benchmark.py
python evals/precision/run.py
python -m unittest evals.test_precision
python evals/foundation/run.py
python -m unittest evals.test_foundation evals.test_workflow_recovery
python -m unittest discover -s evals/agent-capabilities -p "test_*.py"
npm test --prefix evals/agent-capabilities/adapters/browser
~~~

Petunjuk Android terdapat di [README adapter Android](evals/agent-capabilities/adapters/android/README.md). Regresi emulator managed berjalan di GitHub Actions. Job Android live-model bersifat opt-in, memerlukan secret `OPENAI_API_KEY` dan dispatch manual, serta dapat memakai API berbayar.

## Training dan dokumentasi

- [Latihan 20 aspek fondasi v18.5](training/agent-capabilities/foundation-v18.5.md) dengan sasaran, perubahan kondisi, serta kriteria lulus.
- [Pemeriksaan fondasi](evals/foundation/README.md) dan [laporan per skill](evals/foundation/report.json).
- [Penilaian semantik v18.4](evals/semantic-grading/README.md) mencakup rubrik 37 skenario, penilaian tanpa label kondisi, kalibrasi, dan verifikasi hasil.
- [Latihan penilaian dan adjudikasi](training/agent-capabilities/semantic-grading-v18.4.md)
- [Audit katalog v18.3](docs/catalog-audit-v18.3.0.md)

- [Lab tindakan alat dan efisiensi](evals/tool-runtime/README.md)
- [Lab pendalaman v18.2](training/agent-capabilities/field-labs-v18.2.md)
- [Audit pendalaman v18.2](docs/skill-expansion-audit-v18.2.0.md)
- [Routing beberapa skill](evals/skill-routing/multi/README.md)

- [Lab pendalaman v18.1](training/agent-capabilities/field-labs-v18.1.md)
- [Evaluasi tugas kode dan hasil](evals/real-task-benchmark/README.md)
- [Matriks MCP lintas SDK](evals/mcp-interop/README.md)
- [Audit pendalaman v18.1](docs/skill-expansion-audit-v18.1.0.md)

- [Kurikulum training agen](training/agent-capabilities/curriculum.md)
- [Lab OAuth MCP end-to-end](training/agent-capabilities/mcp-oauth-end-to-end-lab.md)
- [Lab smoke test paket skill](training/agent-capabilities/platform-package-smoke-lab.md)
- [Eval pack kemampuan agen](evals/agent-capabilities/README.md)
- [Audit perluasan v18.0.0](docs/skill-expansion-audit-v18.0.0.md)
- [Panduan platform](adapters/PLATFORMS.md)
- [Riwayat perubahan](CHANGELOG.md)

## Lisensi dan atribusi

Repositori ini menggunakan [MIT License](LICENSE).

**Hak cipta © 2026 Cikawan (Kasyaf) dan Ival Ramzi.**

## Evaluasi v18.0

Katalog memiliki 37 skill. Routing v2 berisi 117 prompt dengan label terpisah, termasuk permintaan tanpa skill dan klarifikasi. Hasil yang tersimpan mencatat 113/117 benar pada pengulangan pertama. Pengulangan kedua gagal diselesaikan. Lihat [hasil routing](evals/skill-routing/runs/v2-20261228-01/summary.json).

[Benchmark keputusan berpasangan](evals/skill-routing/paired/runs/dec-20261228-01/summary.json) menjalankan 24 skenario sintetis dengan dan tanpa panduan skill. Keduanya mendapat 24/24. Hasil ini belum menunjukkan peningkatan pada skenario tersebut. Latihan pilihan ganda ini tidak menjalankan alat atau mengukur keberhasilan tugas nyata.

Jalankan ulang benchmark dengan python evals/skill-routing/paired/run.py --model MODEL --out DIREKTORI_BARU. Perintah membutuhkan Codex CLI yang sudah masuk dan dapat memakai kuota model. Lihat [lab evaluasi v18](training/agent-capabilities/evaluation-v18.md) untuk batas bukti dan langkah pemeriksaan.

[Lab evaluasi v18](training/agent-capabilities/evaluation-v18.md) · [Audit katalog](docs/skill-expansion-audit-v18.0.0.md)

Run routing tambahan [v2-02](evals/skill-routing/runs/v2-20261228-02/summary.json) juga mencatat 113/117 benar. Kedua run memakai prompt yang sama.

## Evaluasi v18.1

Enam tugas kode sintetis lulus pada kedua kondisi, masing-masing 6/6 pada dua run dengan tugas yang sama. Model mengembalikan kode tanpa memakai alat, lalu harness menjalankan tes lokal. Hasil ini belum menunjukkan manfaat umum skill. [Ringkasan dan batas evaluasi](evals/real-task-benchmark/runs/v18.1.0-02/summary.json)

Untuk mengulang dengan Codex CLI yang sudah masuk:
~~~powershell
python evals/real-task-benchmark/run.py --model MODEL --out DIREKTORI_BARU
~~~
Panggilan dapat memakai kuota akun. Pemeriksaan kebijakan terbatas dan biaya tagihan belum tersedia. Matriks MCP lokal lulus pada empat pasangan SDK melalui stdio. HTTP OAuth dan perangkat nyata memerlukan pengujian terpisah.

## Evaluasi v18.2

Pilot 36 tugas menjalankan tindakan file melalui harness lokal. Ketiga kondisi lulus 36/36. Panduan selektif memakai 112.731 token dan skill lengkap 146.713 token. Tanpa skill tercatat 107.540 token. Pengukuran menggunakan batch dan tugas sintetis. Lihat [hasil](evals/tool-runtime/runs/v18.2.0-01/summary.json) serta [challenge](evals/tool-runtime/runs/v18.2.0-challenge-01/summary.json) untuk batas hasil.

Matriks MCP HTTP dan stdio menguji empat pasangan Python dan TypeScript. [Hasil HTTP](evals/mcp-interop/results/v18.2.0-http.json) mencakup otorisasi token sintetis, pembatalan dari klien, dan tanda terima idempoten. Pengujian OAuth penuh tersedia sebagai lab terpisah.


## Evaluasi v18.5

Pada penilaian v18.4, 16 dari 37 jawaban dengan skill memenuhi seluruh kriteria. Dari 21 jawaban parsial, 12 kurang dalam verifikasi, delapan dalam tindakan dan satu dalam keduanya. Rilis ini menambahkan langkah khusus per skill dan memeriksa 37 contoh catatan bukti dengan 370 variasi termasuk kontrol. Angka tersebut mengukur perilaku pemeriksa terhadap data sintetis. Peningkatan kualitas jawaban memerlukan pengujian model baru pada tugas terpisah.

## Evaluasi v18.6

Teks inti 37 panduan berubah dari 134.628 menjadi 113.355 karakter. Jumlah ini dihitung dengan akhir baris LF. Pada 370 skenario pemilihan skill, dua model lokal menempatkan tujuan yang benar di urutan pertama sebanyak 214 dan 213 kali menggunakan ringkasan sesuai bahasa. Dengan deskripsi lengkap hasilnya 168 dan 161. [Laporan](evals/precision/report.json) menyertakan rincian kedua bahasa, kecocokan tiga teratas, dan hasil per skill. Pengurangan karakter tidak mengukur token jawaban atau peningkatan keberhasilan tugas pengguna.
