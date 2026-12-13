# Use Case Diagram - Sistem Rental Kendaraan

Dokumen pendukung untuk [`UML_Class_Diagram.md`](UML_Class_Diagram.md) dan
[`Sequence_Diagram.md`](Sequence_Diagram.md).

## 1. Aktor

| Aktor | Deskripsi |
|---|---|
| **Admin** | Pengelola sistem: mengurus armada, pelanggan, persetujuan sewa, pengembalian, laporan, dan backup data. |
| **Pelanggan** | Penyewa: mendaftar akun, mengajukan sewa, memantau status, dan mengelola profilnya sendiri. |

## 2. Diagram Use Case

```mermaid
flowchart LR
    Admin(["Admin"])
    Pelanggan(["Pelanggan"])

    subgraph Sistem["Sistem Rental Kendaraan"]
        direction TB
        UC01(["Login"])
        UC02(["Registrasi akun pelanggan"])
        UC03(["Kelola kendaraan<br/>tambah / edit / hapus"])
        UC04(["Kelola pelanggan<br/>tambah / edit / nonaktifkan"])
        UC05(["Buat akun & reset password pelanggan"])
        UC06(["Proses sewa langsung"])
        UC07(["Setujui / tolak pengajuan sewa"])
        UC08(["Ubah jadwal sewa"])
        UC09(["Catat pengembalian & denda"])
        UC10(["Lihat laporan & ekspor CSV"])
        UC11(["Kelola akun sendiri"])
        UC12(["Backup database"])
        UC13(["Lihat katalog kendaraan"])
        UC14(["Ajukan pengajuan sewa"])
        UC15(["Pantau status pengajuan"])
        UC16(["Lihat riwayat & pembayaran"])
        UC17(["Ubah profil sendiri"])
        UC18(["Halaman uji sistem"])
    end

    Admin --> UC01
    Admin --> UC03
    Admin --> UC04
    Admin --> UC06
    Admin --> UC07
    Admin --> UC08
    Admin --> UC09
    Admin --> UC10
    Admin --> UC11
    Admin --> UC12
    Admin --> UC18

    Pelanggan --> UC02
    Pelanggan --> UC13
    Pelanggan --> UC14
    Pelanggan --> UC15
    Pelanggan --> UC16
    Pelanggan --> UC17
    Pelanggan --> UC11

    UC05 -.->|include| UC04
    UC07 -.->|include| UC08
    UC09 -.->|include| UC10
    UC14 -.->|include| UC13
    UC02 -.->|include| UC01
```

Catatan: pelanggan hanya bisa melihat data miliknya sendiri. Pemeriksaan hak akses
dilakukan di `RentalController` (method `_milik_sendiri_atau_admin` dan
`_pastikan_admin`), bukan di tampilan.

## 3. Skenario Use Case Utama

### UC-01 Login

| Bagian | Isi |
|---|---|
| Aktor | Admin, Pelanggan |
| Pra-kondisi | Akun sudah terdaftar dan aktif |
| Alur utama | 1. Aktor mengisi username dan password.<br/>2. Controller mencari akun, memeriksa hash password, dan status aktif.<br/>3. Controller menetapkan `pelaku` dan view menampilkan dashboard sesuai peran. |
| Alur alternatif | Password salah -> `AutentikasiError`; akun nonaktif -> `AkunNonaktifError`. |
| Pasca-kondisi | Sesi login aktif dengan peran yang sesuai. |

### UC-02 Registrasi Akun Pelanggan

| Bagian | Isi |
|---|---|
| Aktor | Pelanggan |
| Pra-kondisi | Belum punya akun |
| Alur utama | 1. Aktor mengisi ID pelanggan, nama, NIK 16 digit, no. HP, alamat, SIM, username, dan password.<br/>2. Controller memvalidasi format dan keunikan NIK/username.<br/>3. Pelanggan dan akun disimpan, lalu aktor login. |
| Alur alternatif | Validasi gagal -> pesan error dan isian form dipertahankan. |
| Pasca-kondisi | Akun pelanggan aktif dan terhubung ke data pelanggan. |

### UC-06 / UC-14 Pengajuan Sewa

| Bagian | Isi |
|---|---|
| Aktor | Pelanggan (mengajukan), Admin (memproses langsung) |
| Pra-kondisi | Pelanggan terdaftar, kendaraan berstatus tersedia |
| Alur utama | 1. Aktor memilih kendaraan, tanggal mulai, dan tanggal kembali.<br/>2. Controller menghitung durasi dan biaya.<br/>3. Transaksi dibuat berstatus `menunggu` beserta pembayaran. |
| Alur alternatif | Kendaraan tidak tersedia -> `KendaraanTidakTersediaError`; SIM tidak sesuai -> `SIMTidakSesuaiError`; tanggal salah -> `TanggalKembaliTidakValidError`. |
| Pasca-kondisi | Pengajuan masuk daftar persetujuan admin. |

### UC-07 Setujui / Tolak Pengajuan

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Pra-kondisi | Ada transaksi berstatus `menunggu` |
| Alur utama | 1. Admin membuka halaman Persetujuan.<br/>2. Admin menekan Setujui -> `Penyewaan.setujui()` memanggil `Kendaraan.sewakan()` dan mencatat riwayat.<br/>3. Status menjadi `aktif`. |
| Alur alternatif | Tolak -> status `ditolak`; ubah jadwal -> `Penyewaan.ubah_jadwal()` dan biaya dihitung ulang. |
| Pasca-kondisi | Kendaraan berstatus disewa atau pengajuan ditolak. |

### UC-09 Catat Pengembalian

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Pra-kondisi | Ada transaksi berstatus `aktif` |
| Alur utama | 1. Admin memilih transaksi yang dikembalikan dan tanggal kembali.<br/>2. `Penyewaan.selesaikan()` menghitung keterlambatan dan denda.<br/>3. `Kendaraan.kembalikan()` mengembalikan status tersedia.<br/>4. Pembayaran denda dibuat bila terlambat. |
| Alur alternatif | Transaksi sudah selesai -> `RentalError`; kendaraan tidak sedang disewa -> `KendaraanTidakDisewaError`. |
| Pasca-kondisi | Status transaksi `selesai`, denda masuk laporan pendapatan. |

### UC-10 Lihat Laporan

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Pra-kondisi | Sudah login sebagai admin |
| Alur utama | 1. Admin membuka halaman Laporan.<br/>2. Controller mengirim ringkasan pendapatan, rekap per jenis, dan grafik bulanan.<br/>3. Admin dapat mengunduh CSV. |
| Alur alternatif | Belum ada transaksi -> ringkasan nol, bukan error (`DataLaporanKosongError` hanya untuk struk tanpa data). |
| Pasca-kondisi | Laporan ditampilkan dan/atau diunduh. |

### UC-12 Backup Database

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Pra-kondisi | File `database/data.json` ada dan valid |
| Alur utama | 1. Admin menekan tombol backup.<br/>2. `Penyimpanan.buat_backup()` menyalin file ke `data.json.bak` dan `backups/data_*.json`.<br/>3. Backup lama dipangkas maksimal 20 file. |
| Alur alternatif | Gagal menulis -> `PenyimpananError`. |
| Pasca-kondisi | Salinan data bertanggal tersedia. |

## 4. Matriks Hak Akses

| Fitur | Admin | Pelanggan |
|---|---|---|
| Dashboard statistik seluruh sistem | Ya | Tidak |
| CRUD kendaraan dan pelanggan | Ya | Tidak |
| Persetujuan, ubah jadwal, pengembalian | Ya | Tidak |
| Laporan pendapatan dan backup | Ya | Tidak |
| Katalog, pengajuan sewa, status | Ya | Ya (data sendiri) |
| Riwayat dan pembayaran | Ya | Ya (data sendiri) |
| Ubah profil dan password | Ya | Ya (akun sendiri) |
