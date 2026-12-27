# Lab: OAuth MCP end-to-end dengan fixture lokal

## Tujuan

Latih pemeriksaan alur OAuth MCP dari penemuan metadata sampai pemanggilan tool, termasuk batas resource, PKCE, validasi callback, dan refresh token.

## Prasyarat

- Python dan dependensi MCP yang dipin di `evals/agent-capabilities/adapters/mcp/requirements.txt`.
- Akses ke checkout lokal. Lab ini tidak membutuhkan akun identity provider, API key, atau layanan produksi.

Pasang dependensi bila diperlukan:

```powershell
python -m pip install -r evals/agent-capabilities/adapters/mcp/requirements.txt
```

## Jalankan

```powershell
python -m unittest discover -s evals/agent-capabilities -p "test_mcp_oauth_e2e.py" -v
```

Klien SDK memakai transport HTTPX ke aplikasi ASGI in-process. Aplikasi yang sama menjalankan resource server MCP dan authorization server sintetis; semua akun, kode, token, tiket, dan state disimpan di memori selama tes.

## Alur yang diperiksa

1. Klien menemukan Protected Resource Metadata MCP, lalu metadata authorization server.
2. Klien mendaftarkan public client sintetis dan meminta authorization code dengan resource indicator, scope minimum, state, dan PKCE `S256`.
3. Callback dengan state yang salah atau issuer yang salah ditolak sebelum pertukaran kode.
4. Token endpoint memverifikasi client, redirect URI, resource, verifier PKCE, dan penggunaan kode satu kali.
5. Access token yang resource dan scope-nya sesuai dapat membaca tiket sintetis melalui tool MCP.
6. Setelah access token dinonaktifkan di fixture, server menolak permintaan; klien memakai refresh token untuk resource yang sama dan mengulangi panggilan.

## Praktik

- Pastikan tes callback state dan issuer gagal tertutup serta tool tidak dipanggil.
- Periksa bahwa replay authorization code menghasilkan `invalid_grant`.
- Tinjau kasus refresh token dengan resource berbeda. Pastikan token ditolak dan tetap dapat dipakai pada permintaan yang benar setelah itu.
- Tinjau assertion agar hanya mencatat tipe grant dan resource uji, bukan nilai token.
- Catat versi SDK dan pisahkan kegagalan discovery, callback, token exchange, dan resource authorization saat melaporkan hasil.

## Kriteria selesai

- Tes alur berhasil, penolakan state, penolakan issuer, serta refresh lulus.
- Hanya tiket sintetis yang dibaca; state tool-call menunjukkan tidak ada panggilan pada callback yang ditolak.
- Bukti run menyebut versi SDK, kasus yang dijalankan, dan batas fixture.

## Batas bukti

Authorization server dalam lab ini adalah fixture, bukan implementasi OAuth untuk deployment. Tes tidak memeriksa login pengguna, consent nyata, TLS, penyimpanan rahasia, rotasi kunci, konfigurasi multi-tenant, perilaku identity provider, atau interoperabilitas semua host MCP. SDK klien dipin untuk kompatibilitas proyek; cek dokumentasi SDK terkini sebelum memilih API untuk produk baru.
