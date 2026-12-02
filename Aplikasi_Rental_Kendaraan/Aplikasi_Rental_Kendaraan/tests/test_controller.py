import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from controllers.rental_controller import RentalController
from models.kendaraan import TarifTidakValidError
from models.pelanggan import PelangganTidakTerdaftarError
from models.pengecualian import KendaraanTidakDisewaError, JumlahBayarKurangError
from models.penyewaan import KendaraanTidakTersediaError


class TestRentalController(unittest.TestCase):
    def setUp(self):
        self.ctrl = RentalController()
        self.ctrl.daftarkan_pelanggan("P1", "Budi")
        self.avanza = self.ctrl.daftar_kendaraan()[0]

    def test_data_awal(self):
        self.assertEqual(len(self.ctrl.daftar_kendaraan()), 4)

    def test_tambah_kendaraan(self):
        k = self.ctrl.tambah_kendaraan("Motor", "G 9 ZZ", "Vario", 90000, 125)
        self.assertEqual(k.jenis(), "Motor")
        self.assertEqual(len(self.ctrl.daftar_kendaraan()), 5)

    def test_tambah_kendaraan_tidak_valid(self):
        with self.assertRaises(ValueError):
            self.ctrl.tambah_kendaraan("Truk", "G 9 ZZ", "X", 1000, 1)
        with self.assertRaises(ValueError):
            self.ctrl.tambah_kendaraan("Mobil", "G 1234 AB", "X", 1000, 1)
        with self.assertRaises(TarifTidakValidError):
            self.ctrl.tambah_kendaraan("Mobil", "G 9 ZZ", "X", 0, 4)

    def test_plat_atau_merk_kosong_ditolak(self):
        with self.assertRaises(ValueError):
            self.ctrl.tambah_kendaraan("Mobil", "  ", "Avanza", 1000, 4)
        with self.assertRaises(ValueError):
            self.ctrl.tambah_kendaraan("Mobil", "G 8 XX", "  ", 1000, 4)

    def test_proses_sewa_menghasilkan_struk(self):
        struk = self.ctrl.proses_sewa("P1", self.avanza, 2)
        self.assertIn("Budi", struk)
        self.assertIn("630,000", struk)
        self.assertFalse(self.avanza.tersedia)

    def test_struk_memuat_pembayaran(self):
        struk = self.ctrl.proses_sewa(
            "P1", self.avanza, 2, metode_bayar="Transfer", jumlah_bayar=700000)
        self.assertIn("Transfer", struk)
        self.assertIn("700,000", struk)
        self.assertIn("Kembalian", struk)
        self.assertIn("70,000", struk)

    def test_bayar_kurang_ditolak(self):
        with self.assertRaises(JumlahBayarKurangError):
            self.ctrl.proses_sewa("P1", self.avanza, 2, jumlah_bayar=100000)
        self.assertTrue(self.avanza.tersedia)

    def test_struk_pengembalian_memuat_denda_dan_total(self):
        self.ctrl.proses_sewa("P1", self.avanza, 2,
                              metode_bayar="Transfer", jumlah_bayar=700000)
        transaksi = self.ctrl.riwayat_transaksi()[0]
        tanggal_telat = (date.fromisoformat(transaksi.jatuh_tempo)
                         + timedelta(days=2))
        struk = self.ctrl.kembalikan(
            self.avanza, tanggal_kembali=tanggal_telat.isoformat())
        self.assertIn("STRUK PENGEMBALIAN", struk)
        self.assertIn("Telat     : 2 hari", struk)
        self.assertIn("900,000", struk)
        self.assertIn("Transfer", struk)
        self.assertIn("1,530,000", struk)
        self.assertAlmostEqual(self.ctrl.ringkasan_laporan()["total"], 1530000)

    def test_sewa_gagal(self):
        with self.assertRaises(PelangganTidakTerdaftarError):
            self.ctrl.proses_sewa("XXX", self.avanza, 1)
        self.ctrl.proses_sewa("P1", self.avanza, 1)
        with self.assertRaises(KendaraanTidakTersediaError):
            self.ctrl.proses_sewa("P1", self.avanza, 1)

    def test_kembalikan(self):
        self.ctrl.proses_sewa("P1", self.avanza, 1)
        self.assertEqual(self.ctrl.kendaraan_disewa(), [self.avanza])
        self.ctrl.kembalikan(self.avanza)
        self.assertTrue(self.avanza.tersedia)
        with self.assertRaises(KendaraanTidakDisewaError):
            self.ctrl.kembalikan(self.avanza)

    def test_kembali_menyelesaikan_transaksi(self):
        self.ctrl.proses_sewa("P1", self.avanza, 1)
        self.ctrl.kembalikan(self.avanza)
        transaksi = self.ctrl.riwayat_transaksi()[0]
        self.assertEqual(transaksi.status, "selesai")
        self.assertIsNotNone(transaksi.tanggal_kembali)

    def test_laporan(self):
        kosong = self.ctrl.ringkasan_laporan()
        self.assertEqual(kosong["jumlah"], 0)
        self.assertEqual(kosong["total"], 0)
        self.assertEqual(kosong["rekap"], {})
        self.ctrl.proses_sewa("P1", self.avanza, 2)
        data = self.ctrl.ringkasan_laporan()
        self.assertEqual(data["jumlah"], 1)
        self.assertAlmostEqual(data["total"], 630000)
        self.assertEqual(self.ctrl.statistik()["tersedia"], 3)

    def test_registry_tiap_controller_terpisah(self):
        lain = RentalController()
        self.assertEqual(lain.daftar_pelanggan(), [])
        with self.assertRaises(PelangganTidakTerdaftarError):
            lain.cari_pelanggan("P1")

    def test_penyimpanan_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            ctrl = RentalController(path=str(path))
            ctrl.daftarkan_pelanggan("P9", "Siti")
            motor = ctrl.tambah_kendaraan("Motor", "G 9 ZZ", "Vario", 90000, 125)
            ctrl.proses_sewa("P9", motor, 2)
            self.assertTrue(path.exists())
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(len(data["pelanggan"]), 1)
            self.assertEqual(len(data["transaksi"]), 1)

            ctrl2 = RentalController(path=str(path))
            self.assertEqual(ctrl2.statistik()["pelanggan"], 1)
            self.assertEqual(ctrl2.statistik()["transaksi"], 1)
            motor2 = ctrl2.daftar_kendaraan()[-1]
            self.assertFalse(motor2.tersedia)
            ctrl2.kembalikan(motor2)
            data2 = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data2["transaksi"][0]["status"], "selesai")

    def test_data_lama_tanpa_field_baru_bisa_dimuat(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            lama = {
                "kendaraan": [{"jenis": "Mobil", "plat": "G 1 A",
                               "merk": "Avanza", "tarif": 300000,
                               "tambahan": 7, "tersedia": False}],
                "pelanggan": [{"id_pelanggan": "LAMA", "nama": "Pak Lama"}],
                "transaksi": [{"plat": "G 1 A", "id_pelanggan": "LAMA",
                               "hari": 2, "status": "selesai",
                               "tanggal_mulai": "2026-01-01 10:00",
                               "tanggal_kembali": "2026-01-03 10:00"}],
            }
            path.write_text(json.dumps(lama), encoding="utf-8")
            ctrl = RentalController(path=str(path))
            transaksi = ctrl.riwayat_transaksi()[0]
            self.assertEqual(transaksi.keterlambatan, 0)
            self.assertEqual(transaksi.denda, 0)
            self.assertIsNone(transaksi.pembayaran)
            self.assertAlmostEqual(
                ctrl.ringkasan_laporan()["total"], 630000)

    def test_file_rusak_diapati(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            path.write_text("{ rusak", encoding="utf-8")
            ctrl = RentalController(path=str(path))
            self.assertEqual(len(ctrl.daftar_kendaraan()), 4)
            self.assertEqual(ctrl.daftar_pelanggan(), [])


if __name__ == "__main__":
    unittest.main()
