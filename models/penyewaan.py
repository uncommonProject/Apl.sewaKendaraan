"""Class Penyewaan (Anggota C)."""

from datetime import date, datetime, time, timedelta

from models.pembayaran import Pembayaran
from models.pelanggan import Pelanggan
from models.pengecualian import (
    KendaraanTidakTersediaError,  # noqa: F401 - kompatibilitas import lama
    PelangganTidakTerdaftarError,
    RentalError,
    SIMTidakSesuaiError,
    TanggalKembaliTidakValidError,
)


class Penyewaan:
    """Satu transaksi sewa antara Pelanggan dan Kendaraan."""

    STATUS_AKTIF = "aktif"
    STATUS_SELESAI = "selesai"
    STATUS_MENUNGGU = "menunggu"
    STATUS_DITOLAK = "ditolak"
    FORMAT_WAKTU = "%Y-%m-%d %H:%M"
    FORMAT_TANGGAL = "%Y-%m-%d"
    SIM_PER_JENIS = {"Mobil": Pelanggan.SIM_MOBIL, "Motor": Pelanggan.SIM_MOTOR}

    def __init__(self, kendaraan, pelanggan, hari, tanggal_mulai=None,
                 tanggal_kembali=None, status=None, keterlambatan=0, denda=0,
                 pembayaran=None, pembayaran_denda=None, biaya_sewa=None):
        if isinstance(hari, bool) or not isinstance(hari, int) or hari <= 0:
            raise ValueError("Durasi sewa harus bilangan bulat lebih dari 0.")
        self._kendaraan = kendaraan
        self._pelanggan = pelanggan
        self._hari = hari
        self._status = status or self.STATUS_AKTIF
        self._tanggal_mulai = tanggal_mulai or self._waktu_sekarang()
        self._tanggal_kembali = tanggal_kembali
        self._keterlambatan = keterlambatan
        self._denda = denda
        self._pembayaran = pembayaran
        self._pembayaran_denda = pembayaran_denda
        # Simpan harga saat transaksi dibuat agar riwayat tidak berubah
        # ketika admin mengubah tarif kendaraan di kemudian hari.
        self._biaya_sewa = (round(float(biaya_sewa), 2)
                            if biaya_sewa is not None
                            else kendaraan.hitung_biaya(hari))

    @classmethod
    def _parse_tanggal(cls, nilai):
        """Menerima datetime, date, atau teks YYYY-MM-DD / YYYY-MM-DD HH:MM."""
        if isinstance(nilai, datetime):
            return nilai
        if isinstance(nilai, date):
            return datetime.combine(nilai, time.min)
        teks = str(nilai).strip() if nilai is not None else ""
        for format_tanggal in (cls.FORMAT_WAKTU, cls.FORMAT_TANGGAL):
            try:
                return datetime.strptime(teks, format_tanggal)
            except ValueError:
                continue
        raise ValueError(f"Format tanggal tidak dikenal: {nilai!r}.")

    @classmethod
    def _format_tanggal(cls, nilai):
        return cls._parse_tanggal(nilai).strftime(cls.FORMAT_WAKTU)

    @classmethod
    def _waktu_sekarang(cls):
        return datetime.now().strftime(cls.FORMAT_WAKTU)

    @property
    def kendaraan(self):
        return self._kendaraan

    @property
    def pelanggan(self):
        return self._pelanggan

    @property
    def hari(self):
        return self._hari

    @property
    def status(self):
        return self._status

    @property
    def tanggal_mulai(self):
        return self._tanggal_mulai

    @property
    def tanggal_kembali(self):
        return self._tanggal_kembali

    @property
    def jatuh_tempo(self):
        """Tanggal mulai ditambah lama sewa."""
        mulai = self._parse_tanggal(self._tanggal_mulai).date()
        return (mulai + timedelta(days=self._hari)).isoformat()

    @property
    def keterlambatan(self):
        return self._keterlambatan

    @property
    def denda(self):
        return self._denda

    @property
    def biaya_sewa(self):
        """Harga sewa yang dikunci saat transaksi dibuat."""
        return self._biaya_sewa

    @property
    def pembayaran(self):
        """Pembayaran biaya sewa (bisa None pada data lama)."""
        return self._pembayaran

    @property
    def pembayaran_denda(self):
        """Pembayaran denda saat pengembalian (None jika tidak telat)."""
        return self._pembayaran_denda

    @property
    def selesai(self):
        """Kompatibilitas dengan kode lama: True jika status selesai."""
        return self._status == self.STATUS_SELESAI

    def hitung_keterlambatan(self, tanggal_kembali=None):
        """Hitung hari telat (0 jika tepat waktu atau lebih awal dari tempo)."""
        tanggal = tanggal_kembali or self._waktu_sekarang()
        kembali = self._parse_tanggal(tanggal).date()
        mulai = self._parse_tanggal(self._tanggal_mulai).date()
        if kembali < mulai:
            raise TanggalKembaliTidakValidError(
                "Tanggal kembali tidak boleh sebelum tanggal mulai sewa.")
        tempo = self._parse_tanggal(self.jatuh_tempo).date()
        return max(0, (kembali - tempo).days)

    def hitung_denda_untuk(self, tanggal_kembali=None):
        """Denda yang akan dibayar jika dikembalikan pada tanggal tersebut."""
        return self._kendaraan.hitung_denda(
            self.hitung_keterlambatan(tanggal_kembali))

    def total_biaya(self):
        # Memakai harga yang dikunci agar riwayat tidak berubah saat tarif diubah.
        return self._biaya_sewa

    def total_pendapatan(self):
        """Biaya sewa ditambah denda keterlambatan."""
        return round(self.total_biaya() + self._denda, 2)

    def proses(self):
        """Memproses sewa: cek pelanggan, sewa kendaraan, catat riwayat."""
        if not self._pelanggan.terdaftar:
            raise PelangganTidakTerdaftarError(
                f"Pelanggan {self._pelanggan.id_pelanggan} belum terdaftar.")
        sim_diperlukan = self.SIM_PER_JENIS.get(self._kendaraan.jenis())
        if (self._pelanggan.sim and sim_diperlukan
                and self._pelanggan.sim != sim_diperlukan):
            raise SIMTidakSesuaiError(
                f"SIM {self._pelanggan.sim} tidak sesuai untuk "
                f"{self._kendaraan.jenis()} (harus {sim_diperlukan}).")
        self._kendaraan.sewakan()
        self._pelanggan.tambah_riwayat(self)

    def selesaikan(self, tanggal_kembali=None):
        """Menyelesaikan transaksi saat kendaraan dikembalikan."""
        if self._status == self.STATUS_SELESAI:
            raise RentalError("Transaksi ini sudah selesai.")
        tanggal = tanggal_kembali or self._waktu_sekarang()
        telat = self.hitung_keterlambatan(tanggal)
        self._kendaraan.kembalikan()
        self._tanggal_kembali = self._format_tanggal(tanggal)
        self._keterlambatan = telat
        self._denda = self._kendaraan.hitung_denda(telat)
        # Denda dibayar penuh saat pengembalian, memakai metode yang sama.
        if self._denda > 0:
            metode = (self._pembayaran.metode if self._pembayaran
                      else Pembayaran.METODE_TUNAI)
            self._pembayaran_denda = Pembayaran(metode, self._denda, self._denda)
            self._pembayaran_denda.proses()
        self._status = self.STATUS_SELESAI

    def setujui(self, tanggal_mulai=None):
        """Setujui pengajuan sewa: ubah status menjadi aktif.

        Tanggal mulai memakai tanggal yang dipilih pelanggan saat mengajukan;
        parameter tanggal_mulai hanya dipakai bila admin ingin mengubahnya.
        """
        if self._status != self.STATUS_MENUNGGU:
            raise RentalError("Transaksi ini bukan pengajuan sewa.")
        if tanggal_mulai is not None:
            self._tanggal_mulai = (
                tanggal_mulai if isinstance(tanggal_mulai, str)
                else self._format_tanggal(tanggal_mulai))
        self._kendaraan.sewakan()
        if self not in self._pelanggan.get_riwayat():
            self._pelanggan.tambah_riwayat(self)
        self._status = self.STATUS_AKTIF
        self._keterlambatan = 0
        self._denda = 0

    def tolak(self):
        """Tolak pengajuan sewa."""
        if self._status != self.STATUS_MENUNGGU:
            raise RentalError("Transaksi ini bukan pengajuan sewa.")
        self._status = self.STATUS_DITOLAK

    def ubah_jadwal(self, tanggal_mulai, hari):
        """Ubah tanggal mulai dan durasi pada pengajuan atau transaksi aktif."""
        if self._status not in (self.STATUS_MENUNGGU, self.STATUS_AKTIF):
            raise RentalError("Hanya pengajuan atau transaksi aktif yang bisa diubah.")
        if isinstance(hari, bool) or not isinstance(hari, int) or hari <= 0:
            raise ValueError("Durasi sewa harus bilangan bulat lebih dari 0.")
        self._tanggal_mulai = (
            self._format_tanggal(tanggal_mulai) if not isinstance(tanggal_mulai, str)
            else self._format_tanggal(tanggal_mulai))
        self._hari = hari
        self._biaya_sewa = self._kendaraan.hitung_biaya(hari)

    def __str__(self):
        return (f"{self._pelanggan.nama} menyewa {self._kendaraan.merk} "
                f"({self._kendaraan.plat}) selama {self._hari} hari "
                f"[{self._status}]")

    def __repr__(self):
        return (f"Penyewaan(kendaraan={self._kendaraan!r}, "
                f"pelanggan={self._pelanggan!r}, hari={self._hari!r}, "
                f"status={self._status!r}, denda={self._denda!r})")
