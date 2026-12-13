# Logbook Kelompok - Sistem Rental Kendaraan

**Mata kuliah:** Pemrograman Berorientasi Objek (INF2516)
**Tema:** Sistem Rental Kendaraan (sewa mobil dan motor)
**Periode logbook:** Pertemuan 10 sampai 16 (sesuai penugasan)
**Anggota:** 4 orang, satu anggota memegang satu class utama

| Anggota | Nama | NIM | Class yang dipegang |
|---|---|---|---|
| A | Imam Taufiq N | 60225055 | Laporan |
| B | Gulam Nuzul Kautsar | 60225127 | Penyewaan |
| C | Reyhan Mochamad Ikhbal | 60225098 | Pelanggan |
| D | Firgiawan Zhaliam | 60225081 | Kendaraan (Mobil, Motor) |

Dokumen desain pendukung: [`UML_Class_Diagram.md`](UML_Class_Diagram.md).

## Rekap Pertemuan

| Pertemuan | Topik | Fokus kelompok | Output utama |
|---|---|---|---|
| 10 | Antarmuka konsol | Menu konsol dan uji alur sewa end-to-end | `main.py` |
| 11 | Milestone desain | Finalisasi UML class diagram dan pembagian class | `docs/UML_Class_Diagram.md` |
| 12 | Streamlit dasar | Entry point, tema, sidebar per role, dashboard | `app.py`, `views/tema.py`, `views/dashboard_view.py` |
| 13 | CRUD kendaraan dan pelanggan | Foto, ekspor CSV, NIK tersamar, akun pelanggan | `views/kendaraan_view.py`, `views/pelanggan_view.py` |
| 14 | Alur sewa web | Pengajuan, persetujuan, ubah jadwal, pengembalian + denda | `views/sewa_view.py`, `pages/6_Persetujuan.py`, `pages/10_Pengembalian.py` |
| 15 | Persistensi data | Penulisan JSON atomik, backup, migrasi, log perubahan | `database/penyimpanan.py` |
| 16 | Pengujian dan dokumentasi | Unit test, pengujian RBAC, README, panduan pengguna, demo | `tests/`, `README.md`, `CARA_PAKAI.md` |

## Logbook per Anggota

### Pertemuan 10 - Antarmuka konsol

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Menambah menu cetak struk dan rekap laporan di konsol | Menu laporan `main.py` | Output berantakan; solusi: format tabel sederhana | (ttd) |
| Gulam Nuzul Kautsar | Menyusun menu sewa, persetujuan, dan pengembalian di konsol | Menu transaksi `main.py` | Input salah membuat program berhenti; solusi: `try-except` di loop menu | (ttd) |
| Reyhan Mochamad Ikhbal | Menyusun menu pelanggan dan login di konsol | Menu pelanggan `main.py` | Login gagal berulang; solusi: batas percobaan dan pesan jelas | (ttd) |
| Firgiawan Zhaliam | Menyusun menu kendaraan dan uji alur lengkap dari awal sampai akhir | `main.py` versi konsol | Data uji mengotori data asli; solusi: pakai salinan database | (ttd) |

### Pertemuan 11 - Milestone desain

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Mendesain class `Laporan`: atribut `_data`, method `tambah`, `jumlah_transaksi`, `cetak_struk`, `total_pendapatan`, `rekap_per_jenis`, dan exception `DataLaporanKosongError` | `docs/UML_Class_Diagram.md` | Bingung apakah `Laporan` menyimpan data sendiri atau mengambil dari `Penyewaan`. Solusi: `Laporan` menyimpan list `Penyewaan` yang sudah diproses (aggregation) | (ttd) |
| Gulam Nuzul Kautsar | Mendesain class `Penyewaan`: atribut `_kendaraan`, `_pelanggan`, `_hari`, `_selesai`, method `total_biaya` dan `proses`, serta exception `KendaraanTidakTersediaError` | `docs/UML_Class_Diagram.md` | Bingung batas tanggung jawab validasi antara `Penyewaan`, `Kendaraan`, dan `Pelanggan`. Solusi: `Penyewaan` mengecek status lalu memanggil method milik class lain | (ttd) |
| Reyhan Mochamad Ikhbal | Mendesain class `Pelanggan`: atribut `_id_pelanggan`, `_nama`, `_riwayat`, `_terdaftar`, method `daftar`, `cari`, `tambah_riwayat`, `get_riwayat`, serta exception `PelangganTidakTerdaftarError` | `docs/UML_Class_Diagram.md` | Bingung cara menjamin ID pelanggan unik. Solusi: dictionary milik class (`_terdaftar`) dengan ID sebagai key | (ttd) |
| Firgiawan Zhaliam | Mendesain class `Kendaraan` beserta turunan `Mobil` dan `Motor`: atribut, `hitung_biaya` (polymorphism), dan exception `TarifTidakValidError` | `docs/UML_Class_Diagram.md` | Bingung menentukan method yang di-override di `Mobil` dan `Motor`. Solusi: `hitung_biaya()` dibuat di class induk, lalu di-override di tiap turunan | (ttd) |

### Pertemuan 12 - Streamlit dasar

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Membuat kerangka halaman laporan dan ringkasan angka pendapatan | `views/laporan_view.py` | Angka belum sinkron dengan data; solusi: ambil dari controller | (ttd) |
| Gulam Nuzul Kautsar | Membuat kerangka halaman sewa dan daftar transaksi | `views/sewa_view.py` | Halaman reset setiap interaksi; solusi: state disimpan di `st.session_state` | (ttd) |
| Reyhan Mochamad Ikhbal | Membuat halaman login dan registrasi pelanggan | `views/auth_view.py` | Form registrasi hilang saat validasi gagal; solusi: nilai form disimpan di session state | (ttd) |
| Firgiawan Zhaliam | Menyiapkan `app.py`, tema, dan sidebar berbeda untuk admin dan pelanggan | `app.py`, `views/tema.py`, `views/komponen.py` | Menu pelanggan menampilkan menu admin; solusi: guard role di `komponen.py` | (ttd) |

### Pertemuan 13 - CRUD kendaraan dan pelanggan

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Menambahkan ringkasan per jenis kendaraan pada halaman laporan | Rekap per jenis | Rekap salah saat data kosong; solusi: tangani data kosong lebih dulu | (ttd) |
| Gulam Nuzul Kautsar | Menambahkan filter status transaksi dan detail pembayaran | Filter transaksi | Filter tidak reset; solusi: tombol reset filter | (ttd) |
| Reyhan Mochamad Ikhbal | Melengkapi CRUD pelanggan: NIK tersamar, detail, riwayat, reset password, nonaktifkan akun | `views/pelanggan_view.py` | NIK tampil penuh di tabel; solusi: masking di tampilan | (ttd) |
| Firgiawan Zhaliam | Melengkapi CRUD kendaraan: pencarian, filter status, foto, ekspor CSV | `views/kendaraan_view.py` | Foto besar memperlambat halaman; solusi: foto diperkecil sebelum disimpan | (ttd) |

### Pertemuan 14 - Alur sewa web

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Menambahkan grafik penyewaan per bulan dan ekspor CSV laporan | Grafik bulanan, ekspor CSV | Bulan tanpa transaksi hilang dari grafik; solusi: semua bulan ditampilkan | (ttd) |
| Gulam Nuzul Kautsar | Melengkapi pengajuan, persetujuan/penolakan, ubah jadwal, dan pengembalian + denda | `pages/3_Sewa.py`, `pages/6_Persetujuan.py`, `pages/10_Pengembalian.py` | Denda salah saat kembali tepat waktu; solusi: keterlambatan minimum 0 hari | (ttd) |
| Reyhan Mochamad Ikhbal | Melengkapi dashboard pelanggan, katalog, status pengajuan, dan profil | `pages/7_Sewa_Saya.py`, `pages/8_Profil_Saya.py` | Pelanggan bisa membuka data pelanggan lain; solusi: cek kepemilikan data | (ttd) |
| Firgiawan Zhaliam | Menyesuaikan ketersediaan kendaraan setelah persetujuan dan pengembalian | Status kendaraan otomatis | Status tidak kembali tersedia; solusi: `kembalikan()` dipanggil di controller | (ttd) |

### Pertemuan 15 - Persistensi data

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Memastikan laporan tetap benar setelah data dimuat ulang | Uji muat ulang laporan | Data laporan hilang setelah restart; solusi: laporan dibangun ulang dari transaksi | (ttd) |
| Gulam Nuzul Kautsar | Menjaga snapshot biaya dan denda saat data lama dimigrasi | Migrasi transaksi lama | Biaya lama berubah mengikuti tarif baru; solusi: ambil dari tagihan pembayaran lama | (ttd) |
| Reyhan Mochamad Ikhbal | Memastikan akun pelanggan dan hash password ikut tersimpan | Persistensi akun | Akun hilang setelah restart; solusi: ikut disimpan di `data.json` | (ttd) |
| Firgiawan Zhaliam | Membuat penulisan JSON atomik, backup rolling/bertanggal, dan log perubahan | `database/penyimpanan.py` | File rusak menimpa data baik; solusi: validasi dulu, file rusak tidak ditimpa | (ttd) |

### Pertemuan 16 - Pengujian dan dokumentasi

| Anggota | Aktivitas | Output | Kendala dan solusi | Paraf |
|---|---|---|---|---|
| Imam Taufiq N | Menulis unit test laporan dan memeriksa hasil rekap pendapatan | `tests/test_laporan.py` | Uji memakai data asli; solusi: folder sementara `tempfile` | (ttd) |
| Gulam Nuzul Kautsar | Menulis unit test alur sewa, persetujuan, pengembalian, dan denda | `tests/test_penyewaan.py`, `tests/test_controller.py` | Waktu uji bergantung tanggal hari ini; solusi: tanggal uji ditentukan | (ttd) |
| Reyhan Mochamad Ikhbal | Menulis unit test autentikasi, RBAC, dan CRUD pelanggan | `tests/test_auth.py`, `tests/test_crud.py` | Uji login sulit diulang; solusi: database uji terpisah tiap test | (ttd) |
| Firgiawan Zhaliam | Menulis unit test kendaraan/pembayaran, menyusun README dan panduan pengguna, menyiapkan demo | `tests/test_kendaraan.py`, `tests/test_pembayaran.py`, `README.md`, `CARA_PAKAI.md` | Dokumentasi tidak sesuai kode; solusi: README diperiksa ulang saat demo | (ttd) |

## Penugasan Mandiri per Anggota

Setiap anggota mengerjakan bagiannya secara mandiri, lalu hasilnya direview bersama
pada pertemuan berikutnya. Berikut penugasan mandiri beserta statusnya.

### A. Imam Taufiq N (60225055) - Laporan

| Penugasan mandiri | Berkas | Status |
|---|---|---|
| Class `Laporan`: tambah data, jumlah transaksi, cetak struk, total pendapatan, rekap per jenis | `models/laporan.py` | Selesai |
| Perhitungan pendapatan sewa + denda dan rekap per jenis kendaraan | `controllers/rental_controller.py` | Selesai |
| Halaman laporan: ringkasan, grafik bulanan, riwayat, ekspor CSV | `views/laporan_view.py`, `pages/4_Laporan.py` | Selesai |
| Unit test laporan | `tests/test_laporan.py` | Selesai |

### B. Gulam Nuzul Kautsar (60225127) - Penyewaan

| Penugasan mandiri | Berkas | Status |
|---|---|---|
| Class `Penyewaan`: status transaksi, snapshot biaya, perhitungan denda | `models/penyewaan.py` | Selesai |
| Alur pengajuan, persetujuan/penolakan, ubah jadwal, pengembalian | `controllers/rental_controller.py` | Selesai |
| Halaman sewa, persetujuan, dan pengembalian | `views/sewa_view.py`, `pages/3_Sewa.py`, `pages/6_Persetujuan.py`, `pages/10_Pengembalian.py` | Selesai |
| Unit test penyewaan dan alur controller | `tests/test_penyewaan.py`, `tests/test_controller.py` | Selesai |

### C. Reyhan Mochamad Ikhbal (60225098) - Pelanggan

| Penugasan mandiri | Berkas | Status |
|---|---|---|
| Class `Pelanggan`: registry ID unik, riwayat sewa, validasi identitas | `models/pelanggan.py` | Selesai |
| Class `Pengguna`: akun, role, hash password, status aktif | `models/pengguna.py` | Selesai |
| CRUD pelanggan, registrasi mandiri, reset password, nonaktifkan akun | `views/pelanggan_view.py`, `views/auth_view.py`, `pages/2_Pelanggan.py`, `pages/9_Pengaturan_Akun.py` | Selesai |
| Unit test autentikasi, RBAC, dan CRUD pelanggan | `tests/test_auth.py`, `tests/test_crud.py`, `tests/test_pelanggan.py` | Selesai |

### D. Firgiawan Zhaliam (60225081) - Kendaraan (Mobil, Motor)

| Penugasan mandiri | Berkas | Status |
|---|---|---|
| `Kendaraan` (ABC) beserta `Mobil` dan `Motor`, `hitung_biaya()` polymorphism | `models/kendaraan.py` | Selesai |
| CRUD kendaraan, pencarian, filter status, foto, ekspor CSV | `views/kendaraan_view.py`, `pages/1_Kendaraan.py` | Selesai |
| Persistensi JSON atomik, backup, migrasi data, log perubahan | `database/penyimpanan.py`, `database/seed.py` | Selesai |
| Tema, sidebar per role, dan halaman uji sistem | `views/tema.py`, `views/komponen.py`, `pages/5_Uji_Sistem.py` | Selesai |
| Unit test kendaraan dan pembayaran | `tests/test_kendaraan.py`, `tests/test_pembayaran.py` | Selesai |

## Catatan

- Kolom **Paraf** diisi tanda tangan ketua kelompok saat pemeriksaan mingguan.
- Logbook dimulai dari Pertemuan 10 sesuai penugasan, sampai Pertemuan 16.
  Isi Pertemuan 11 sama dengan dokumen milestone desain sebelumnya.
- Data uji pada unit test memakai NIK/HP dummy dan folder sementara, sehingga
  tidak mengubah `database/data.json` asli.
