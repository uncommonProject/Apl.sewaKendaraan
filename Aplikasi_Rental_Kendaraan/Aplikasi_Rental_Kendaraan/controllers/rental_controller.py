"""Controller: menghubungkan tampilan (views) dengan class model."""

from database import penyimpanan
from database.seed import data_awal
from models.kendaraan import Mobil, Motor, TarifTidakValidError
from models.laporan import Laporan, DataLaporanKosongError
from models.pembayaran import Pembayaran
from models.pelanggan import Pelanggan, PelangganTidakTerdaftarError
from models.pengecualian import KendaraanTidakDisewaError, RentalError
from models.penyewaan import Penyewaan, KendaraanTidakTersediaError

# Semua kesalahan yang boleh ditampilkan ke pengguna sebagai pesan
KESALAHAN = (RentalError, ValueError)

JENIS_KENDARAAN = {"Mobil": Mobil, "Motor": Motor}


class RentalController:
    """Mengelola kendaraan, pelanggan, penyewaan, dan laporan."""

    def __init__(self, path=None):
        """Path file JSON; None berarti data hanya disimpan di memori."""
        self._path = path
        self._kendaraan = data_awal()
        self._laporan = Laporan()
        self._pelanggan = {}  # registry milik controller ini, bukan class global
        if path:
            self._muat_data()

    # --- kendaraan ---
    def daftar_kendaraan(self):
        return list(self._kendaraan)

    def kendaraan_disewa(self):
        return [k for k in self._kendaraan if not k.tersedia]

    def tambah_kendaraan(self, jenis, plat, merk, tarif, tambahan):
        kelas = JENIS_KENDARAAN.get(jenis)
        if kelas is None:
            raise ValueError("Jenis kendaraan tidak dikenal.")
        # Validasi plat, merek, kapasitas, dan cc dilakukan di model.
        kendaraan = kelas(plat, merk, tarif, tambahan)
        if any(k.plat.lower() == kendaraan.plat.lower() for k in self._kendaraan):
            raise ValueError(f"Plat {kendaraan.plat} sudah terdaftar.")
        self._kendaraan.append(kendaraan)
        self._simpan()
        return kendaraan

    def kembalikan(self, kendaraan, tanggal_kembali=None):
        transaksi = self.cari_transaksi_aktif(kendaraan)
        if transaksi is None:
            raise KendaraanTidakDisewaError(
                f"{kendaraan.merk} ({kendaraan.plat}) tidak sedang disewa.")
        transaksi.selesaikan(tanggal_kembali)
        self._simpan()
        return self._laporan.cetak_struk_pengembalian(transaksi)

    def cari_transaksi_aktif(self, kendaraan):
        return self._laporan.cari_transaksi_aktif(kendaraan)

    # --- pelanggan ---
    def daftarkan_pelanggan(self, id_pelanggan, nama, nik=None, no_hp=None,
                            alamat=None, sim=None):
        pelanggan = Pelanggan(id_pelanggan, nama, nik, no_hp, alamat, sim)
        if pelanggan.id_pelanggan in self._pelanggan:
            raise ValueError(f"ID {pelanggan.id_pelanggan} sudah terdaftar.")
        pelanggan.tandai_terdaftar()
        self._pelanggan[pelanggan.id_pelanggan] = pelanggan
        self._simpan()
        return pelanggan

    def cari_pelanggan(self, id_pelanggan):
        """Mengambil pelanggan dari registry controller ini."""
        kunci = str(id_pelanggan).strip() if id_pelanggan is not None else ""
        try:
            return self._pelanggan[kunci]
        except KeyError:
            raise PelangganTidakTerdaftarError(
                f"Pelanggan dengan ID {id_pelanggan} belum terdaftar.")

    def daftar_pelanggan(self):
        return list(self._pelanggan.values())

    # --- penyewaan ---
    def proses_sewa(self, id_pelanggan, kendaraan, hari, metode_bayar=None,
                    jumlah_bayar=None):
        """Memproses sewa dan mengembalikan teks struk.

        Jumlah bayar kosong dianggap pas dengan tagihan (kode lama tetap jalan).
        """
        pelanggan = self.cari_pelanggan(id_pelanggan)
        tagihan = kendaraan.hitung_biaya(hari)
        metode = metode_bayar or Pembayaran.METODE_TUNAI
        bayar = tagihan if jumlah_bayar is None else jumlah_bayar
        pembayaran = Pembayaran(metode, bayar, tagihan).proses()
        transaksi = Penyewaan(kendaraan, pelanggan, hari, pembayaran=pembayaran)
        transaksi.proses()
        self._laporan.tambah(transaksi)
        self._simpan()
        return self._laporan.cetak_struk(transaksi)

    # --- laporan ---
    def ringkasan_laporan(self):
        return {"jumlah": self._laporan.jumlah_transaksi(),
                "total": self._laporan.total_pendapatan(),
                "rekap": self._laporan.rekap_per_jenis()}

    def riwayat_transaksi(self):
        return self._laporan.semua()

    def statistik(self):
        return {"kendaraan": len(self._kendaraan),
                "tersedia": sum(1 for k in self._kendaraan if k.tersedia),
                "pelanggan": len(self._pelanggan),
                "transaksi": self._laporan.jumlah_transaksi()}

    # --- penyimpanan ---
    def _data_penyimpanan(self):
        return {
            "kendaraan": [penyimpanan.kendaraan_ke_dict(k) for k in self._kendaraan],
            "pelanggan": [penyimpanan.pelanggan_ke_dict(p)
                          for p in self._pelanggan.values()],
            "transaksi": [penyimpanan.penyewaan_ke_dict(p)
                          for p in self._laporan.semua()],
        }

    def _simpan(self):
        if self._path:
            penyimpanan.simpan(self._path, self._data_penyimpanan())

    def _cari_kendaraan_plat(self, plat):
        for kendaraan in self._kendaraan:
            if kendaraan.plat == plat:
                return kendaraan
        raise ValueError(f"Kendaraan dengan plat {plat} tidak ditemukan.")

    def _muat_data(self):
        """Muat data lama; jika rusak, pakai data awal."""
        data = penyimpanan.muat(self._path)
        if data is None:
            return
        try:
            self._kendaraan = [penyimpanan.kendaraan_dari_dict(d)
                               for d in data["kendaraan"]]
            for d in data["pelanggan"]:
                pelanggan = penyimpanan.pelanggan_dari_dict(d)
                pelanggan.tandai_terdaftar()
                self._pelanggan[pelanggan.id_pelanggan] = pelanggan
            for d in data["transaksi"]:
                kendaraan = self._cari_kendaraan_plat(d["plat"])
                pelanggan = self.cari_pelanggan(d["id_pelanggan"])
                transaksi = Penyewaan(
                    kendaraan, pelanggan, d["hari"],
                    tanggal_mulai=d["tanggal_mulai"],
                    tanggal_kembali=d.get("tanggal_kembali"),
                    status=d["status"],
                    keterlambatan=d.get("keterlambatan", 0),
                    denda=d.get("denda", 0),
                    pembayaran=(penyimpanan.pembayaran_dari_dict(d["pembayaran"])
                                if d.get("pembayaran") else None),
                    pembayaran_denda=(
                        penyimpanan.pembayaran_dari_dict(d["pembayaran_denda"])
                        if d.get("pembayaran_denda") else None))
                self._laporan.tambah(transaksi)
                pelanggan.tambah_riwayat(transaksi)
        except (KeyError, TypeError, ValueError, IndexError,
                PelangganTidakTerdaftarError, TarifTidakValidError):
            self._kendaraan = data_awal()
            self._pelanggan = {}
            self._laporan = Laporan()
