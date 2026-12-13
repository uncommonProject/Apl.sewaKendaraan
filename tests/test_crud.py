import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from controllers.rental_controller import RentalController
from models.pengecualian import AksesDitolakError


class TestCrudKendaraanPelanggan(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.path = Path(self._folder.name) / "data.json"
        self._env_lama = os.environ.get("RENTAL_ADMIN_PASSWORD")
        os.environ["RENTAL_ADMIN_PASSWORD"] = "admin123"
        self.ctrl = RentalController(path=str(self.path))
        self.ctrl.set_pelaku(self.ctrl.login("admin", "admin123"))
        self.ctrl.registrasi_pelanggan(
            "P1", "Budi", "1234567890123456", "081234567890",
            "Jl. Merdeka 1", "A", "budi", "rahasia1", "rahasia1")
        self.ctrl.registrasi_pelanggan(
            "P2", "Siti", "9999999999999999", "081234567891",
            "Jl. Merdeka 2", "C", "siti", "rahasia1", "rahasia1")

    def tearDown(self):
        if self._env_lama is None:
            os.environ.pop("RENTAL_ADMIN_PASSWORD", None)
        else:
            os.environ["RENTAL_ADMIN_PASSWORD"] = self._env_lama
        self._folder.cleanup()

    def _sewa(self, id_p, plat="G 1234 AB", hari=2):
        kendaraan = self.ctrl.cari_kendaraan(plat)
        self.ctrl.proses_sewa(id_p, kendaraan, hari)
        return kendaraan

    def test_tambah_edit_hapus_kendaraan_tanpa_riwayat(self):
        k = self.ctrl.tambah_kendaraan("Motor", "G 9 ZZ", "Vario", 90000, 125)
        self.assertEqual(self.ctrl.cari_kendaraan("G 9 ZZ").merk, "Vario")
        hasil = self.ctrl.edit_kendaraan(
            "G 9 ZZ", "Motor", "G 9 ZZ", "Vario 160", 95000, 160,
            tersedia=False)
        self.assertEqual(hasil.merk, "Vario 160")
        self.assertFalse(hasil.tersedia)
        self.ctrl.edit_kendaraan(
            "G 9 ZZ", "Motor", "G 9 ZZ", "Vario 160", 95000, 160,
            tersedia=True)
        self.ctrl.hapus_kendaraan("G 9 ZZ")
        with self.assertRaises(ValueError):
            self.ctrl.cari_kendaraan("G 9 ZZ")

    def test_kendaraan_riwayat_tidak_bisa_dihapus_atau_ganti_plat(self):
        mobil = self._sewa("P1")
        self.ctrl.kembalikan(mobil)
        with self.assertRaises(ValueError):
            self.ctrl.hapus_kendaraan(mobil.plat)
        with self.assertRaises(ValueError):
            self.ctrl.edit_kendaraan(
                mobil.plat, "Mobil", "G 7777 XX", mobil.merk,
                mobil.tarif_per_hari, mobil.kapasitas)

    def test_kendaraan_sedang_disewa_tidak_bisa_dihapus(self):
        mobil = self._sewa("P1")
        with self.assertRaises(ValueError):
            self.ctrl.hapus_kendaraan(mobil.plat)
        with self.assertRaises(ValueError):
            self.ctrl.edit_kendaraan(
                mobil.plat, "Mobil", mobil.plat, mobil.merk,
                mobil.tarif_per_hari, mobil.kapasitas, tersedia=True)

    def test_edit_tarif_tidak_mengubah_riwayat(self):
        mobil = self._sewa("P1", hari=2)
        transaksi = self.ctrl.riwayat_transaksi()[0]
        total_awal = transaksi.total_biaya()
        self.ctrl.edit_kendaraan(
            mobil.plat, "Mobil", mobil.plat, mobil.merk,
            999000, mobil.kapasitas)
        self.assertEqual(transaksi.total_biaya(), total_awal)
        ctrl2 = RentalController(path=str(self.path))
        self.assertEqual(ctrl2.riwayat_transaksi()[0].total_biaya(), total_awal)

    def test_edit_pelanggan_dan_hapus_tanpa_riwayat(self):
        hasil = self.ctrl.edit_pelanggan(
            "P1", nama="Budi Santoso", nik="1111222233334444",
            no_hp="081234567899", alamat="Jl. Baru 1", sim="C", aktif=True)
        self.assertEqual(hasil.nama, "Budi Santoso")
        self.assertEqual(hasil.sim, "C")
        aksi, _ = self.ctrl.hapus_pelanggan("P2")
        self.assertEqual(aksi, "hapus")
        with self.assertRaises(Exception):
            self.ctrl.cari_pelanggan("P2")

    def test_pelanggan_beriwayat_dinonaktifkan_bukan_dihapus(self):
        mobil = self._sewa("P1")
        self.ctrl.kembalikan(mobil)
        aksi, pesan = self.ctrl.hapus_pelanggan("P1")
        self.assertEqual(aksi, "nonaktif")
        self.assertIn("dinonaktifkan", pesan)
        pelanggan = self.ctrl.cari_pelanggan("P1")
        self.assertFalse(pelanggan.aktif)
        self.assertEqual(len(self.ctrl.riwayat_pelanggan("P1")), 1)

    def test_pelanggan_transaksi_aktif_tidak_bisa_dihapus(self):
        self._sewa("P1")
        with self.assertRaises(ValueError):
            self.ctrl.hapus_pelanggan("P1")

    def test_pelanggan_dinonaktifkan_tidak_bisa_login(self):
        mobil = self._sewa("P1")
        self.ctrl.kembalikan(mobil)
        self.ctrl.hapus_pelanggan("P1")
        with self.assertRaises(Exception):
            self.ctrl.login("budi", "rahasia1")

    def test_nik_ganda_ditolak_saat_edit(self):
        with self.assertRaises(ValueError):
            self.ctrl.edit_pelanggan("P1", nik="9999999999999999")

    def test_pelanggan_tidak_bisa_edit_profil_orang_lain(self):
        budi = self.ctrl.login("budi", "rahasia1")
        self.ctrl.set_pelaku(budi)
        with self.assertRaises(AksesDitolakError):
            self.ctrl.edit_pelanggan("P2", nama="Diubah")
        with self.assertRaises(AksesDitolakError):
            self.ctrl.riwayat_pelanggan("P2")

    def test_pengajuan_dan_persetujuan(self):
        budi = self.ctrl.login("budi", "rahasia1")
        self.ctrl.set_pelaku(budi)
        kendaraan = self.ctrl.cari_kendaraan("G 1111 EF")
        mulai = date.today() + timedelta(days=1)
        kembali = mulai + timedelta(days=2)
        transaksi = self.ctrl.ajukan_pengajuan_pelanggan(
            kendaraan, mulai, kembali, metode_bayar="Tunai",
            jumlah_bayar=kendaraan.hitung_biaya(2))
        self.assertEqual(transaksi.status, "menunggu")
        with self.assertRaises(Exception):
            self.ctrl.ajukan_pengajuan_pelanggan(
                kendaraan, mulai, kembali,
                jumlah_bayar=kendaraan.hitung_biaya(2))
        self.ctrl.set_pelaku(self.ctrl.login("admin", "admin123"))
        self.ctrl.setujui_pengajuan(transaksi)
        self.assertEqual(transaksi.status, "aktif")
        self.assertFalse(kendaraan.tersedia)
        self.assertEqual(transaksi.pembayaran.status, "Lunas")

    def test_pelanggan_tidak_bisa_setujui(self):
        budi = self.ctrl.login("budi", "rahasia1")
        self.ctrl.set_pelaku(budi)
        kendaraan = self.ctrl.cari_kendaraan("G 1111 EF")
        mulai = date.today() + timedelta(days=1)
        transaksi = self.ctrl.ajukan_pengajuan_pelanggan(
            kendaraan, mulai, mulai + timedelta(days=1),
            jumlah_bayar=kendaraan.hitung_biaya(1))
        with self.assertRaises(AksesDitolakError):
            self.ctrl.setujui_pengajuan(transaksi)


class TestPenyimpananAman(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.path = Path(self._folder.name) / "data.json"
        self._env_lama = os.environ.get("RENTAL_ADMIN_PASSWORD")
        os.environ["RENTAL_ADMIN_PASSWORD"] = "admin123"

    def tearDown(self):
        if self._env_lama is None:
            os.environ.pop("RENTAL_ADMIN_PASSWORD", None)
        else:
            os.environ["RENTAL_ADMIN_PASSWORD"] = self._env_lama
        self._folder.cleanup()

    def test_data_dan_akun_tersimpan_setelah_reload(self):
        ctrl = RentalController(path=str(self.path))
        ctrl.registrasi_pelanggan(
            "P1", "Budi", "1234567890123456", "081234567890",
            "Jl. X", "A", "budi", "rahasia1", "rahasia1")
        ctrl.set_pelaku(ctrl.login("admin", "admin123"))
        kendaraan = ctrl.cari_kendaraan("G 1234 AB")
        ctrl.proses_sewa("P1", kendaraan, 1)

        ctrl2 = RentalController(path=str(self.path))
        self.assertEqual(ctrl2.login("budi", "rahasia1").username, "budi")
        self.assertEqual(len(ctrl2.daftar_pelanggan()), 1)
        self.assertEqual(len(ctrl2.riwayat_transaksi()), 1)
        self.assertFalse(ctrl2.cari_kendaraan("G 1234 AB").tersedia)

    def test_file_rusak_tidak_ditimpa(self):
        rusak = "{ rusak"
        self.path.write_text(rusak, encoding="utf-8")
        ctrl = RentalController(path=str(self.path))
        self.assertEqual(len(ctrl.daftar_kendaraan()), 4)
        self.assertIsNotNone(ctrl.error_terakhir)
        self.assertEqual(self.path.read_text(encoding="utf-8"), rusak)

    def test_backup_dibuat_saat_menyimpan(self):
        ctrl = RentalController(path=str(self.path))
        ctrl.set_pelaku(ctrl.login("admin", "admin123"))
        ctrl.tambah_kendaraan("Motor", "G 9 ZZ", "Vario", 90000, 125)
        self.assertTrue(self.path.exists())
        self.assertTrue(self.path.with_suffix(".json.bak").exists())
        folder = self.path.parent / "backups"
        self.assertTrue(folder.exists())
        self.assertTrue(list(folder.glob("data_*.json")))

    def test_migrasi_data_lama(self):
        lama = {
            "kendaraan": [{"jenis": "Mobil", "plat": "G 1 A",
                           "merk": "Avanza", "tarif": 300000,
                           "tambahan": 7, "tersedia": True}],
            "pelanggan": [{"id_pelanggan": "LAMA", "nama": "Pak Lama"}],
            "transaksi": [],
        }
        self.path.write_text(json.dumps(lama), encoding="utf-8")
        ctrl = RentalController(path=str(self.path))
        self.assertEqual(len(ctrl.daftar_kendaraan()), 1)
        self.assertTrue(ctrl.cari_pelanggan("LAMA").aktif)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["versi"], 2)
        self.assertIn("pengguna", data)
        self.assertTrue(any(u["peran"] == "admin" for u in data["pengguna"]))

    def test_migrasi_mempertahankan_biaya_sewa_lama(self):
        lama = {
            "kendaraan": [{"jenis": "Mobil", "plat": "G 1 A",
                           "merk": "Avanza", "tarif": 300000,
                           "tambahan": 7, "tersedia": True}],
            "pelanggan": [{"id_pelanggan": "LAMA", "nama": "Pak Lama"}],
            "transaksi": [{
                "plat": "G 1 A", "id_pelanggan": "LAMA", "hari": 2,
                "status": "selesai",
                "tanggal_mulai": "2025-01-01 08:00",
                "tanggal_kembali": "2025-01-03 08:00",
                "keterlambatan": 0, "denda": 0,
                "pembayaran": {"metode": "Tunai", "jumlah": 123000,
                               "tagihan": 123000, "status": "Lunas"},
            }],
        }
        self.path.write_text(json.dumps(lama), encoding="utf-8")
        ctrl = RentalController(path=str(self.path))
        transaksi = ctrl.riwayat_transaksi()[0]
        self.assertEqual(transaksi.total_biaya(), 123000)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["transaksi"][0]["biaya_sewa"], 123000)


if __name__ == "__main__":
    unittest.main()
