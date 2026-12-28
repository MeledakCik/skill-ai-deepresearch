# Audit pendalaman v18.2.0

## Ringkasan bukti

| Area | Bukti dan batas |
| --- | --- |
| Tindakan alat | [Pilot](../evals/tool-runtime/runs/v18.2.0-01/summary.json) menjalankan operasi file lokal melalui harness pada 36 tugas. Tiga kondisi masing-masing 36/36. Model memberi keputusan secara batch. |
| Efisiensi | Pilot memakai 107.540 token tanpa skill, 146.713 dengan skill lengkap, dan 112.731 dengan panduan ringkas. Seluruh panggilan dihitung. Panduan ringkas memakai sekitar 23,2% lebih sedikit token dari skill lengkap pada run ini. |
| Challenge | [12 tugas](../evals/tool-runtime/runs/v18.2.0-challenge-01/summary.json) lulus pada ketiga kondisi. Token base 80.767, skill 112.554, selective 103.967. Referensi challenge dipilih penulis dan dimuat sesuai label. |
| Uji terpisah | [30 tugas](../evals/tool-runtime/runs/v18.2.0-holdout-01/summary.json) lulus pada ketiga kondisi. Token tanpa skill 123.699, skill lengkap 173.716, panduan selektif 157.963. Panduan selektif memakai sekitar 9,1% lebih sedikit token dari skill lengkap. |
| Routing | [24 prompt dua pengulangan](../evals/skill-routing/multi/runs/v18.2.0-01/summary.json) menghasilkan 44/48 kecocokan penuh, presisi mikro 1,00 dan recall 0,951. Dua label memerlukan tinjauan karena alur skill tetangga sudah mencakup hasilnya. |
| MCP | [Matriks HTTP](../evals/mcp-interop/results/v18.2.0-http.json) menguji empat pasangan Python/TypeScript pada loopback, token sintetis, penolakan scope/tenant, pembatalan dari klien, pembacaan ulang dan tanda terima idempoten. |
| Computer/Phone | [Uji browser](../evals/agent-capabilities/adapters/browser/test/cross-app.test.mjs) mengoperasikan dua origin lokal dengan clipboard, akun dan tanda terima. [Android](../evals/fixtures/android/app/src/androidTest/java/dev/depup/agentfixture/CapabilityFixtureTest.java) memeriksa review, pembatalan dan rotasi melalui emulator. |
| Mutasi | [Empat mutasi kebijakan](../evals/mutation-lab/results/v18.2.0.json) terdeteksi oleh tes pada salinan sementara. Baseline lulus. |
| Governance | [Fixture kebijakan](../evals/runtime-policy/policy.py) memeriksa scope, tenant, persetujuan terkait payload, pencabutan dan idempotensi. Persetujuan disimulasikan oleh harness. |

## Keterbatasan

Kasus dibuat oleh proyek. Pengulangan dan batch tidak memberikan sampel independen. Semua kondisi pilot lulus sehingga belum ada bukti peningkatan kualitas. Mode selective memakai deskripsi ringkas dan dapat meminta referensi. Pada pilot tidak ada permintaan referensi. Mode challenge memakai pilihan referensi yang ditandai penulis. Pada challenge penghematan selective terhadap skill lengkap sekitar 7,6%. Uji terpisah berisi 10 templat buatan proyek dengan masing-masing tiga variasi. Kasus ini dibekukan sebelum run dan belum dinilai secara independen. Base memakai token paling sedikit pada ketiga rangkaian. Biaya uang memerlukan data tagihan. Uji HTTP belum memeriksa penerbitan/refresh OAuth lintas SDK atau pembatalan di sisi server. Lab OAuth Python tersedia terpisah. Uji ponsel menggunakan emulator Android. iOS memerlukan Xcode dan perangkat atau simulator Apple.

## Keputusan katalog

Katalog tetap 37 skill. Pemeriksaan berikut memetakan langkah kerja kandidat ke skill yang ada. Angka merupakan penilaian manual atas lima langkah yang ditulis di sini, bukan hasil pengukuran statistik.

| Kandidat | Langkah yang sudah tercakup | Keputusan |
| --- | --- | --- |
| Workflow automation | Pemilihan alat, izin, tindakan, verifikasi dan pemulihan pada MCP Workspace serta AI Engineering | Gabung ke Z1/Z4 dan C10/C17 |
| Knowledge graph | Identitas entitas, sumber edge, invalidasi, retrieval pada AI Engineering dan Codebase Memory | Perkuat C10/Z2, tinjau model graf mandiri bila dibutuhkan |
| Simulation and optimization | Asumsi, seed, sensitivitas, perbandingan pada Research Data Analysis | Perkuat W/C19; optimasi berkendala kompleks masih perlu studi kebutuhan |
| Data warehouse | Grain, dimension key, CDC, backfill dan rekonsiliasi pada Database and Storage serta Business Intelligence | Perkuat C19/C29 |
| Browser automation | Seleksi target, tindakan, verifikasi, pemulihan dan regresi pada MCP Workspace dan Software Testing | Gabung Z1/Z4/X |
| Agent runtime governance | Identitas, scope, persetujuan, audit dan evaluasi pada Application Security dan Agent Evaluation | Gabung V/C24 |

Aturan overlap 40% mengutamakan referensi yang sudah ada. Kasus batas baru ditambahkan ke korpus pengembangan. Skill baru memerlukan hasil berulang, pemicu positif dan negatif yang berbeda, serta bukti kebutuhan yang belum tercakup. Kandidat belum memenuhi dasar itu.

## Sumber teknis

- [OpenAI Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals) menjelaskan evaluasi hasil dan tindakan antara.
- [MCP Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) dan [Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) menjelaskan batas otorisasi HTTP.
- [AndroidWorld](https://github.com/google-research/android_world) menyediakan contoh benchmark emulator dengan pemeriksaan hasil yang tersimpan. Lab ini memakai fixture sendiri dan belum menjalankan AndroidWorld.
