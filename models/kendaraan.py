"""Class Kendaraan beserta subclass Mobil dan Motor (Anggota A)."""

from abc import ABC, abstractmethod

from models.pengecualian import (
    KendaraanTidakDisewaError,
    KendaraanTidakTersediaError,
    TarifTidakValidError,
)


class Kendaraan(ABC):
    """Kelas dasar abstrak untuk semua kendaraan yang bisa disewa."""

    def __init__(self, plat, merk, tarif_per_hari, foto=None):
        self._plat = self._validasi_teks(plat, "Plat")
        self._merk = self._validasi_teks(merk, "Merek")
        self._tersedia = True
        self.tarif_per_hari = tarif_per_hari  # lewat setter agar divalidasi
        self._foto = foto

    @staticmethod
    def _validasi_teks(nilai, nama):
        """Membersihkan teks dan menolak nilai kosong."""
        if nilai is None or not str(nilai).strip():
            raise ValueError(f"{nama} tidak boleh kosong.")
        return str(nilai).strip()

    @property
    def plat(self):
        return self._plat

    @property
    def merk(self):
        return self._merk

    @property
    def tarif_per_hari(self):
        return self._tarif_per_hari

    @tarif_per_hari.setter
    def tarif_per_hari(self, nilai):
        if isinstance(nilai, bool) or not isinstance(nilai, (int, float)) or nilai <= 0:
            raise TarifTidakValidError("Tarif per hari harus berupa angka lebih dari 0.")
        self._tarif_per_hari = nilai

    @property
    def tersedia(self):
        """Status hanya bisa dibaca; perubahan lewat sewakan()/kembalikan()."""
        return self._tersedia

    @property
    def foto(self):
        return self._foto

    def ubah_identitas(self, plat=None, merk=None):
        """Mengubah plat/merek dengan validasi yang sama seperti konstruktor."""
        if plat is not None:
            self._plat = self._validasi_teks(plat, "Plat")
        if merk is not None:
            self._merk = self._validasi_teks(merk, "Merek")

    def ubah_foto(self, foto):
        self._foto = foto

    def sewakan(self):
        """Tandai kendaraan sedang disewa."""
        if not self._tersedia:
            raise KendaraanTidakTersediaError(
                f"{self._merk} ({self._plat}) sedang disewa.")
        self._tersedia = False

    def kembalikan(self):
        """Tandai kendaraan sudah dikembalikan."""
        if self._tersedia:
            raise KendaraanTidakDisewaError(
                f"{self._merk} ({self._plat}) tidak sedang disewa.")
        self._tersedia = True

    @abstractmethod
    def jenis(self):
        """Nama jenis kendaraan (diimplementasikan subclass)."""
        return "Kendaraan"

    @abstractmethod
    def hitung_biaya(self, hari):
        """Biaya dasar: tarif x hari. Di-override oleh subclass."""
        return self._tarif_per_hari * hari

    def hitung_denda(self, hari_telat):
        """Denda keterlambatan; default 0, di-override oleh subclass."""
        return 0

    def __str__(self):
        status = "Tersedia" if self._tersedia else "Disewa"
        return (f"[{self.jenis()}] {self._merk} ({self._plat}) - "
                f"Rp{self._tarif_per_hari:,.0f}/hari - {status}")

    def __repr__(self):
        return (f"{type(self).__name__}(plat={self._plat!r}, merk={self._merk!r}, "
                f"tarif_per_hari={self._tarif_per_hari!r})")

    def info(self):
        return str(self)


class Mobil(Kendaraan):
    """Mobil: biaya sewa ditambah asuransi tetap 5%."""

    TARIF_ASURANSI = 1.05
    DENDA_MOBIL = 1.5  # 150% tarif per hari untuk setiap hari telat

    def __init__(self, plat, merk, tarif_per_hari, kapasitas, foto=None):
        super().__init__(plat, merk, tarif_per_hari, foto=foto)
        self.kapasitas = kapasitas

    @property
    def kapasitas(self):
        return self._kapasitas

    @kapasitas.setter
    def kapasitas(self, nilai):
        if isinstance(nilai, bool) or not isinstance(nilai, int) or nilai <= 0:
            raise ValueError("Kapasitas harus bilangan bulat lebih dari 0.")
        self._kapasitas = nilai

    def jenis(self):
        return "Mobil"

    def hitung_biaya(self, hari):
        return round(super().hitung_biaya(hari) * self.TARIF_ASURANSI, 2)

    def hitung_denda(self, hari_telat):
        denda = self._tarif_per_hari * self.DENDA_MOBIL * max(0, hari_telat)
        return round(denda, 2)


class Motor(Kendaraan):
    """Motor: diskon 10% jika sewa 7 hari atau lebih."""

    DISKON_MOTOR = 0.9
    MIN_HARI_DISKON = 7
    DENDA_MOTOR = 1.0  # 100% tarif per hari untuk setiap hari telat

    def __init__(self, plat, merk, tarif_per_hari, cc, foto=None):
        super().__init__(plat, merk, tarif_per_hari, foto=foto)
        self.cc = cc

    @property
    def cc(self):
        return self._cc

    @cc.setter
    def cc(self, nilai):
        if isinstance(nilai, bool) or not isinstance(nilai, int) or nilai <= 0:
            raise ValueError("CC harus bilangan bulat lebih dari 0.")
        self._cc = nilai

    def jenis(self):
        return "Motor"

    def hitung_biaya(self, hari):
        biaya = super().hitung_biaya(hari)
        if hari >= self.MIN_HARI_DISKON:
            biaya *= self.DISKON_MOTOR
        return round(biaya, 2)

    def hitung_denda(self, hari_telat):
        denda = self._tarif_per_hari * self.DENDA_MOTOR * max(0, hari_telat)
        return round(denda, 2)
