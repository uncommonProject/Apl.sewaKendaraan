"""Unit test class Penyewaan (dan integrasinya dengan RentalManager/Laporan).

Jalankan:  python -m unittest test_penyewaan_v3 -v
(letakkan satu folder dengan rental_app_v3.py)
"""
import unittest
from datetime import datetime, timedelta

import csv
import os
import tempfile

from rental_app_v3 import (
    DataRusakError, DataTidakDitemukanError, EWallet, InputTidakValidError, KartuDebitKredit,
    KendaraanTidakTersediaError, Laporan, Mobil, Motor, Pelanggan, PembayaranError, Penyewaan,
    QRIS, RentalManager, SewaSudahSelesaiError, SyaratSewaError, Tunai, TransferBank,
    buat_metode, parse_rupiah, rupiah,
)


class TestPenyewaan(unittest.TestCase):
    def setUp(self):
        self.mobil = Mobil("Avanza", "G 1 A", 350_000, 7)
        self.motor = Motor("Beat", "G 2 B", 100_000, 110)
        self.punya_sim = Pelanggan(1, "Budi", "081234567890", "X", "3374010101900001", "123456789012")
        self.tanpa_sim = Pelanggan(2, "Siti", "085711223344", "X", "3327010202950002")
        self.t0 = datetime(2026, 1, 1, 10, 0)

    def sewa(self, **kw):
        return Penyewaan(1, kw.get("p", self.punya_sim), kw.get("k", self.mobil),
                         kw.get("hari", 2), kw.get("supir", False), self.t0)

    # ---- pembuatan sewa ----
    def test_sewa_baru(self):
        s = self.sewa()
        self.assertEqual(s.total, 700_000)
        self.assertEqual(s.status, Penyewaan.STATUS_AKTIF)
        self.assertTrue(s.aktif)
        self.assertFalse(self.mobil.tersedia)
        self.assertEqual(s.jatuh_tempo, self.t0 + timedelta(days=2))

    def test_mobil_dengan_supir(self):
        self.assertEqual(self.sewa(supir=True).total, 350_000 * 2 + 150_000 * 2)

    def test_durasi_tidak_valid(self):
        for hari in (0, -1, 1.5, True, "3", 366):
            with self.assertRaises(InputTidakValidError, msg=repr(hari)):
                self.sewa(hari=hari)
        self.assertTrue(self.mobil.tersedia)  # gagal tidak meninggalkan efek samping

    def test_sim_wajib_jika_tanpa_supir(self):
        with self.assertRaises(SyaratSewaError):
            self.sewa(p=self.tanpa_sim)
        self.assertTrue(self.mobil.tersedia)
        self.assertEqual(self.sewa(p=self.tanpa_sim, supir=True).total, 1_000_000)  # dengan supir boleh

    def test_motor_tidak_bisa_dengan_supir(self):
        with self.assertRaises(SyaratSewaError):
            self.sewa(k=self.motor, supir=True)
        self.assertTrue(self.motor.tersedia)

    def test_kendaraan_sedang_disewa(self):
        self.sewa()
        with self.assertRaises(KendaraanTidakTersediaError):
            self.sewa()

    # ---- selesai / denda ----
    def test_selesai_tepat_waktu(self):
        s = self.sewa()
        s.selesai(self.t0 + timedelta(days=2))
        self.assertEqual((s.status, s.denda, s.total_akhir), ("selesai", 0, 700_000))
        self.assertEqual(s.tanggal_kembali, self.t0 + timedelta(days=2))
        self.assertTrue(self.mobil.tersedia)

    def test_selesai_lebih_cepat_tidak_ada_refund(self):
        s = self.sewa()
        s.selesai(self.t0 + timedelta(hours=5))
        self.assertEqual((s.denda, s.total_akhir), (0, 700_000))

    def test_denda_dibulatkan_ke_atas(self):
        s = self.sewa()   # jatuh tempo t0 + 2 hari
        s.selesai(s.jatuh_tempo + timedelta(hours=1))      # terlambat 1 jam -> 1 hari
        self.assertEqual(s.denda, int(350_000 * 0.5 * 1))
        s2 = Penyewaan(2, self.punya_sim, self.motor, 1, False, self.t0)
        s2.selesai(s2.jatuh_tempo + timedelta(days=1, hours=1))  # 1 hari 1 jam -> 2 hari
        self.assertEqual((s2.denda, s2.total_akhir), (100_000, 200_000))

    def test_selesai_dua_kali_ditolak_dan_tidak_membebaskan_kendaraan(self):
        s1 = self.sewa()
        s1.selesai(self.t0 + timedelta(days=1))
        Penyewaan(2, self.punya_sim, self.mobil, 1, False, self.t0)   # disewa orang lain
        with self.assertRaises(SewaSudahSelesaiError):
            s1.selesai()
        self.assertFalse(self.mobil.tersedia)

    def test_tanggal_kembali_sebelum_sewa(self):
        s = self.sewa()
        with self.assertRaises(InputTidakValidError):
            s.selesai(self.t0 - timedelta(days=1))
        self.assertTrue(s.aktif)

    def test_terlambat(self):
        s = self.sewa()
        self.assertFalse(s.terlambat(self.t0 + timedelta(days=1)))
        self.assertTrue(s.terlambat(self.t0 + timedelta(days=3)))
        s.selesai(self.t0 + timedelta(days=3))
        self.assertFalse(s.terlambat(self.t0 + timedelta(days=9)))

    # ---- batal ----
    def test_batal(self):
        s = self.sewa()
        s.batal()
        self.assertEqual((s.status, s.total_akhir), ("batal", 0))
        self.assertTrue(self.mobil.tersedia)
        with self.assertRaises(SewaSudahSelesaiError):
            s.batal()
        with self.assertRaises(SewaSudahSelesaiError):
            s.selesai()

    # ---- enkapsulasi ----
    def test_atribut_read_only(self):
        s = self.sewa()
        for nama, nilai in (("total", 0), ("hari", -5), ("aktif", False), ("status", "selesai"), ("denda", 0)):
            with self.assertRaises(AttributeError, msg=nama):
                setattr(s, nama, nilai)

    def test_rincian(self):
        s = self.sewa()
        s.selesai(s.jatuh_tempo + timedelta(days=1))
        self.assertEqual(s.rincian(), {"Biaya sewa": 700_000, "Denda": 175_000, "Total": 875_000})


class TestIntegrasiManager(unittest.TestCase):
    def setUp(self):
        self.m = RentalManager()   # berisi contoh kendaraan & 2 pelanggan ber-SIM

    def test_nomor_sewa_tidak_terpakai_jika_gagal(self):
        self.assertEqual(self.m.buat_sewa(1, "G 1234 AB", 2).id, 1)
        with self.assertRaises(InputTidakValidError):
            self.m.buat_sewa(1, "G 5678 CD", 0)
        self.assertEqual(self.m.buat_sewa(2, "G 5678 CD", 1).id, 2)

    def test_sewa_tidak_ditemukan(self):
        for aksi in (self.m.batalkan_sewa, self.m.selesaikan_sewa):
            with self.assertRaises(DataTidakDitemukanError):
                aksi(999)

    def test_laporan_hanya_sewa_selesai_termasuk_denda(self):
        s1 = self.m.buat_sewa(1, "G 1234 AB", 2)           # Avanza 350.000 x 2
        s2 = self.m.buat_sewa(2, "G 5678 CD", 1)           # Brio, akan dibatalkan
        s3 = self.m.buat_sewa(1, "G 1111 XY", 1)           # Vario, masih aktif
        s1.selesai(s1.tanggal + timedelta(days=5))         # telat 3 hari -> denda 525.000
        self.m.batalkan_sewa(s2.id)
        lap = Laporan(self.m)
        self.assertEqual(lap.pendapatan(), 700_000 + 525_000)
        self.assertEqual(lap.pendapatan_per_jenis(), {"Mobil": 1_225_000})
        self.assertEqual(lap.sewa_aktif(), 1)
        self.assertTrue(s3.aktif)

    def test_hapus_pelanggan_ditolak_saat_sewa_aktif(self):
        self.m.buat_sewa(1, "G 1234 AB", 1)
        with self.assertRaises(InputTidakValidError):
            self.m.hapus_pelanggan(1)


class TestRupiah(unittest.TestCase):
    def test_format(self):
        self.assertEqual(rupiah(0), "Rp 0")
        self.assertEqual(rupiah(1_234_567), "Rp 1.234.567")
        self.assertEqual(rupiah(-2500), "-Rp 2.500")

    def test_parse(self):
        for teks in ("1500000", "Rp 1.500.000", "rp1.500.000", "1.500.000,00"):
            self.assertEqual(parse_rupiah(teks), 1_500_000, teks)
        for salah in ("", "abc", "-5", "1,5jt"):
            with self.assertRaises(InputTidakValidError, msg=salah):
                parse_rupiah(salah)


class TestMetodePembayaran(unittest.TestCase):
    def test_biaya_admin(self):
        self.assertEqual(Tunai().biaya_admin(700_000), 0)
        self.assertEqual(TransferBank("BCA").biaya_admin(700_000), 2_500)
        self.assertEqual(QRIS().biaya_admin(700_000), 4_900)               # 0,7%
        self.assertEqual(EWallet("OVO").biaya_admin(700_000), 10_500)      # 1,5%
        self.assertEqual(KartuDebitKredit("Debit").biaya_admin(700_000), 7_000)
        self.assertEqual(KartuDebitKredit("Kredit").biaya_admin(700_000), 17_500)
        self.assertEqual(QRIS().biaya_admin(101), 1)                       # dibulatkan ke atas

    def test_penyedia_wajib_valid(self):
        with self.assertRaises(PembayaranError):
            TransferBank("Bank Antah Berantah")
        with self.assertRaises(PembayaranError):
            EWallet("")
        with self.assertRaises(PembayaranError):
            buat_metode("Cek Kosong")
        self.assertEqual(buat_metode("E-Wallet", "DANA").label, "E-Wallet (DANA)")

    def test_tunai_kembalian_dan_kurang(self):
        self.assertEqual(Tunai().proses(700_000, 1_000_000), 300_000)
        self.assertEqual(Tunai().proses(700_000), 0)
        with self.assertRaises(PembayaranError):
            Tunai().proses(700_000, 600_000)

    def test_non_tunai_harus_pas(self):
        self.assertEqual(QRIS().proses(704_900), 0)
        with self.assertRaises(PembayaranError):
            QRIS().proses(704_900, 800_000)


class TestPembayaranPenyewaan(unittest.TestCase):
    def setUp(self):
        self.mobil = Mobil("Avanza", "G 1 A", 350_000, 7)
        self.p = Pelanggan(1, "Budi", "081234567890", "X", "3374010101900001", "123456789012")
        self.t0 = datetime(2026, 1, 1, 10, 0)

    def sewa(self, metode=None, diterima=None, id_sewa=1):
        return Penyewaan(id_sewa, self.p, self.mobil, 2, False, self.t0, metode, diterima)

    def test_default_tunai_tanpa_admin(self):
        s = self.sewa()
        self.assertEqual((s.metode.nama, s.biaya_admin, s.dibayar, s.kembalian), ("Tunai", 0, 700_000, 0))

    def test_qris_menambah_admin(self):
        s = self.sewa(QRIS())
        self.assertEqual((s.total, s.biaya_admin, s.dibayar), (700_000, 4_900, 704_900))
        self.assertEqual(s.total_akhir, 700_000)   # admin bukan pendapatan rental

    def test_kembalian_tunai(self):
        self.assertEqual(self.sewa(Tunai(), 1_000_000).kembalian, 300_000)

    def test_gagal_bayar_tidak_ada_efek_samping(self):
        with self.assertRaises(PembayaranError):
            self.sewa(Tunai(), 100_000)
        self.assertTrue(self.mobil.tersedia)

    def test_no_invoice(self):
        self.assertEqual(self.sewa(id_sewa=7).no_invoice, "INV-20260101-0007")

    def test_batal_refund_penuh(self):
        s = self.sewa(QRIS())
        s.batal()
        self.assertEqual((s.refund, s.total_akhir, s.total_dibayar_penyewa), (704_900, 0, 0))

    def test_denda_ditambah_ke_total_dibayar(self):
        s = self.sewa(TransferBank("BNI"))
        s.selesai(s.jatuh_tempo + timedelta(days=1))
        self.assertEqual((s.denda, s.refund), (175_000, 0))
        self.assertEqual(s.total_dibayar_penyewa, 700_000 + 2_500 + 175_000)

    def test_atribut_pembayaran_read_only(self):
        s = self.sewa()
        for nama in ("metode", "biaya_admin", "dibayar", "refund", "no_invoice"):
            with self.assertRaises(AttributeError, msg=nama):
                setattr(s, nama, 0)


class TestPenyimpanan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "data.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_file_dibuat_dan_data_awal_dimuat(self):
        RentalManager(file_data=self.path)
        self.assertTrue(os.path.exists(self.path))
        m2 = RentalManager(file_data=self.path)
        self.assertEqual((len(m2.kendaraan), len(m2.pelanggan), len(m2.penyewaan)), (6, 2, 0))

    def test_laporan_utuh_setelah_ditutup_dan_dibuka_lagi(self):
        m = RentalManager(file_data=self.path)
        s1 = m.buat_sewa(1, "G 1234 AB", 2, False, QRIS())
        s2 = m.buat_sewa(2, "G 5678 CD", 1, False, EWallet("GoPay"))
        m.buat_sewa(1, "G 1111 XY", 1, False, Tunai(), 100_000)          # tetap aktif
        s1.selesai(s1.tanggal + timedelta(days=3))
        m.batalkan_sewa(s2.id)
        sebelum = Laporan(m)

        m2 = RentalManager(file_data=self.path)       # simulasi aplikasi ditutup lalu dibuka lagi
        sesudah = Laporan(m2)
        self.assertEqual(sesudah.riwayat(), sebelum.riwayat())
        self.assertEqual(sesudah.pendapatan(), sebelum.pendapatan())
        self.assertEqual(sesudah.pendapatan_per_metode(), sebelum.pendapatan_per_metode())
        self.assertEqual(sesudah.total_refund(), sebelum.total_refund())
        self.assertEqual(m2.cari_sewa(1).tanggal, s1.tanggal)

    def test_kendaraan_aktif_tetap_disewa_dan_nomor_lanjut(self):
        m = RentalManager(file_data=self.path)
        m.buat_sewa(1, "G 1234 AB", 1)
        m2 = RentalManager(file_data=self.path)
        self.assertFalse(m2.cari_kendaraan("G 1234 AB").tersedia)
        with self.assertRaises(KendaraanTidakTersediaError):
            m2.buat_sewa(2, "G 1234 AB", 1)
        self.assertEqual(m2.buat_sewa(2, "G 5678 CD", 1).id, 2)       # nomor sewa tidak mundur

    def test_riwayat_tetap_ada_setelah_pelanggan_dan_kendaraan_dihapus(self):
        m = RentalManager(file_data=self.path)
        s = m.buat_sewa(1, "G 1111 XY", 1)
        m.selesaikan_sewa(s.id)
        m.hapus_pelanggan(1)
        m.hapus_kendaraan("G 1111 XY")
        m2 = RentalManager(file_data=self.path)
        baris = Laporan(m2).riwayat()
        self.assertEqual((baris[0]["Pelanggan"], baris[0]["Kendaraan"]), ("Budi Santoso", "Honda Vario"))
        self.assertEqual(m2.tambah_pelanggan("Baru", "081111111111", "", "3301010101010001").id, 3)

    def test_perubahan_pelanggan_tersimpan(self):
        m = RentalManager(file_data=self.path)
        m.ubah_pelanggan(1, "Budi S.", "081234567890", "Tegal", "3374010101900001", "123456789012")
        self.assertEqual(RentalManager(file_data=self.path).cari_pelanggan(1).alamat, "Tegal")

    def test_file_rusak(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{bukan json")
        with self.assertRaises(DataRusakError):
            RentalManager(file_data=self.path)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write('{"kendaraan": [{"jenis": "Pesawat"}], "pelanggan": [], "penyewaan": []}')
        with self.assertRaises(DataRusakError):
            RentalManager(file_data=self.path)

    def test_gagal_menyimpan_tidak_crash(self):
        m = RentalManager(file_data=os.path.join(self.tmp.name, "tidak_ada", "data.json"))
        self.assertTrue(m.galat_simpan)
        self.assertEqual(m.buat_sewa(1, "G 1234 AB", 1).id, 1)   # aplikasi tetap jalan


class TestLaporanDetail(unittest.TestCase):
    def setUp(self):
        self.m = RentalManager()
        self.s1 = self.m.buat_sewa(1, "G 1234 AB", 2, False, QRIS())                 # Avanza 700.000
        self.s2 = self.m.buat_sewa(2, "G 5678 CD", 1, False, EWallet("GoPay"))       # Brio 300.000 (batal)
        self.s3 = self.m.buat_sewa(1, "G 1111 XY", 1, False, Tunai(), 100_000)       # Vario 90.000 (aktif)
        self.s4 = self.m.buat_sewa(2, "G 2222 ZZ", 2, False, TransferBank("BCA"))    # NMAX 260.000
        self.s1.selesai(self.s1.tanggal + timedelta(days=3))   # telat 1 hari -> denda 175.000
        self.m.batalkan_sewa(self.s2.id)
        self.s4.selesai(self.s4.tanggal + timedelta(days=1))
        self.lap = Laporan(self.m)

    def test_keuangan(self):
        self.assertEqual(self.lap.pendapatan(), 700_000 + 175_000 + 260_000)
        self.assertEqual(self.lap.pendapatan_sewa_murni(), 960_000)
        self.assertEqual(self.lap.total_denda(), 175_000)
        self.assertEqual(self.lap.total_refund(), 300_000 + 4_500)   # Brio + admin GoPay 1,5%
        self.assertEqual(self.lap.total_biaya_admin(), 4_900 + 0 + 2_500)  # batal tidak dihitung
        self.assertEqual(self.lap.uang_masuk(), 704_900 + 175_000 + 90_000 + 262_500)

    def test_status_dan_statistik(self):
        self.assertEqual(self.lap.jumlah_per_status(), {"aktif": 1, "selesai": 2, "batal": 1})
        self.assertEqual(self.lap.rata_rata_durasi(), 2.0)
        self.assertEqual(self.lap.rata_rata_nilai_transaksi(), (875_000 + 260_000) // 2)
        self.assertEqual(self.lap.jumlah_dengan_supir(), 0)
        self.assertAlmostEqual(self.lap.tingkat_okupansi(), 1 / 6 * 100)  # hanya Vario yang disewa

    def test_per_metode(self):
        per = self.lap.pendapatan_per_metode()
        self.assertEqual(set(per), {"QRIS", "Tunai", "Transfer Bank"})   # e-wallet batal tidak masuk
        self.assertEqual(per["QRIS"], {"transaksi": 1, "uang_masuk": 704_900 + 175_000})

    def test_terlaris_dan_pelanggan_teratas(self):
        self.assertEqual(self.lap.kendaraan_terlaris(1)[0][:3], ("Toyota Avanza", "G 1234 AB", 1))
        self.assertEqual(self.lap.pelanggan_teratas()[0], ("Budi Santoso", 1, 875_000))

    def test_riwayat_dan_filter_status(self):
        semua = self.lap.riwayat()
        self.assertEqual(len(semua), 4)
        self.assertEqual(semua[0]["Plat"], "G 2222 ZZ")            # terbaru di atas
        self.assertEqual({b["Status"] for b in self.lap.riwayat("batal")}, {"Batal"})
        self.assertEqual(set(semua[0]), set(Laporan.KOLOM_RIWAYAT))

    def test_filter_periode(self):
        kemarin = datetime.now().date() - timedelta(days=1)
        self.assertEqual(Laporan(self.m, kemarin - timedelta(days=5), kemarin).pendapatan(), 0)
        self.assertEqual(Laporan(self.m, datetime.now().date()).pendapatan(), self.lap.pendapatan())

    def test_ekspor_csv(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lap.csv")
            self.assertEqual(self.lap.ekspor_csv(path), 4)
            with open(path, encoding="utf-8-sig", newline="") as f:
                baris = list(csv.DictReader(f, delimiter=";"))
            self.assertEqual(len(baris), 4)
            self.assertIn("Metode bayar", baris[0])

    def test_laporan_kosong_tidak_error(self):
        lap = Laporan(RentalManager())
        self.assertEqual((lap.pendapatan(), lap.rata_rata_durasi(), lap.rata_rata_nilai_transaksi()), (0, 0.0, 0))
        self.assertEqual((lap.kendaraan_terlaris(), lap.pelanggan_teratas(), lap.riwayat()), ([], [], []))


if __name__ == "__main__":
    unittest.main()
