# Sequence Diagram - Sistem Rental Kendaraan

Alur utama aplikasi dari sisi objek yang terlibat. Class dan relasinya dijelaskan di
[`UML_Class_Diagram.md`](UML_Class_Diagram.md), aktor di
[`Use_Case_Diagram.md`](Use_Case_Diagram.md).

`View` mewakili halaman Streamlit (`views/`, `pages/`) atau menu konsol (`main.py`).
Semua aturan bisnis dan hak akses ditegakkan di `RentalController`, bukan di view.

## 1. Registrasi Akun Pelanggan

```mermaid
sequenceDiagram
    autonumber
    actor P as Pelanggan
    participant V as View
    participant RC as RentalController
    participant Pl as Pelanggan
    participant Pg as Pengguna
    participant S as Penyimpanan

    P->>V: isi form registrasi
    V->>RC: registrasi_pelanggan(id, nama, nik, hp, alamat, sim, username, password, konfirmasi)
    RC->>Pl: new Pelanggan(...)
    Pl-->>RC: validasi NIK, HP, alamat, SIM
    RC->>Pg: Pengguna.buat(username, password, "pelanggan")
    Pg-->>RC: hash password PBKDF2 + salt
    RC->>Pl: tandai_terdaftar()
    RC->>S: simpan(path, data)
    alt data tidak valid
        Pl-->>RC: ValueError
        RC-->>V: pesan error
        V-->>P: tampilkan error, isian tetap ada
    else berhasil
        RC-->>V: akun pelanggan
        V-->>P: pesan sukses, arahkan login
    end
```

## 2. Login

```mermaid
sequenceDiagram
    autonumber
    actor U as Admin / Pelanggan
    participant V as View
    participant RC as RentalController
    participant Pg as Pengguna

    U->>V: username dan password
    V->>RC: login(username, password)
    RC->>RC: cari akun di _pengguna
    alt akun tidak ada atau password salah
        RC-->>V: AutentikasiError
        V-->>U: "Username atau password salah."
    else akun nonaktif
        RC-->>V: AkunNonaktifError
        V-->>U: "Akun dinonaktifkan."
    else valid
        RC->>Pg: cek_password(password)
        Pg-->>RC: True
        RC->>RC: set_pelaku(pengguna)
        RC-->>V: Pengguna
        V-->>U: dashboard sesuai peran
    end
```

## 3. Pengajuan Sewa dan Persetujuan

```mermaid
sequenceDiagram
    autonumber
    actor P as Pelanggan
    actor A as Admin
    participant V as View
    participant RC as RentalController
    participant K as Kendaraan
    participant Pn as Penyewaan
    participant Pb as Pembayaran
    participant L as Laporan
    participant S as Penyimpanan

    P->>V: pilih kendaraan, tanggal mulai, tanggal kembali
    V->>RC: ajukan_pengajuan_pelanggan(kendaraan, mulai, kembali, metode, jumlah)
    RC->>RC: hitung_hari(mulai, kembali)
    RC->>K: cek tersedia
    alt kendaraan tidak tersedia / tanggal salah / SIM tidak sesuai
        K-->>RC: KendaraanTidakTersediaError / TanggalKembaliTidakValidError / SIMTidakSesuaiError
        RC-->>V: pesan error
        V-->>P: tampilkan error
    else valid
        RC->>Pn: new Penyewaan(status="menunggu", biaya snapshot)
        RC->>Pb: new Pembayaran(metode, jumlah, tagihan)
        RC->>L: tambah(transaksi)
        RC->>S: simpan(path, data)
        RC-->>V: transaksi menunggu
        V-->>P: pengajuan terkirim
    end

    A->>V: buka Persetujuan, klik Setujui
    V->>RC: setujui_pengajuan(transaksi)
    RC->>RC: _pastikan_admin()
    RC->>Pn: setujui(tanggal_mulai)
    Pn->>K: sewakan()
    Pn->>Pn: status = "aktif"
    RC->>Pb: proses() bila belum lunas
    RC->>S: simpan(path, data)
    RC-->>V: cetak_struk(transaksi)
    V-->>A: tampilkan struk dan status aktif
```

## 4. Pengembalian Kendaraan dan Denda

```mermaid
sequenceDiagram
    autonumber
    actor A as Admin
    participant V as View
    participant RC as RentalController
    participant Pn as Penyewaan
    participant K as Kendaraan
    participant Pb as Pembayaran
    participant L as Laporan
    participant S as Penyimpanan

    A->>V: pilih transaksi aktif dan tanggal kembali
    V->>RC: kembalikan(kendaraan, tanggal_kembali)
    RC->>RC: _pastikan_admin()
    RC->>L: cari_transaksi_aktif(kendaraan)
    alt tidak ada transaksi aktif
        RC-->>V: KendaraanTidakDisewaError
        V-->>A: pesan error
    else ada transaksi
        RC->>Pn: selesaikan(tanggal_kembali)
        Pn->>Pn: hitung_keterlambatan()
        Pn->>K: hitung_denda(hari_telat)
        Pn->>K: kembalikan()
        alt ada keterlambatan
            Pn->>Pb: new Pembayaran(denda) lalu proses()
        end
        Pn->>Pn: status = "selesai"
        RC->>S: simpan(path, data)
        RC-->>V: cetak_struk_pengembalian(transaksi)
        V-->>A: struk dengan denda dan total pendapatan
    end
```

## 5. Penanganan Error

Semua kesalahan yang boleh dilihat pengguna adalah turunan `RentalError`.
Alurnya:

```mermaid
sequenceDiagram
    autonumber
    participant V as View
    participant RC as RentalController
    participant M as Model

    V->>RC: panggil method controller
    RC->>M: operasi model
    M-->>RC: RentalError / ValueError
    RC->>RC: simpan pesan ke error_terakhir
    RC-->>V: raise ulang
    V->>V: tangkap KESALAHAN
    V-->>V: tampilkan pesan, aplikasi tetap berjalan
```
