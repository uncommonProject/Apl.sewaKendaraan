"""Class Pelanggan (Anggota B)."""

import re

from models.pengecualian import PelangganTidakTerdaftarError  # noqa: F401


class Pelanggan:
    """Data pelanggan dan riwayat sewanya.

    Registry pelanggan disimpan di RentalController, bukan di class ini.
    Model hanya menyimpan penanda apakah pelanggan sudah didaftarkan.
    Identity boleh kosong hanya untuk data lama yang belum memilikinya.
    """

    SIM_MOBIL = "A"
    SIM_MOTOR = "C"

    def __init__(self, id_pelanggan, nama, nik=None, no_hp=None, alamat=None, sim=None):
        if (id_pelanggan is None or nama is None
                or not str(id_pelanggan).strip() or not str(nama).strip()):
            raise ValueError("ID dan nama pelanggan tidak boleh kosong.")
        self._id_pelanggan = str(id_pelanggan).strip()
        self._nama = str(nama).strip()
        self._nik = self._validasi_nik(nik) if nik is not None else ""
        self._no_hp = self._validasi_no_hp(no_hp) if no_hp is not None else ""
        self._alamat = self._validasi_alamat(alamat) if alamat is not None else ""
        self._sim = self._validasi_sim(sim) if sim not in (None, "") else None
        self._terdaftar = False
        self._aktif = True
        self._riwayat = []

    @staticmethod
    def _validasi_nik(nilai):
        teks = str(nilai or "").strip()
        if not re.fullmatch(r"\d{16}", teks):
            raise ValueError("NIK harus tepat 16 digit angka.")
        return teks

    @staticmethod
    def _validasi_no_hp(nilai):
        teks = str(nilai or "").strip().replace(" ", "").replace("-", "")
        if teks.startswith("+62"):
            angka = teks[3:]
            if not angka.isdigit() or not 10 <= len(angka) <= 13:
                raise ValueError("Nomor HP +62 harus berisi 10-13 digit angka.")
        elif not teks.isdigit() or not teks.startswith("0") or not 10 <= len(teks) <= 13:
            raise ValueError("Nomor HP harus diawali 0 atau +62 dan berisi 10-13 digit.")
        return teks

    @staticmethod
    def _validasi_alamat(nilai):
        teks = str(nilai or "").strip()
        if not teks:
            raise ValueError("Alamat tidak boleh kosong.")
        return teks

    @staticmethod
    def _validasi_sim(nilai):
        teks = str(nilai).strip().upper()
        if teks not in (Pelanggan.SIM_MOBIL, Pelanggan.SIM_MOTOR):
            raise ValueError("Jenis SIM harus A (Mobil) atau C (Motor).")
        return teks

    @property
    def id_pelanggan(self):
        return self._id_pelanggan

    @property
    def nama(self):
        return self._nama

    @property
    def nik(self):
        return self._nik

    @property
    def nik_tampil(self):
        """NIK disamarkan untuk ditampilkan di tabel."""
        return "-" if not self._nik else "*" * 12 + self._nik[-4:]

    @property
    def no_hp(self):
        return self._no_hp

    @property
    def alamat(self):
        return self._alamat

    @property
    def sim(self):
        return self._sim

    @property
    def terdaftar(self):
        return self._terdaftar

    @property
    def aktif(self):
        return self._aktif

    def tandai_terdaftar(self):
        """Dipanggil controller saat pelanggan masuk ke registry."""
        self._terdaftar = True

    def nonaktifkan(self):
        """Pelanggan dengan riwayat transaksi dinonaktifkan, bukan dihapus."""
        self._aktif = False

    def aktifkan(self):
        self._aktif = True

    def ubah_identitas(self, nama=None, nik=None, no_hp=None, alamat=None, sim=None):
        """Perbarui identitas memakai validasi yang sama seperti saat dibuat."""
        if nama is not None:
            teks = str(nama).strip()
            if not teks:
                raise ValueError("Nama pelanggan tidak boleh kosong.")
            self._nama = teks
        if nik is not None:
            self._nik = self._validasi_nik(nik)
        if no_hp is not None:
            self._no_hp = self._validasi_no_hp(no_hp)
        if alamat is not None:
            self._alamat = self._validasi_alamat(alamat)
        if sim is not None:
            self._sim = self._validasi_sim(sim) if sim not in (None, "") else None
        return self

    def tambah_riwayat(self, penyewaan):
        self._riwayat.append(penyewaan)

    def get_riwayat(self):
        return list(self._riwayat)

    def __str__(self):
        return f"{self._nama} ({self._id_pelanggan})"

    def __repr__(self):
        return (f"Pelanggan(id_pelanggan={self._id_pelanggan!r}, "
                f"nama={self._nama!r})")
