# Aplikasi Rental Kendaraan - MVC + Streamlit

Tugas Besar Pemrograman Berorientasi Objek (INF2516), Program Studi Informatika.

Aplikasi manajemen penyewaan mobil dan motor: kelola kendaraan, daftarkan pelanggan lengkap dengan identitas, proses sewa dengan pembayaran dan struk, kembalikan kendaraan dengan perhitungan keterlambatan dan denda, lalu lihat riwayat dan laporan pendapatan. Dibuat dengan Python, pola MVC, dan tampilan web Streamlit. Tersedia juga versi konsol (`main.py`).

## Fitur Utama

- Data awal: 2 mobil dan 2 motor; bisa ditambah lewat form/konsol.
- Penyewaan mencatat tanggal mulai, jatuh tempo, tanggal kembali, keterlambatan, dan denda.
- Denda berbeda menurut jenis kendaraan: Mobil 150% tarif per hari, Motor 100%.
- Identitas penyewa: NIK 16 digit, no. HP 0.../+62..., alamat, dan SIM (A untuk Mobil, C untuk Motor). NIK di tabel disamarkan menjadi `************1234`.
- Pembayaran sewa: Tunai atau Transfer, bayar penuh (tidak ada DP/cicilan), kembalian dihitung otomatis. Denda dibayar saat pengembalian.
- Laporan: jumlah transaksi, total pendapatan (biaya sewa + denda), rekap per jenis, dan tabel riwayat lengkap.
- Penyimpanan JSON memakai `database/data.json`; data lama tanpa field baru tetap bisa dibaca.

## Konsep PBO

| Konsep | Penerapan |
|---|---|
| Encapsulation | Atribut private dengan `@property` dan setter tervalidasi; status kendaraan hanya diubah lewat `sewakan()` dan `kembalikan()` |
| Inheritance | `Mobil` dan `Motor` mewarisi `Kendaraan`; semua exception mewarisi `RentalError` |
| Polymorphism | `hitung_biaya()`: Mobil + asuransi 5% (`TARIF_ASURANSI`), Motor diskon 10% (`DISKON_MOTOR`) mulai 7 hari (`MIN_HARI_DISKON`). `hitung_denda()`: Mobil `DENDA_MOBIL`, Motor `DENDA_MOTOR` |
| Abstraction | `Kendaraan` adalah `ABC` dengan `@abstractmethod` `jenis()` dan `hitung_biaya()`; controller menyembunyikan detail model dari view |
| Exception Handling | `try-except` di controller, view, dan `main.py` (termasuk `KeyboardInterrupt`) |
| Custom Exception | `RentalError` sebagai induk: `TarifTidakValidError`, `PelangganTidakTerdaftarError`, `KendaraanTidakTersediaError`, `KendaraanTidakDisewaError`, `TanggalKembaliTidakValidError`, `SIMTidakSesuaiError`, `JumlahBayarKurangError`, `DataLaporanKosongError` |
| Collection | List (kendaraan, riwayat, transaksi) dan dictionary (registry pelanggan di controller, rekap per jenis) |
| Unit Test | Modul `unittest`, satu file test per class/fitur |

`DataLaporanKosongError` masih didefinisikan agar import lama tidak rusak, tetapi **tidak lagi dilempar**: laporan kosong dianggap kondisi normal (`0` dan `{}`).

## Pembagian Class

| Anggota | Class | File | Unit test |
|---|---|---|---|
| A | Kendaraan, Mobil, Motor | `models/kendaraan.py` | `tests/test_kendaraan.py` |
| B | Pelanggan | `models/pelanggan.py` | `tests/test_pelanggan.py` |
| C | Penyewaan | `models/penyewaan.py` | `tests/test_penyewaan.py` |
| D | Laporan | `models/laporan.py` | `tests/test_laporan.py` |
| Bersama | Pembayaran, Controller, views, integrasi | `models/pembayaran.py`, `controllers/`, `views/`, `pages/`, `app.py`, `main.py` | `tests/test_pembayaran.py`, `tests/test_controller.py` |

## Struktur Proyek (MVC)

```
.
├── models/                  # Model: class utama
│   ├── pengecualian.py      # RentalError dan turunannya
│   ├── kendaraan.py         # Kendaraan (ABC), Mobil, Motor
│   ├── pelanggan.py
│   ├── penyewaan.py
│   ├── pembayaran.py        # Pembayaran sewa/denda
│   └── laporan.py
├── controllers/
│   └── rental_controller.py # Controller: logika alur aplikasi
├── database/
│   ├── seed.py              # Data awal kendaraan (list di memori)
│   ├── penyimpanan.py       # Muat/simpan JSON (stdlib)
│   └── data.json            # Dibuat otomatis; berisi data pribadi, tidak di-commit
├── views/                   # View: komponen tampilan Streamlit
│   ├── komponen.py
│   ├── kendaraan_view.py
│   ├── pelanggan_view.py
│   ├── sewa_view.py
│   └── laporan_view.py
├── pages/                   # Halaman Streamlit (muncul di sidebar)
│   ├── 1_Kendaraan.py
│   ├── 2_Pelanggan.py
│   ├── 3_Sewa.py
│   ├── 4_Laporan.py
│   └── 5_Uji_Sistem.py
├── tests/                   # Unit test (unittest)
├── app.py                   # Halaman utama Streamlit
├── main.py                  # Versi konsol
├── requirements.txt
└── .gitignore               # Mengabaikan database/data.json
```

## Cara Menjalankan

Versi web (Streamlit):

```
pip install -r requirements.txt
streamlit run app.py
```

Versi konsol (hanya butuh Python 3):

```
python main.py
```

## Menjalankan Unit Test

```
python -m unittest discover -s tests -t . -v
```

Semua data uji memakai NIK/HP dummy dan file sementara (`tempfile`), jadi tidak menyentuh `database/data.json` asli.

## Catatan dan Keterbatasan

- Status `Penyewaan`: `aktif` setelah diproses, berubah jadi `selesai` saat kendaraan dikembalikan.
- Jatuh tempo = tanggal mulai + lama sewa. Keterlambatan dihitung dari selisih hari antara tanggal kembali dan jatuh tempo (minimum 0). Tanggal kembali sebelum tanggal mulai ditolak.
- Denda dibayar penuh saat pengembalian memakai metode pembayaran yang sama dengan sewa. Total pendapatan laporan = biaya sewa + denda.
- SIM bersifat opsional untuk data lama, tetapi jika diisi harus sesuai jenis kendaraan (A untuk Mobil, C untuk Motor).
- Pola `Belum Lunas` ada pada `Pembayaran` sebelum `proses()` dipanggil. Controller memanggil `proses()` sehingga transaksi yang berhasil selalu `Lunas`. Tidak ada DP/cicilan.
- Registry pelanggan disimpan per instance `RentalController`, bukan variabel class global.
- Laporan kosong bukan error: `total_pendapatan()` mengembalikan `0` dan `rekap_per_jenis()` mengembalikan `{}`.
- Data disimpan di `database/data.json`. File ini **berisi data pribadi dan sengaja tidak ikut di-commit** (terdaftar di `.gitignore`). Field baru pada data lama diisi nilai default agar aplikasi tidak crash.
- Penyimpanan JSON dipakai oleh halaman Streamlit. Versi konsol dan unit test sengaja memakai memori agar tidak menimpa file data asli.
- File JSON bersifat lokal, jadi data belum otomatis tersinkron jika aplikasi dijalankan banyak pengguna sekaligus.
- Halaman `Uji Sistem` memakai controller baru untuk uji skenario, sehingga tombol uji tidak merusak data aplikasi yang sedang berjalan.

## Anggota Kelompok

| Anggota | Nama | NIM |
|---|---|---|
| A | | |
| B | | |
| C | | |
| D | | |
