# Panduan Penggunaan Aplikasi Rental Kendaraan

## 1. Persiapan

### Kebutuhan

- Python 3.11 atau 3.12.
- Streamlit (sudah tercantum di `requirements.txt`).

### Instalasi

Buka PowerShell atau Command Prompt di folder proyek, lalu jalankan:

```bash
pip install -r requirements.txt
```

### Menjalankan Aplikasi Web

```bash
streamlit run app.py
```

Browser biasanya terbuka otomatis di `http://localhost:8501`.

### Menjalankan Versi Konsol

```bash
python main.py
```

Versi konsol berguna untuk demonstrasi PBO tanpa Streamlit.

## 2. Akun Admin

Saat aplikasi pertama dijalankan, akun admin dibuat otomatis.

- Username: `admin`
- Password: nilai environment variable `RENTAL_ADMIN_PASSWORD`.
- Jika variabel tidak diatur, password bawaan adalah `admin123`.

Mengatur password sendiri di PowerShell:

```powershell
$env:RENTAL_ADMIN_PASSWORD = "passwordKuatAnda"
streamlit run app.py
```

Setelah login, ubah password lewat menu **Pengaturan Akun**. Password disimpan
sebagai hash, bukan teks biasa.

## 3. Login dan Registrasi Pelanggan

### Login

1. Buka tab **Masuk**.
2. Isi username dan password.
3. Klik **Masuk**.
4. Aplikasi menampilkan dashboard sesuai role:
   - Admin: dashboard admin dan menu pengelolaan.
   - Pelanggan: dashboard pelanggan dan menu sewa/profil.

### Registrasi Pelanggan

1. Buka tab **Daftar Akun Pelanggan**.
2. Isi ID pelanggan, nama, NIK 16 digit, no. HP, alamat, jenis SIM, username,
   password, dan konfirmasi password.
3. Klik **Daftar sekarang**.
4. Jika ada kesalahan validasi, pesan error muncul dan **data yang sudah diisi
   tetap ada**. Perbaiki bagian yang salah, lalu kirim ulang.
5. Setelah berhasil, login memakai username dan password yang dibuat.

## 4. Panduan Admin

### Dashboard

Menampilkan jumlah kendaraan, pelanggan, transaksi, pendapatan, pengajuan
menunggu, dan ringkasan transaksi terbaru.

### Kelola Kendaraan

- Tambah mobil/motor beserta tarif, kapasitas/CC, dan foto opsional.
- Cari berdasarkan plat/merk dan filter status.
- Edit data atau hapus kendaraan yang belum memiliki riwayat.
- Kendaraan yang sedang disewa atau punya riwayat tidak bisa dihapus.
- Unduh daftar armada sebagai CSV.

### Kelola Pelanggan

- Tambah pelanggan langsung dari sisi admin, dengan opsi membuat akun login.
- Cari pelanggan, lihat detail, edit identitas, dan lihat riwayat transaksi.
- NIK ditampilkan tersamar di tabel.
- Reset password akun pelanggan atau nonaktifkan akun.
- Pelanggan dengan riwayat tidak dihapus permanen, tetapi dinonaktifkan.

### Data Penyewaan

- Lihat semua transaksi dan detail pembayaran.
- Proses sewa langsung untuk pelanggan yang sudah terdaftar.
- Pantau transaksi aktif dan selesai.

### Persetujuan Penyewaan

- Lihat pengajuan berstatus `menunggu`.
- **Setujui** untuk mengaktifkan sewa dan menandai kendaraan disewa.
- **Tolak** untuk menolak pengajuan.
- **Ubah jadwal** untuk menyesuaikan tanggal mulai dan durasi.

### Pengembalian Kendaraan

- Pilih transaksi aktif yang dikembalikan.
- Sistem menghitung keterlambatan dan denda otomatis.
- Kendaraan kembali tersedia dan transaksi menjadi `selesai`.

### Laporan

- Ringkasan pendapatan sewa dan denda.
- Rekap per jenis kendaraan.
- Grafik jumlah penyewaan per bulan.
- Riwayat transaksi dan ekspor CSV.

### Pengaturan Akun

- Ubah password admin.
- Lihat status file database.
- Buat backup manual.
- Lihat lokasi file backup dan log perubahan.

### Uji Sistem

Menjalankan skenario demo memakai controller terpisah agar data aplikasi
yang sedang dipakai tidak berubah.

## 5. Panduan Pelanggan

### Beranda

Menampilkan sapaan, ringkasan transaksi pribadi, kendaraan tersedia, dan
status pengajuan.

### Sewa Kendaraan

1. Pilih kendaraan yang tersedia.
2. Tentukan tanggal mulai dan tanggal kembali.
3. Pilih metode pembayaran dan isi jumlah bayar.
4. Klik kirim pengajuan.
5. Pengajuan berstatus `menunggu` sampai disetujui admin.

### Profil Saya

- Lihat data identitas dan status akun.
- Lihat ringkasan aktivitas serta riwayat transaksi pribadi.
- Perbarui data profil yang diizinkan.

### Pengaturan Akun

- Ubah password sendiri.
- Lihat informasi akun.

## 6. Data, Backup, dan Keamanan

### Lokasi Data

- Data utama: `database/data.json`.
- Backup rolling: `database/data.json.bak`.
- Backup bertanggal: `database/backups/data_*.json` (maksimal 20 file).
- Log perubahan: `database/riwayat_perubahan.log`.
- Foto kendaraan: `database/foto/`.

### Perilaku Penyimpanan

- Setiap penyimpanan membuat backup file lama terlebih dahulu.
- Penulisan memakai file sementara dan `os.replace` agar tidak setengah jadi.
- Data lama dimigrasi otomatis tanpa menghapus data yang sudah ada.
- Biaya sewa pada transaksi lama dipertahankan dari nilai tagihan pembayaran.
- Jika file JSON rusak, aplikasi menampilkan pesan error dan **tidak menimpa**
  file tersebut. Pulihkan dari folder `backups/` bila perlu.

### Password

- Password tidak pernah disimpan sebagai teks biasa.
- Gunakan password minimal 6 karakter dan jangan memakai `admin123` untuk
  penggunaan nyata.
- Jangan membagikan `database/data.json` karena berisi data pribadi pelanggan.

## 7. Troubleshooting

### `ModuleNotFoundError: streamlit`

```bash
pip install -r requirements.txt
```

### Aplikasi tidak bisa menyimpan data

- Pastikan folder proyek tidak read-only.
- Periksa pesan status di menu **Pengaturan Akun**.
- Pastikan file `database/data.json` bukan file rusak; jika rusak, pulihkan
  dari `database/backups/`.

### Lupa password admin

- Hapus atau ganti password admin melalui file database hanya jika Anda paham
  risikonya, atau pulihkan backup sebelum password diubah.
- Cara aman: atur ulang `RENTAL_ADMIN_PASSWORD`, lalu buat akun admin baru
  melalui controller/console pada salinan database.
- Jangan menghapus seluruh `data.json` karena data pelanggan dan transaksi
  akan hilang.

### Data tidak muncul

- Pastikan aplikasi dijalankan dari folder proyek yang benar.
- Periksa apakah file `database/data.json` ada dan valid.
- Lihat pesan error di halaman atau di `database/riwayat_perubahan.log`.

### Tampilan atau navigasi bermasalah

- Perbarui Streamlit: `pip install --upgrade streamlit`.
- Jalankan ulang: `streamlit run app.py`.

## 8. Struktur Folder Penting

```
appFINAL/
├── app.py                    # Entrypoint Streamlit
├── main.py                   # Versi konsol
├── controllers/
│   └── rental_controller.py  # Logika auth, CRUD, sewa, penyimpanan
├── models/                   # Class PBO
├── views/                    # Komponen tampilan
├── pages/                    # Halaman Streamlit 1-10
├── database/
│   ├── data.json             # Data aplikasi
│   ├── penyimpanan.py        # Baca/tulis JSON, migrasi, backup
│   ├── seed.py               # Data awal
│   ├── backups/              # Backup otomatis
│   └── foto/                 # Foto kendaraan
├── tests/                    # Unit test
├── requirements.txt
└── .streamlit/config.toml    # Tema dan sidebar
```

## 9. Menjalankan Unit Test

```bash
python -m unittest discover -s tests -t .
```

Tes memakai folder sementara dan data dummy, sehingga tidak mengubah data asli.
