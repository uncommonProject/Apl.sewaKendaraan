import unittest

from models.pembayaran import Pembayaran
from models.pengecualian import JumlahBayarKurangError


class TestPembayaran(unittest.TestCase):
    def test_status_awal_belum_lunas(self):
        bayar = Pembayaran("Tunai", 100000, 100000)
        self.assertEqual(bayar.status, "Belum Lunas")
        self.assertEqual(bayar.kembalian, 0)

    def test_bayar_pas(self):
        bayar = Pembayaran("Transfer", 100000, 100000).proses()
        self.assertEqual(bayar.status, "Lunas")
        self.assertEqual(bayar.kembalian, 0)

    def test_bayar_lebih(self):
        bayar = Pembayaran("Tunai", 150000, 100000).proses()
        self.assertEqual(bayar.kembalian, 50000)

    def test_bayar_kurang_ditolak(self):
        bayar = Pembayaran("Tunai", 50000, 100000)
        with self.assertRaises(JumlahBayarKurangError):
            bayar.proses()
        self.assertEqual(bayar.status, "Belum Lunas")

    def test_metode_tidak_dikenal(self):
        with self.assertRaises(ValueError):
            Pembayaran("QRIS", 100000, 100000)

    def test_jumlah_tidak_valid(self):
        with self.assertRaises(ValueError):
            Pembayaran("Tunai", -1, 100000)
        with self.assertRaises(ValueError):
            Pembayaran("Tunai", True, 100000)

    def test_str(self):
        bayar = Pembayaran("Transfer", 150000, 100000).proses()
        self.assertIn("Transfer", str(bayar))
        self.assertIn("50,000", str(bayar))


if __name__ == "__main__":
    unittest.main()
