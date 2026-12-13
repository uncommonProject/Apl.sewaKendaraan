# Aplikasi Rental Kendaraan - MVC + Streamlit

Tugas Besar Pemrograman Berorientasi Objek (INF2516), Program Studi Informatika.

Aplikasi manajemen penyewaan mobil dan motor: kelola kendaraan, daftarkan pelanggan,
proses pengajuan dan persetujuan sewa, kembalikan kendaraan dengan perhitungan
keterlambatan dan denda, lalu lihat riwayat dan laporan pendapatan. Dibuat dengan
Python, pola MVC, dan tampilan web Streamlit. Versi konsol (`main.py`) tetap tersedia.

## Coba Aplikasi (Demo Online)

[![Buka di Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://aplsewakendaraan-tbqzvm94zrf9l2ct2ycdtk.streamlit.app)

**Link demo:** https://aplsewakendaraan-tbqzvm94zrf9l2ct2ycdtk.streamlit.app

- **Admin:** username `admin`, password `admin123` (ubah lewat menu **Pengaturan Akun**).
- **Pelanggan:** daftar sendiri di tab **Daftar Akun Pelanggan**, lalu login.
- Jika aplikasi sedang tidur, klik **Yes, get this app back up** dan tunggu beberapa detik.
- Data demo disimpan sementara di server, jadi akan kembali ke data awal setiap aplikasi di-reboot.

Men-deploy ulang dari repo ini: buka [share.streamlit.io](https://share.streamlit.io),
pilih **New app** -> repository `uncommonProject/Apl.sewaKendaraan`, branch `main`,
main file `app.py`, lalu **Deploy**.

## Fitur Utama

### Admin

- Dashboard statistik armada, pelanggan, transaksi, pendapatan, dan pengajuan menunggu.
- CRUD kendaraan lengkap dengan pencarian, filter status, foto, dan ekspor CSV.
- CRUD pelanggan lengkap dengan NIK tersamar, detail, riwayat, akun login, reset password,
  dan nonaktifkan akun.
- Sewa langsung untuk pelanggan, persetujuan/penolakan pengajuan, ubah jadwal,
  dan pengembalian kendaraan.
- Laporan pendapatan (biaya sewa + denda), rekap per jenis, grafik bulanan, dan CSV.
- Pengaturan akun, status penyimpanan database, dan backup manual.
- Halaman uji sistem untuk skenario demo tanpa mengganggu data aktif.

### Pelanggan

- Registrasi akun sendiri dengan validasi NIK 16 digit, no. HP, alamat, SIM, username,
  dan konfirmasi password.
- Form registrasi tidak kehilangan data ketika validasi gagal.
- Dashboard pribadi, katalog kendaraan, pengajuan sewa, status pengajuan,
  riwayat, dan pembayaran.
- Profil dan ubah password sendiri.

### Keamanan dan Penyimpanan

- Login dengan role `admin` dan `pelanggan`.
- Password disimpan sebagai hash PBKDF2-HMAC-SHA256 + salt, bukan plaintext.
- Otorisasi di controller: pelanggan hanya bisa melihat/mengubah datanya sendiri.
- Data JSON ditulis atomik (file sementara + `os.replace`).
- Backup otomatis `database/data.json.bak` dan `database/backups/data_*.json`.
- File lama dimigrasi tanpa menghapus data; biaya sewa lama dipertahankan dari tagihan.
- File rusak tidak ditimpa diam-diam; status dan pesan error dilaporkan ke pengguna.
- Log perubahan penting di `database/riwayat_perubahan.log`.

## Konsep PBO

| Konsep | Penerapan |
|---|---|
| Encapsulation | Atribut private dengan `@property` dan setter tervalidasi; status kendaraan hanya diubah lewat `sewakan()`/`kembalikan()` |
| Inheritance | `Mobil` dan `Motor` mewarisi `Kendaraan`; exception mewarisi `RentalError` |
| Polymorphism | `hitung_biaya()` dan `hitung_denda()` berbeda untuk Mobil dan Motor |
| Abstraction | `Kendaraan` adalah `ABC` dengan `@abstractmethod`; controller menyembunyikan detail model dari view |
| Exception Handling | `try-except` di controller, view, dan `main.py`; kegagalan penyimpanan memakai `PenyimpananError` |
| Custom Exception | `RentalError` sebagai induk, ditambah `AutentikasiError`, `AkunNonaktifError`, `AksesDitolakError`, `PenyimpananError`, dan exception validasi lama |
| Collection | List (kendaraan, riwayat, transaksi, pengguna) dan dictionary (registry pelanggan/pengguna, rekap) |
| Unit Test | `unittest`, termasuk pengujian auth, RBAC, CRUD, migrasi, backup, dan UI smoke test |

## Struktur Proyek (MVC)

```
.
├── models/
│   ├── pengecualian.py      # RentalError dan turunannya
│   ├── kendaraan.py         # Kendaraan (ABC), Mobil, Motor
│   ├── pelanggan.py
│   ├── pengguna.py          # Akun, role, hash password
│   ├── penyewaan.py         # Status, snapshot biaya, denda
│   ├── pembayaran.py
│   └── laporan.py
├── controllers/
│   └── rental_controller.py # Auth, RBAC, CRUD, alur sewa, persistensi
├── database/
│   ├── seed.py              # Data awal kendaraan
│   ├── penyimpanan.py       # Muat/simpan JSON, migrasi, backup
│   ├── data.json            # Data aplikasi (berisi data pribadi)
│   ├── backups/             # Backup bertanggal (dibuat otomatis)
│   └── foto/                # Foto kendaraan (dibuat otomatis)
├── views/
│   ├── komponen.py          # Sesi, guard login/role, sidebar, tema
│   ├── auth_view.py         # Login dan registrasi
│   ├── dashboard_view.py    # Dashboard admin/pelanggan
│   ├── kendaraan_view.py
│   ├── pelanggan_view.py
│   ├── sewa_view.py
│   ├── laporan_view.py
│   ├── akun_view.py
│   └── tema.py
├── pages/                   # Halaman Streamlit (menu dibuat manual per role)
│   ├── 1_Kendaraan.py
│   ├── 2_Pelanggan.py
│   ├── 3_Sewa.py
│   ├── 4_Laporan.py
│   ├── 5_Uji_Sistem.py
│   ├── 6_Persetujuan.py
│   ├── 7_Sewa_Saya.py
│   ├── 8_Profil_Saya.py
│   ├── 9_Pengaturan_Akun.py
│   └── 10_Pengembalian.py
├── tests/
├── app.py                   # Entrypoint Streamlit
├── main.py                  # Versi konsol
├── requirements.txt
└── .streamlit/config.toml   # Tema dan navigasi sidebar
```

## Cara Menjalankan

Versi web (Streamlit):

```bash
pip install -r requirements.txt
streamlit run app.py
```

Versi konsol (hanya butuh Python 3):

```bash
python main.py
```

## Akun Admin

Saat aplikasi pertama kali dijalankan, akun `admin` dibuat otomatis.

- Username: `admin`
- Password: diambil dari environment variable `RENTAL_ADMIN_PASSWORD`.
- Jika variabel belum diatur, password bawaan proyek adalah `admin123`.

Contoh mengatur password sebelum menjalankan aplikasi (PowerShell):

```powershell
$env:RENTAL_ADMIN_PASSWORD = "passwordKuatAnda"
streamlit run app.py
```

Ubah password admin melalui menu **Pengaturan Akun** setelah login.

## Alur Singkat

1. Pelanggan membuka aplikasi, memilih tab **Daftar Akun Pelanggan**, lalu mengisi data.
2. Pelanggan login, memilih kendaraan, dan mengirim pengajuan sewa.
3. Admin membuka **Persetujuan Penyewaan**, lalu menyetujui atau menolak pengajuan.
4. Setelah disetujui, admin mencatat pengembalian di **Pengembalian Kendaraan**.
5. Denda keterlambatan dihitung otomatis dan laporan diperbarui.

## Menjalankan Unit Test

```bash
python -m unittest discover -s tests -t .
```

Saat ini tersedia 98 unit test. Semua data uji memakai NIK/HP dummy dan folder
sementara (`tempfile`), sehingga tidak menyentuh `database/data.json` asli.

## Catatan dan Keterbatasan

- Status transaksi: `menunggu`, `aktif`, `selesai`, dan `ditolak`.
- Jatuh tempo = tanggal mulai + lama sewa; keterlambatan dihitung minimum 0 hari.
- Denda Mobil 150% tarif per hari, Motor 100% tarif per hari.
- SIM opsional untuk data lama, tetapi jika diisi harus sesuai jenis kendaraan.
- Pembayaran sewa penuh (tanpa DP/cicilan); denda dibayar saat pengembalian.
- Penyimpanan berupa file JSON lokal, belum tersinkron antar banyak pengguna/server.
- `database/data.json` berisi data pribadi dan terdaftar di `.gitignore`.
- Jika file database rusak, aplikasi menampilkan error dan tidak menimpa file tersebut.
  Pulihkan dari `database/backups/` bila diperlukan.

## Anggota Kelompok

| Anggota | Nama | NIM | Class yang dipegang |
|---|---|---|---|
| A | Imam Taufiq N | 60225055 | Laporan |
| B | Gulam Nuzul Kautsar | 60225127 | Penyewaan |
| C | Reyhan Mochamad Ikhbal | 60225098 | Pelanggan |
| D | Firgiawan Zhaliam | 60225081 | Kendaraan (Mobil, Motor) |

## Dokumentasi

- [`docs/UML_Class_Diagram.md`](docs/UML_Class_Diagram.md) - kebutuhan sistem, UML class diagram final, dan aturan bisnis.
- [`docs/Use_Case_Diagram.md`](docs/Use_Case_Diagram.md) - aktor, use case, dan matriks hak akses.
- [`docs/Sequence_Diagram.md`](docs/Sequence_Diagram.md) - sequence diagram login, sewa, dan pengembalian.
- [`docs/logbook.md`](docs/logbook.md) - logbook mingguan dan penugasan mandiri tiap anggota.
