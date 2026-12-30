# Lab jembatan CLI dan MCP

Referensi desain [CLI-Anything](https://github.com/HKUDS/CLI-Anything/tree/34f519533bc175d2fe287ab8316b0dd99bb9cc43) menunjukkan pendekatan membangun antarmuka CLI untuk aplikasi. Lihat [harness sumber](https://github.com/HKUDS/CLI-Anything/blob/34f519533bc175d2fe287ab8316b0dd99bb9cc43/cli-anything-plugin/HARNESS.md). Proyek upstream berlisensi Apache-2.0. Lab ini implementasi sintetis mandiri dan tidak memasang CLI-Hub atau menjalankan kode upstream.

Klien MCP lokal memanggil tiga alat dengan argumen terbatas. `inspect_project` membaca keadaan, `preview_project` memperlihatkan rencana perubahan tanpa menulis, dan `update_project` memeriksa persetujuan. Respons diperiksa terhadap skema dan identitas operasi. Server menjalankan executable Python tetap tanpa shell. CLI membaca dan memperbarui satu berkas pada direktori sementara. Persetujuan fixture berasal dari host dan terikat pada hash payload. Uji memeriksa penolakan, revisi, pengulangan ID operasi, dan tanda terima tersimpan.

~~~powershell
python -m pip install -r evals/agent-capabilities/adapters/mcp/requirements.txt
python -m unittest discover -s evals/cli-mcp -p "test_*.py" -v
~~~

Fixture memercayai direktori dan proses host lokal. Hash persetujuan ini hanya simulasi, tanpa autentikasi pengguna produksi. Untuk deployment nyata, terapkan identitas, izin per resource, isolasi proses, pembatasan output saat streaming, audit dan penyimpanan tanda terima transaksional. Uji ini belum mencakup aplikasi CLI-Anything yang sebenarnya atau server jarak jauh.
