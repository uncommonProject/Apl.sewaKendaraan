import json
import tempfile
import unittest
from pathlib import Path

from controllers.rental_controller import RentalController
from models.pelanggan import Pelanggan, PelangganTidakTerdaftarError


class TestPelanggan(unittest.TestCase):
    def setUp(self):
        self.ctrl = RentalController()

    def test_daftar_dan_cari(self):
        p = self.ctrl.daftarkan_pelanggan("P1", "Budi")
        self.assertIs(self.ctrl.cari_pelanggan("P1"), p)
        self.assertTrue(p.terdaftar)

    def test_cari_tidak_terdaftar(self):
        with self.assertRaises(PelangganTidakTerdaftarError):
            self.ctrl.cari_pelanggan("XXX")

    def test_id_ganda_ditolak(self):
        self.ctrl.daftarkan_pelanggan("P1", "Budi")
        with self.assertRaises(ValueError):
            self.ctrl.daftarkan_pelanggan("P1", "Siti")

    def test_data_kosong_ditolak(self):
        with self.assertRaises(ValueError):
            Pelanggan("P1", "  ")

    def test_daftar_semua(self):
        self.assertEqual(self.ctrl.daftar_pelanggan(), [])
        p = self.ctrl.daftarkan_pelanggan("P1", "Budi")
        self.assertEqual(self.ctrl.daftar_pelanggan(), [p])

    def test_riwayat(self):
        p = Pelanggan("P1", "Budi")
        self.assertEqual(p.get_riwayat(), [])
        p.tambah_riwayat("transaksi-1")
        self.assertEqual(p.get_riwayat(), ["transaksi-1"])

    def test_str_dan_repr(self):
        p = Pelanggan("P1", "Budi")
        self.assertEqual(str(p), "Budi (P1)")
        self.assertIn("P1", repr(p))

    def test_identitas_valid(self):
        p = Pelanggan("P1", "Budi", "1234567890123456", "081234567890",
                      "Jl. Merdeka 1", "A")
        self.assertEqual(p.nik, "1234567890123456")
        self.assertEqual(p.no_hp, "081234567890")
        self.assertEqual(p.alamat, "Jl. Merdeka 1")
        self.assertEqual(p.sim, "A")
        self.assertEqual(p.nik_tampil, "************3456")

    def test_no_hp_plus_62_valid(self):
        p = Pelanggan("P1", "Budi", "1234567890123456", "+6281234567890",
                      "Jl. Merdeka 1")
        self.assertEqual(p.no_hp, "+6281234567890")

    def test_nik_tidak_valid(self):
        for nik in ("123456789012345", "12345678901234567", "1234abcd90123456"):
            with self.subTest(nik=nik), self.assertRaises(ValueError):
                Pelanggan("P1", "Budi", nik, "081234567890", "Jl. Merdeka 1")

    def test_no_hp_tidak_valid(self):
        for hp in ("081234567", "08123abc7890", "6281234567890"):
            with self.subTest(hp=hp), self.assertRaises(ValueError):
                Pelanggan("P1", "Budi", "1234567890123456", hp, "Jl. Merdeka 1")

    def test_alamat_kosong_ditolak(self):
        with self.assertRaises(ValueError):
            Pelanggan("P1", "Budi", "1234567890123456", "081234567890", "  ")

    def test_sim_tidak_valid(self):
        with self.assertRaises(ValueError):
            Pelanggan("P1", "Budi", sim="B")

    def test_identitas_lewat_controller(self):
        p = self.ctrl.daftarkan_pelanggan(
            "P2", "Siti", nik="1111222233334444", no_hp="+6281234567890",
            alamat="Jl. Sudirman 2", sim="C")
        self.assertEqual(self.ctrl.cari_pelanggan("P2"), p)
        self.assertEqual(p.sim, "C")
        self.assertEqual(p.nik_tampil, "************4444")

    def test_data_lama_tanpa_identitas_bisa_dimuat(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            path.write_text(json.dumps({
                "kendaraan": [],
                "pelanggan": [{"id_pelanggan": "LAMA", "nama": "Pak Lama"}],
                "transaksi": [],
            }), encoding="utf-8")
            ctrl = RentalController(path=str(path))
            pelanggan = ctrl.cari_pelanggan("LAMA")
            self.assertEqual(pelanggan.nik, "")
            self.assertEqual(pelanggan.no_hp, "")
            self.assertEqual(pelanggan.alamat, "")
            self.assertIsNone(pelanggan.sim)


if __name__ == "__main__":
    unittest.main()
