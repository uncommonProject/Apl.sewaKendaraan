import json
import os
import tempfile
import unittest
from pathlib import Path

from controllers.rental_controller import RentalController
from models.pengecualian import AksesDitolakError, AutentikasiError
from models.pengguna import Pengguna


class TestAutentikasi(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.path = Path(self._folder.name) / "data.json"
        self._env_lama = os.environ.get("RENTAL_ADMIN_PASSWORD")
        os.environ["RENTAL_ADMIN_PASSWORD"] = "admin123"
        self.ctrl = RentalController(path=str(self.path))

    def tearDown(self):
        if self._env_lama is None:
            os.environ.pop("RENTAL_ADMIN_PASSWORD", None)
        else:
            os.environ["RENTAL_ADMIN_PASSWORD"] = self._env_lama
        self._folder.cleanup()

    def _daftar(self, id_p="P1", nik="1234567890123456", user="budi"):
        return self.ctrl.registrasi_pelanggan(
            id_p, "Budi", nik, "081234567890", "Jl. Merdeka 1", "A",
            user, "rahasia1", "rahasia1")

    def test_admin_awal_bisa_login(self):
        admin = self.ctrl.login("admin", "admin123")
        self.assertTrue(admin.admin)
        self.assertEqual(admin.peran, Pengguna.PERAN_ADMIN)

    def test_password_tidak_disimpan_plaintext(self):
        self._daftar()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        akun = next(u for u in data["pengguna"] if u["username"] == "budi")
        self.assertNotIn("rahasia1", json.dumps(akun))
        self.assertTrue(akun["password_hash"].startswith("pbkdf2_sha256$"))

    def test_login_salah_ditolak(self):
        self._daftar()
        with self.assertRaises(AutentikasiError):
            self.ctrl.login("budi", "salah")
        with self.assertRaises(AutentikasiError):
            self.ctrl.login("tidak_ada", "rahasia1")

    def test_registrasi_nik_dan_username_ganda_ditolak(self):
        self._daftar()
        with self.assertRaises(ValueError):
            self.ctrl.registrasi_pelanggan(
                "P2", "Siti", "1234567890123456", "081234567891",
                "Jl. X", "C", "siti", "rahasia1", "rahasia1")
        with self.assertRaises(AutentikasiError):
            self.ctrl.registrasi_pelanggan(
                "P3", "Siti", "9999999999999999", "081234567891",
                "Jl. X", "C", "budi", "rahasia1", "rahasia1")

    def test_registrasi_password_pendek_ditolak(self):
        with self.assertRaises(AutentikasiError):
            self.ctrl.registrasi_pelanggan(
                "P1", "Budi", "1234567890123456", "081234567890",
                "Jl. X", "A", "budi", "123", "123")

    def test_registrasi_tidak_membuat_admin(self):
        pengguna = self._daftar()
        self.assertEqual(pengguna.peran, Pengguna.PERAN_PELANGGAN)

    def test_ubah_password(self):
        pengguna = self._daftar()
        self.ctrl.set_pelaku(pengguna)
        self.ctrl.ubah_password_saya("rahasia1", "rahasia2", "rahasia2")
        with self.assertRaises(AutentikasiError):
            self.ctrl.login("budi", "rahasia1")
        self.assertEqual(self.ctrl.login("budi", "rahasia2").username, "budi")

    def test_akun_dinonaktifkan_tidak_bisa_login(self):
        pengguna = self._daftar()
        pengguna.nonaktifkan()
        self.ctrl._simpan()
        with self.assertRaises(AutentikasiError):
            self.ctrl.login("budi", "rahasia1")

    def test_pelanggan_tidak_bisa_akses_fitur_admin(self):
        pengguna = self._daftar()
        self.ctrl.set_pelaku(pengguna)
        with self.assertRaises(AksesDitolakError):
            self.ctrl.tambah_kendaraan("Motor", "G 9 ZZ", "Vario", 90000, 125)
        with self.assertRaises(AksesDitolakError):
            self.ctrl.ringkasan_laporan()
        with self.assertRaises(AksesDitolakError):
            self.ctrl.statistik()

    def test_pelanggan_tidak_bisa_lihat_data_pelanggan_lain(self):
        budi = self._daftar("P1", "1234567890123456", "budi")
        self._daftar("P2", "9999999999999999", "siti")
        self.ctrl.set_pelaku(budi)
        self.assertEqual([p.id_pelanggan for p in self.ctrl.daftar_pelanggan()],
                         ["P1"])
        with self.assertRaises(AksesDitolakError):
            self.ctrl.cari_pelanggan("P2")
        with self.assertRaises(AksesDitolakError):
            self.ctrl.edit_pelanggan("P2", nama="Diubah")

    def test_admin_bisa_akses_data_semua(self):
        self._daftar("P1", "1234567890123456", "budi")
        self._daftar("P2", "9999999999999999", "siti")
        admin = self.ctrl.login("admin", "admin123")
        self.ctrl.set_pelaku(admin)
        self.assertEqual(len(self.ctrl.daftar_pelanggan()), 2)
        self.assertEqual(self.ctrl.cari_pelanggan("P2").nama, "Budi")


if __name__ == "__main__":
    unittest.main()
