"""Halaman Uji Sistem: mengecek apakah aplikasi berjalan.

Isi halaman:
1. Unit test   : menjalankan semua file di folder tests/ (unittest).
2. Uji skenario: simulasi alur nyata (daftar -> sewa -> kembali -> laporan)
   dengan controller BARU, jadi kendaraan dan transaksi aplikasi tidak berubah.

Registry pelanggan sekarang disimpan di tiap controller, sehingga unit test
tidak lagi perlu menyalin atau memulihkan data pelanggan aplikasi.
"""

import io
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

from controllers.rental_controller import RentalController, KESALAHAN
from views.komponen import siapkan_halaman

ROOT = Path(__file__).resolve().parent.parent
siapkan_halaman("Uji Sistem", "🧪",
                "Jalankan unit test dan uji skenario alur aplikasi",
                peran="admin")


# ---------- 1. Unit test ----------
def jalankan_unit_test():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.discover(
        str(ROOT / "tests"), top_level_dir=str(ROOT))
    log = io.StringIO()
    hasil = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    return hasil, log.getvalue()


# ---------- 2. Uji skenario ----------
def harus_gagal(fungsi):
    """True jika fungsi melempar kesalahan yang diharapkan (validasi bekerja)."""
    try:
        fungsi()
    except KESALAHAN:
        return True
    return False


def jalankan_skenario():
    hasil = []

    def langkah(nama, uji):
        try:
            ok = bool(uji())
            hasil.append((nama, ok, "" if ok else "hasil tidak sesuai harapan"))
        except Exception as e:  # noqa: BLE001 - semua error dilaporkan
            hasil.append((nama, False, f"{type(e).__name__}: {e}"))

    ctrl = RentalController()
    kendaraan = ctrl.daftar_kendaraan()
    awal = ctrl.statistik()
    mobil, motor = kendaraan[0], kendaraan[-1]
    struk_sewa = None
    struk_kembali = None

    langkah("Data kendaraan awal tersedia", lambda: len(kendaraan) > 0)
    langkah("Daftarkan pelanggan lengkap",
            lambda: ctrl.daftarkan_pelanggan(
                "UJI01", "Pelanggan Uji", nik="1234567890123456",
                no_hp="081234567890", alamat="Jl. Uji 1", sim="A").nama
            == "Pelanggan Uji")
    langkah("ID pelanggan ganda ditolak",
            lambda: harus_gagal(
                lambda: ctrl.daftarkan_pelanggan("UJI01", "Lain")))
    langkah("NIK pendek ditolak",
            lambda: harus_gagal(
                lambda: ctrl.daftarkan_pelanggan(
                    "UJI02", "Lain", nik="123", no_hp="081234567890",
                    alamat="Jl. Uji 2")))
    langkah("Bayar kurang ditolak",
            lambda: harus_gagal(
                lambda: ctrl.proses_sewa("UJI01", mobil, 3, jumlah_bayar=1000)))

    def sewa_dengan_bayar():
        nonlocal struk_sewa
        struk_sewa = ctrl.proses_sewa(
            "UJI01", mobil, 3, metode_bayar="Transfer",
            jumlah_bayar=mobil.hitung_biaya(3) + 5000)
        return "STRUK" in struk_sewa

    langkah("Sewa dengan pembayaran menghasilkan struk", sewa_dengan_bayar)
    langkah("Struk memuat kembalian",
            lambda: "Kembalian" in struk_sewa and "5,000" in struk_sewa)
    langkah("Tanggal mulai dan jatuh tempo tercatat",
            lambda: bool(ctrl.riwayat_transaksi()[0].tanggal_mulai)
            and bool(ctrl.riwayat_transaksi()[0].jatuh_tempo))
    langkah("Kendaraan jadi tidak tersedia setelah sewa",
            lambda: ctrl.statistik()["tersedia"] == awal["tersedia"] - 1)
    langkah("Sewa kendaraan yang sama ditolak",
            lambda: harus_gagal(lambda: ctrl.proses_sewa("UJI01", mobil, 1)))
    langkah("Pelanggan tidak terdaftar ditolak",
            lambda: harus_gagal(lambda: ctrl.proses_sewa("TIDAKADA", motor, 1)))
    langkah("Lama sewa 0 hari ditolak",
            lambda: harus_gagal(lambda: ctrl.proses_sewa("UJI01", motor, 0)))
    langkah("Lama sewa bertipe bool ditolak",
            lambda: harus_gagal(lambda: ctrl.proses_sewa("UJI01", motor, True)))
    langkah("Laporan mencatat 1 transaksi",
            lambda: ctrl.ringkasan_laporan()["jumlah"] == 1)
    langkah("Transaksi masih aktif sebelum dikembalikan",
            lambda: ctrl.riwayat_transaksi()[0].status == "aktif")

    daftar_transaksi = ctrl.riwayat_transaksi()
    transaksi = daftar_transaksi[0] if daftar_transaksi else None
    tanggal_telat = ((date.fromisoformat(transaksi.jatuh_tempo)
                      + timedelta(days=2)).isoformat()
                     if transaksi else date.today().isoformat())
    denda_harus = mobil.hitung_denda(2) if transaksi else 0

    def kembalikan_terlambat():
        nonlocal struk_kembali
        struk_kembali = ctrl.kembalikan(mobil, tanggal_kembali=tanggal_telat)
        return "STRUK PENGEMBALIAN" in struk_kembali and mobil.tersedia

    langkah("Kembalikan terlambat", kembalikan_terlambat)
    langkah("Keterlambatan tercatat 2 hari",
            lambda: transaksi.keterlambatan == 2)
    langkah("Denda sesuai jenis kendaraan",
            lambda: transaksi.denda == denda_harus)
    langkah("Struk pengembalian memuat denda",
            lambda: f"{denda_harus:,.0f}" in struk_kembali)
    langkah("Total pendapatan termasuk denda",
            lambda: abs(ctrl.ringkasan_laporan()["total"]
                        - (mobil.hitung_biaya(3) + denda_harus)) < 0.01)
    langkah("Transaksi jadi selesai setelah dikembalikan",
            lambda: transaksi.status == "selesai")
    langkah("Kembalikan kendaraan yang tidak disewa ditolak",
            lambda: harus_gagal(lambda: ctrl.kembalikan(mobil)))
    langkah("Tambah kendaraan baru",
            lambda: ctrl.tambah_kendaraan("Motor", "UJI 1 X", "Vario", 90000, 125)
            .jenis() == "Motor")
    langkah("Plat ganda ditolak",
            lambda: harus_gagal(
                lambda: ctrl.tambah_kendaraan("Mobil", "UJI 1 X", "X", 1000, 4)))
    langkah("Plat kosong ditolak",
            lambda: harus_gagal(
                lambda: ctrl.tambah_kendaraan("Motor", "  ", "X", 1000, 125)))
    return hasil


# ---------- Tampilan ----------
st.write("Halaman ini mengecek apakah semua bagian aplikasi berjalan dengan benar.")
st.caption("Uji memakai controller tersendiri di memori, jadi data aplikasi "
           "dan file database/data.json tidak berubah.")

tab_unit, tab_skenario = st.tabs(["🧪 Unit test", "🔎 Uji skenario"])

with tab_unit:
    if st.button("▶️ Jalankan unit test", key="tombol_unit_test"):
        try:
            hasil, log = jalankan_unit_test()
            gagal = len(hasil.failures) + len(hasil.errors)
            kiri, tengah, kanan = st.columns(3)
            kiri.metric("Test dijalankan", hasil.testsRun)
            tengah.metric("✅ Lulus", hasil.testsRun - gagal)
            kanan.metric("❌ Gagal/error", gagal)
            if hasil.wasSuccessful():
                st.toast(f"Semua {hasil.testsRun} test lulus.", icon="✅")
                st.success(f"Semua {hasil.testsRun} test lulus.")
            else:
                st.error(f"{gagal} test gagal atau error dari {hasil.testsRun} test.")
            with st.expander("📄 Log lengkap unittest"):
                st.code(log, language=None)
        except Exception as e:  # noqa: BLE001
            st.error(f"Unit test tidak bisa dijalankan: {e}")

with tab_skenario:
    if st.button("▶️ Jalankan uji skenario", key="tombol_uji_skenario"):
        baris = jalankan_skenario()
        lulus = sum(1 for _, ok, _ in baris if ok)
        gagal = len(baris) - lulus
        kiri, kanan = st.columns(2)
        kiri.metric("✅ Lulus", lulus)
        kanan.metric("❌ Gagal", gagal)
        if gagal == 0:
            st.toast(f"Semua {len(baris)} langkah lulus.", icon="✅")
            st.success(f"Semua {len(baris)} langkah lulus.")
        else:
            st.error(f"{gagal} dari {len(baris)} langkah gagal.")
        st.dataframe({
            "Langkah": [n for n, _, _ in baris],
            "Hasil": ["✅ Lulus" if ok else "❌ Gagal" for _, ok, _ in baris],
            "Keterangan": [p or "-" for _, _, p in baris],
        }, hide_index=True)
