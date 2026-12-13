import unittest

from models.kendaraan import Kendaraan, Mobil, Motor, TarifTidakValidError
from models.pengecualian import KendaraanTidakDisewaError, KendaraanTidakTersediaError


class KendaraanUji(Kendaraan):
    """Subclass kecil untuk menguji perilaku kelas dasar yang abstrak."""

    def jenis(self):
        return "Uji"

    def hitung_biaya(self, hari):
        return super().hitung_biaya(hari)


class TestKendaraan(unittest.TestCase):
    def test_atribut_dan_status_awal(self):
        k = KendaraanUji("G 1 A", "Generik", 100000)
        self.assertEqual(k.plat, "G 1 A")
        self.assertTrue(k.tersedia)

    def test_tarif_tidak_valid(self):
        with self.assertRaises(TarifTidakValidError):
            KendaraanUji("G 1 A", "Generik", 0)
        with self.assertRaises(TarifTidakValidError):
            KendaraanUji("G 1 A", "Generik", "murah")

    def test_setter_tarif(self):
        k = KendaraanUji("G 1 A", "Generik", 100000)
        k.tarif_per_hari = 150000
        self.assertEqual(k.tarif_per_hari, 150000)
        with self.assertRaises(TarifTidakValidError):
            k.tarif_per_hari = -5

    def test_biaya_mobil_ada_asuransi(self):
        self.assertAlmostEqual(Mobil("G 1 A", "Avanza", 300000, 7).hitung_biaya(2), 630000)

    def test_biaya_motor_diskon_7_hari(self):
        m = Motor("G 2 B", "Beat", 100000, 110)
        self.assertAlmostEqual(m.hitung_biaya(3), 300000)
        self.assertAlmostEqual(m.hitung_biaya(7), 630000)

    def test_polymorphism(self):
        for k, jenis in [(Mobil("G 1 A", "A", 100000, 5), "Mobil"),
                         (Motor("G 2 B", "B", 100000, 110), "Motor")]:
            self.assertEqual(k.jenis(), jenis)
            self.assertIsInstance(k, Kendaraan)

    def test_kendaraan_abstrak(self):
        with self.assertRaises(TypeError):
            Kendaraan("G 9 Z", "Generik", 100000)

    def test_plat_dan_merk_kosong_ditolak(self):
        with self.assertRaises(ValueError):
            KendaraanUji("  ", "Generik", 100000)
        with self.assertRaises(ValueError):
            KendaraanUji("G 1 A", "  ", 100000)

    def test_kapasitas_dan_cc_harus_positif(self):
        with self.assertRaises(ValueError):
            Mobil("G 1 A", "Avanza", 100000, 0)
        with self.assertRaises(ValueError):
            Motor("G 2 B", "Beat", 100000, -1)

    def test_sewakan_dan_kembalikan(self):
        k = KendaraanUji("G 3 C", "Uji", 100000)
        k.sewakan()
        self.assertFalse(k.tersedia)
        with self.assertRaises(KendaraanTidakTersediaError):
            k.sewakan()
        k.kembalikan()
        self.assertTrue(k.tersedia)
        with self.assertRaises(KendaraanTidakDisewaError):
            k.kembalikan()

    def test_batas_diskon_motor_enam_hari(self):
        m = Motor("G 2 B", "Beat", 100000, 110)
        self.assertAlmostEqual(m.hitung_biaya(6), 600000)
        self.assertAlmostEqual(m.hitung_biaya(7), 630000)

    def test_str_dan_repr(self):
        k = Mobil("G 1 A", "Avanza", 300000, 7)
        self.assertIn("Avanza", str(k))
        self.assertIn("Mobil", repr(k))

    def test_denda_mobil_dan_motor(self):
        mobil = Mobil("G 1 A", "Avanza", 300000, 7)
        motor = Motor("G 2 B", "Beat", 100000, 110)
        self.assertEqual(mobil.hitung_denda(0), 0)
        self.assertEqual(mobil.hitung_denda(1), 450000)
        self.assertEqual(mobil.hitung_denda(3), 1350000)
        self.assertEqual(motor.hitung_denda(0), 0)
        self.assertEqual(motor.hitung_denda(1), 100000)
        self.assertEqual(motor.hitung_denda(3), 300000)


if __name__ == "__main__":
    unittest.main()
