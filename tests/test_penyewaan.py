import unittest

from models.kendaraan import Mobil, Motor
from models.pelanggan import Pelanggan, PelangganTidakTerdaftarError
from models.pengecualian import (
    RentalError, SIMTidakSesuaiError, TanggalKembaliTidakValidError,
)
from models.penyewaan import Penyewaan, KendaraanTidakTersediaError


class TestPenyewaan(unittest.TestCase):
    def setUp(self):
        self.mobil = Mobil("G 1 A", "Avanza", 300000, 7)
        self.budi = Pelanggan("P1", "Budi")
        self.budi.tandai_terdaftar()

    def test_total_biaya(self):
        self.assertAlmostEqual(Penyewaan(self.mobil, self.budi, 2).total_biaya(), 630000)

    def test_proses_berhasil(self):
        p = Penyewaan(self.mobil, self.budi, 2)
        p.proses()
        self.assertFalse(self.mobil.tersedia)
        self.assertEqual(p.status, "aktif")
        self.assertFalse(p.selesai)
        self.assertEqual(self.budi.get_riwayat(), [p])

    def test_kendaraan_tidak_tersedia(self):
        Penyewaan(self.mobil, self.budi, 1).proses()
        with self.assertRaises(KendaraanTidakTersediaError):
            Penyewaan(self.mobil, self.budi, 1).proses()

    def test_pelanggan_belum_terdaftar(self):
        belum = Pelanggan("P2", "Belum daftar")
        with self.assertRaises(PelangganTidakTerdaftarError):
            Penyewaan(self.mobil, belum, 1).proses()

    def test_durasi_tidak_valid(self):
        with self.assertRaises(ValueError):
            Penyewaan(self.mobil, self.budi, 0)

    def test_hari_bool_ditolak(self):
        with self.assertRaises(ValueError):
            Penyewaan(self.mobil, self.budi, True)

    def test_status_aktif_lalu_selesai(self):
        p = Penyewaan(self.mobil, self.budi, 2)
        p.proses()
        self.assertEqual(p.status, "aktif")
        self.assertIsNone(p.tanggal_kembali)
        p.selesaikan()
        self.assertEqual(p.status, "selesai")
        self.assertTrue(p.selesai)
        self.assertIsNotNone(p.tanggal_kembali)
        self.assertTrue(self.mobil.tersedia)

    def test_selesai_dua_kali_ditolak(self):
        p = Penyewaan(self.mobil, self.budi, 1)
        p.proses()
        p.selesaikan()
        with self.assertRaises(RentalError):
            p.selesaikan()

    def test_str_dan_repr(self):
        p = Penyewaan(self.mobil, self.budi, 2)
        self.assertIn("Budi", str(p))
        self.assertIn("Penyewaan", repr(p))

    def test_jatuh_tempo(self):
        p = Penyewaan(self.mobil, self.budi, 2,
                      tanggal_mulai="2026-01-01 10:00")
        self.assertEqual(p.jatuh_tempo, "2026-01-03")

    def test_kembali_tepat_waktu_tanpa_denda(self):
        p = Penyewaan(self.mobil, self.budi, 2,
                      tanggal_mulai="2026-01-01 10:00")
        p.proses()
        p.selesaikan("2026-01-03")
        self.assertEqual(p.keterlambatan, 0)
        self.assertEqual(p.denda, 0)
        self.assertEqual(p.total_pendapatan(), 630000)

    def test_kembali_terlambat_mobil(self):
        p = Penyewaan(self.mobil, self.budi, 2,
                      tanggal_mulai="2026-01-01 10:00")
        p.proses()
        p.selesaikan("2026-01-04")
        self.assertEqual(p.keterlambatan, 1)
        self.assertEqual(p.denda, 450000)
        self.assertEqual(p.total_pendapatan(), 1080000)
        self.assertEqual(p.pembayaran_denda.metode, "Tunai")

    def test_kembali_terlambat_beberapa_hari_motor(self):
        motor = Motor("G 2 B", "Beat", 100000, 110)
        p = Penyewaan(motor, self.budi, 3,
                      tanggal_mulai="2026-01-01 10:00")
        p.proses()
        p.selesaikan("2026-01-07")
        self.assertEqual(p.keterlambatan, 3)
        self.assertEqual(p.denda, 300000)
        self.assertEqual(p.total_pendapatan(), 600000)

    def test_tanggal_kembali_sebelum_mulai_ditolak(self):
        p = Penyewaan(self.mobil, self.budi, 2,
                      tanggal_mulai="2026-01-01 10:00")
        p.proses()
        with self.assertRaises(TanggalKembaliTidakValidError):
            p.selesaikan("2025-12-31")
        self.assertEqual(p.status, "aktif")
        self.assertFalse(self.mobil.tersedia)

    def test_sim_sesuai_diterima(self):
        pemilik_sim_a = Pelanggan("P3", "Budi", "1234567890123456",
                                  "081234567890", "Jl. X", "A")
        pemilik_sim_a.tandai_terdaftar()
        p = Penyewaan(self.mobil, pemilik_sim_a, 1)
        p.proses()
        self.assertFalse(self.mobil.tersedia)

    def test_sim_tidak_sesuai_ditolak(self):
        pemilik_sim_c = Pelanggan("P4", "Budi", "1234567890123456",
                                  "081234567890", "Jl. X", "C")
        pemilik_sim_c.tandai_terdaftar()
        p = Penyewaan(self.mobil, pemilik_sim_c, 1)
        with self.assertRaises(SIMTidakSesuaiError):
            p.proses()
        self.assertTrue(self.mobil.tersedia)


if __name__ == "__main__":
    unittest.main()
