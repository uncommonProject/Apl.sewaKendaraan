# Desain Sistem Rental Kendaraan

Tugas Besar Pemrograman Berorientasi Objek (INF2516) - dokumen desain final.

**Tema:** Sistem Rental Kendaraan (sewa mobil dan motor)
**Arsitektur:** MVC (model - view - controller) dengan penyimpanan JSON.

Dokumen ini menggabungkan milestone desain Pertemuan 11 dengan hasil implementasi
akhir, sehingga diagram di bawah sudah sesuai dengan kode di repository.

Dokumen terkait:

- [`logbook.md`](logbook.md) - logbook mingguan dan penugasan mandiri.
- [`Use_Case_Diagram.md`](Use_Case_Diagram.md) - aktor dan use case.
- [`Sequence_Diagram.md`](Sequence_Diagram.md) - alur login, sewa, dan pengembalian.

## 1. Kebutuhan Sistem

### Kebutuhan fungsional

| Kode | Kebutuhan | Class / komponen pemegang |
|---|---|---|
| F-01 | Melihat daftar kendaraan beserta status (Tersedia/Disewa) | `Kendaraan` |
| F-02 | Mendaftarkan pelanggan baru (ID unik, nama wajib, NIK 16 digit) | `Pelanggan`, `RentalController` |
| F-03 | Memproses sewa: cek pelanggan terdaftar, cek kendaraan tersedia, durasi > 0 | `Penyewaan` |
| F-04 | Menghitung biaya sesuai jenis: Mobil + asuransi 5%, Motor diskon 10% untuk sewa >= 7 hari | `Mobil`, `Motor` |
| F-05 | Mencetak struk transaksi | `Laporan` |
| F-06 | Mengembalikan kendaraan yang disewa | `Kendaraan`, `Penyewaan` |
| F-07 | Menampilkan jumlah transaksi, total pendapatan, dan rekap per jenis | `Laporan` |
| F-08 | Menyimpan riwayat sewa tiap pelanggan | `Pelanggan` |
| F-09 | Login, registrasi akun, ubah/reset password dengan hash | `Pengguna` |
| F-10 | Membatasi fitur berdasarkan peran (admin / pelanggan) | `RentalController` |
| F-11 | Menyimpan data ke JSON secara atomik, backup, dan migrasi data lama | `Penyimpanan` |
| F-12 | Dashboard statistik dan pengajuan sewa yang menunggu persetujuan | `RentalController`, `Laporan` |

### Kebutuhan non-fungsional

- Satu anggota bertanggung jawab atas satu class utama.
- Dua antarmuka: konsol (`main.py`) dan web (Streamlit, folder `views/` dan `pages/`).
- Input tidak valid ditangani dengan custom exception turunan `RentalError`.
- Password tidak pernah disimpan sebagai teks biasa (PBKDF2-HMAC-SHA256 + salt).
- Setiap class diuji dengan `unittest` (folder `tests/`).

## 2. Pembagian Class

| Anggota | Nama | Class utama | Berkas |
|---|---|---|---|
| A | Imam Taufiq N | `Laporan` | `models/laporan.py` |
| B | Gulam Nuzul Kautsar | `Penyewaan` | `models/penyewaan.py` |
| C | Reyhan Mochamad Ikhbal | `Pelanggan`, `Pengguna` | `models/pelanggan.py`, `models/pengguna.py` |
| D | Firgiawan Zhaliam | `Kendaraan`, `Mobil`, `Motor` | `models/kendaraan.py` |

`Pembayaran` adalah class pendukung (`models/pembayaran.py`), sedangkan
`RentalController` dan `Penyimpanan` adalah lapisan aplikasi, bukan class model.

## 3. Class Diagram (final)

```mermaid
classDiagram
    direction LR

    class Kendaraan {
        <<abstract>>
        #str _plat
        #str _merk
        #float _tarif_per_hari
        #bool _tersedia
        #str _foto
        +plat() str
        +merk() str
        +tarif_per_hari() float
        +tersedia() bool
        +foto() str
        +ubah_identitas(plat, merk)
        +ubah_foto(foto)
        +sewakan()
        +kembalikan()
        +jenis() str
        +hitung_biaya(hari) float
        +hitung_denda(hari_telat) float
        +info() str
    }

    class Mobil {
        +float TARIF_ASURANSI
        +float DENDA_MOBIL
        #int _kapasitas
        +kapasitas() int
        +jenis() str
        +hitung_biaya(hari) float
        +hitung_denda(hari_telat) float
    }

    class Motor {
        +float DISKON_MOTOR
        +int MIN_HARI_DISKON
        +float DENDA_MOTOR
        #int _cc
        +cc() int
        +jenis() str
        +hitung_biaya(hari) float
        +hitung_denda(hari_telat) float
    }

    class Pelanggan {
        +str SIM_MOBIL
        +str SIM_MOTOR
        #str _id_pelanggan
        #str _nama
        #str _nik
        #str _no_hp
        #str _alamat
        #str _sim
        #bool _terdaftar
        #bool _aktif
        #list _riwayat
        +id_pelanggan() str
        +nama() str
        +nik() str
        +nik_tampil() str
        +no_hp() str
        +alamat() str
        +sim() str
        +terdaftar() bool
        +aktif() bool
        +tandai_terdaftar()
        +nonaktifkan()
        +aktifkan()
        +ubah_identitas(nama, nik, no_hp, alamat, sim)
        +tambah_riwayat(penyewaan)
        +get_riwayat() list
    }

    class Pengguna {
        +str PERAN_ADMIN
        +str PERAN_PELANGGAN
        +str ALGORITMA
        +int ITERASI
        #str _username
        #str _password_hash
        #str _peran
        #str _id_pelanggan
        #str _nama
        #bool _aktif
        #str _dibuat
        +buat(username, password, peran) Pengguna
        +hash_password(password, salt, iterasi) str
        +cek_password(password) bool
        +ubah_password(lama, baru, konfirmasi) bool
        +reset_password(baru, konfirmasi) bool
        +username() str
        +peran() str
        +id_pelanggan() str
        +nama() str
        +aktif() bool
        +admin() bool
        +nonaktifkan()
        +aktifkan()
        +ubah_nama(nama)
        +tautkan_pelanggan(id_pelanggan)
        +ke_dict() dict
        +dari_dict(data) Pengguna
    }

    class Penyewaan {
        +str STATUS_MENUNGGU
        +str STATUS_AKTIF
        +str STATUS_SELESAI
        +str STATUS_DITOLAK
        +dict SIM_PER_JENIS
        #Kendaraan _kendaraan
        #Pelanggan _pelanggan
        #int _hari
        #str _status
        #str _tanggal_mulai
        #str _tanggal_kembali
        #int _keterlambatan
        #float _denda
        #float _biaya_sewa
        #Pembayaran _pembayaran
        #Pembayaran _pembayaran_denda
        +kendaraan() Kendaraan
        +pelanggan() Pelanggan
        +hari() int
        +status() str
        +tanggal_mulai() str
        +tanggal_kembali() str
        +jatuh_tempo() str
        +keterlambatan() int
        +denda() float
        +biaya_sewa() float
        +pembayaran() Pembayaran
        +pembayaran_denda() Pembayaran
        +selesai() bool
        +hitung_keterlambatan(tanggal_kembali) int
        +hitung_denda_untuk(tanggal_kembali) float
        +total_biaya() float
        +total_pendapatan() float
        +proses()
        +setujui(tanggal_mulai)
        +tolak()
        +ubah_jadwal(tanggal_mulai, hari)
        +selesaikan(tanggal_kembali)
    }

    class Pembayaran {
        +str METODE_TUNAI
        +str METODE_TRANSFER
        +str STATUS_BELUM
        +str STATUS_LUNAS
        #str _metode
        #float _jumlah
        #float _tagihan
        #str _status
        +metode() str
        +jumlah() float
        +tagihan() float
        +status() str
        +kembalian() float
        +proses() Pembayaran
    }

    class Laporan {
        #list _data
        +tambah(penyewaan)
        +jumlah_transaksi() int
        +semua() list
        +cari_transaksi_aktif(kendaraan) Penyewaan
        +cetak_struk(penyewaan) str
        +cetak_struk_pengembalian(penyewaan) str
        +total_pendapatan() float
        +rekap_per_jenis() dict
    }

    class RentalController {
        -Path _path
        -Pengguna _pelaku
        -Pengguna _error_terakhir
        -list _kendaraan
        -dict _pelanggan
        -dict _pengguna
        -Laporan _laporan
        +login(username, password) Pengguna
        +registrasi_pelanggan(id, nama, nik, hp, alamat, sim, username, password, konfirmasi)
        +ubah_password_saya(lama, baru, konfirmasi)
        +reset_password_pelanggan(id_pelanggan, baru, konfirmasi)
        +daftar_kendaraan() list
        +tambah_kendaraan(jenis, plat, merk, tarif, tambahan, foto)
        +edit_kendaraan(plat_lama, jenis, plat, merk, tarif, tambahan, foto)
        +hapus_kendaraan(plat)
        +daftarkan_pelanggan(id, nama, nik, no_hp, alamat, sim)
        +edit_pelanggan(id_pelanggan, nama, nik, no_hp, alamat, sim)
        +ubah_status_pelanggan(id_pelanggan, aktif)
        +ajukan_pengajuan_pelanggan(kendaraan, tanggal_mulai, tanggal_kembali, metode, jumlah)
        +setujui_pengajuan(transaksi)
        +tolak_pengajuan(transaksi)
        +ubah_jadwal_pengajuan(transaksi, tanggal_mulai, hari)
        +kembalikan(kendaraan, tanggal_kembali)
        +ringkasan_laporan() dict
        +statistik() dict
        +buat_backup() str
    }

    class Penyimpanan {
        <<module>>
        +kendaraan_ke_dict(kendaraan) dict
        +kendaraan_dari_dict(data) Kendaraan
        +pelanggan_ke_dict(pelanggan) dict
        +pengguna_dari_dict(data) Pengguna
        +penyewaan_ke_dict(penyewaan) dict
        +pembayaran_dari_dict(data) Pembayaran
        +validasi_struktur(data) list
        +migrasi(data) tuple
        +muat_detail(path) tuple
        +simpan(path, data)
        +buat_backup(path) str
    }

    Kendaraan <|-- Mobil
    Kendaraan <|-- Motor

    RentalController "1" o-- "*" Kendaraan : _kendaraan
    RentalController "1" o-- "*" Pelanggan : _pelanggan
    RentalController "1" o-- "*" Pengguna : _pengguna
    RentalController "1" *-- "1" Laporan : _laporan
    RentalController ..> Penyimpanan : muat / simpan
    RentalController ..> Pengguna : cek login

    Pengguna "0..1" --> "1" Pelanggan : id_pelanggan
    Pelanggan "1" o-- "*" Penyewaan : riwayat
    Penyewaan "*" --> "1" Kendaraan : menyewa
    Penyewaan "*" --> "1" Pelanggan : disewa oleh
    Penyewaan "1" *-- "0..2" Pembayaran : sewa & denda
    Laporan "1" o-- "*" Penyewaan : _data
```

## 4. Hierarki Custom Exception

```mermaid
classDiagram
    direction TB

    class RentalError {
        <<exception>>
    }
    class TarifTidakValidError
    class PelangganTidakTerdaftarError
    class KendaraanTidakTersediaError
    class KendaraanTidakDisewaError
    class DataLaporanKosongError
    class TanggalKembaliTidakValidError
    class SIMTidakSesuaiError
    class JumlahBayarKurangError
    class AksesDitolakError
    class AutentikasiError
    class AkunNonaktifError
    class PenyimpananError

    RentalError <|-- TarifTidakValidError
    RentalError <|-- PelangganTidakTerdaftarError
    RentalError <|-- KendaraanTidakTersediaError
    RentalError <|-- KendaraanTidakDisewaError
    RentalError <|-- DataLaporanKosongError
    RentalError <|-- TanggalKembaliTidakValidError
    RentalError <|-- SIMTidakSesuaiError
    RentalError <|-- JumlahBayarKurangError
    RentalError <|-- AksesDitolakError
    RentalError <|-- AutentikasiError
    AutentikasiError <|-- AkunNonaktifError
    RentalError <|-- PenyimpananError
```

`RentalError` adalah induk semua kesalahan yang aman ditampilkan ke pengguna.
Controller menangkap `(RentalError, ValueError)` lalu meneruskannya ke view sebagai
pesan, sehingga aplikasi tidak pernah berhenti karena input salah.

## 5. Aturan Bisnis

| Aturan | Implementasi |
|---|---|
| Biaya Mobil | `tarif x hari x 1,05` (asuransi 5%) |
| Biaya Motor | `tarif x hari x 0,9` bila `hari >= 7`, selain itu tarif penuh |
| Denda Mobil | `tarif x 1,5 x hari_telat` |
| Denda Motor | `tarif x 1,0 x hari_telat` |
| Jatuh tempo | `tanggal_mulai + hari` |
| Keterlambatan | `max(0, tanggal_kembali - jatuh_tempo)` |
| Snapshot harga | `_biaya_sewa` dikunci saat transaksi dibuat, tidak ikut berubah saat tarif diedit |
| Pembayaran | Penuh (tanpa DP); `JumlahBayarKurangError` bila `jumlah < tagihan` |
| Status sewa | `menunggu` -> `aktif` -> `selesai`, atau `menunggu` -> `ditolak` |
| Penghapusan | Pelanggan/kendaraan yang punya riwayat dinonaktifkan, bukan dihapus permanen |

## 6. Pemetaan Kebutuhan ke Berkas dan Test

| Kebutuhan | Berkas utama | Unit test |
|---|---|---|
| F-01, F-04 | `models/kendaraan.py`, `views/kendaraan_view.py` | `tests/test_kendaraan.py` |
| F-02, F-08 | `models/pelanggan.py`, `views/pelanggan_view.py` | `tests/test_pelanggan.py` |
| F-03, F-06 | `models/penyewaan.py`, `views/sewa_view.py` | `tests/test_penyewaan.py` |
| F-05, F-07 | `models/laporan.py`, `views/laporan_view.py` | `tests/test_laporan.py` |
| F-09, F-10 | `models/pengguna.py`, `controllers/rental_controller.py` | `tests/test_auth.py` |
| F-11 | `database/penyimpanan.py` | `tests/test_controller.py` |
| F-12 | `controllers/rental_controller.py`, `views/dashboard_view.py` | `tests/test_crud.py` |

## 7. Catatan Versi

- **Pertemuan 11 (milestone desain):** class `Kendaraan`, `Mobil`, `Motor`,
  `Pelanggan`, `Penyewaan`, `Laporan`, dan 4 exception.
- **Versi final:** ditambah `Pengguna`, `Pembayaran`, `RentalController`,
  `Penyimpanan`, exception `RentalError` beserta turunannya, serta method alur
  pengajuan/persetujuan/pengembalian dan denda.
