"""RentalGo - Sistem Rental Kendaraan (satu file, tanpa install apa pun).

Cukup buka file ini di VS Code, lalu tekan Run (▶) atau jalankan:
    python rental_app_v3.py

Hanya memakai library bawaan Python (tkinter), jadi tidak perlu pip install.
Bagian 1: logika bisnis (OOP). Bagian 2: tampilan GUI.
Semua nilai uang dalam Rupiah (bilangan bulat, tanpa desimal).
Data (kendaraan, pelanggan, transaksi) disimpan otomatis ke rentalgo_data.json di folder yang sama
dengan file ini, dan dimuat lagi saat aplikasi dibuka. Hapus file itu untuk mulai dari awal.
"""
import csv
import json
import math
import os
import tkinter as tk
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk

# =====================================================================
# BAGIAN 1 - LOGIKA BISNIS (encapsulation, inheritance, polymorphism,
# custom exception, collection)
# =====================================================================

# ---------- Custom Exception ----------
class RentalError(Exception):
    """Basis semua error aplikasi rental."""


class InputTidakValidError(RentalError):
    pass


class DataTidakDitemukanError(RentalError):
    pass


class KendaraanTidakTersediaError(RentalError):
    pass


class SyaratSewaError(RentalError):
    """Syarat sewa tidak terpenuhi (mis. tanpa SIM, atau motor dengan supir)."""


class SewaSudahSelesaiError(RentalError):
    """Sewa sudah selesai/batal sehingga tidak bisa diubah lagi."""


class DataRusakError(RentalError):
    """File data tersimpan tidak bisa dibaca (rusak atau formatnya salah)."""


class PembayaranError(RentalError):
    """Pembayaran gagal (mis. uang tunai kurang, atau metode/penyedia tidak valid)."""


# ---------- Rupiah ----------
def rupiah(n):
    """Format Rupiah Indonesia: 1234567 -> 'Rp 1.234.567'."""
    n = int(n)
    return ("-Rp " if n < 0 else "Rp ") + f"{abs(n):,}".replace(",", ".")


def parse_rupiah(teks):
    """Ubah input pengguna ('Rp 1.500.000', '1500000', '1.500.000,00') menjadi int Rupiah."""
    t = str(teks).strip().lower().replace("rp", "").replace(" ", "")
    if "," in t:  # koma = pemisah desimal gaya Indonesia (mis. ",00"), sen diabaikan
        t, _, sen = t.partition(",")
        if not sen.isdigit():
            raise InputTidakValidError("Nominal harus berupa angka Rupiah, mis. 1.500.000.")
    t = t.replace(".", "")
    if not t.isdigit():
        raise InputTidakValidError("Nominal harus berupa angka Rupiah, mis. 1.500.000.")
    return int(t)


# ---------- Metode pembayaran (inheritance + polymorphism) ----------
class MetodePembayaran(ABC):
    """Basis metode pembayaran. Subclass menentukan biaya admin dan aturan bayarnya."""
    PENYEDIA = ()          # pilihan bank / dompet digital, kosong jika tidak ada

    def __init__(self, penyedia=""):
        if self.PENYEDIA and penyedia not in self.PENYEDIA:
            raise PembayaranError(
                f"{self.nama}: pilih salah satu dari {', '.join(self.PENYEDIA)}.")
        self.penyedia = penyedia

    @property
    @abstractmethod
    def nama(self):
        ...

    @property
    def label(self):
        return f"{self.nama} ({self.penyedia})" if self.penyedia else self.nama

    @abstractmethod
    def biaya_admin(self, jumlah):
        """Biaya layanan (Rupiah, bulat ke atas) yang ditanggung penyewa."""

    def proses(self, tagihan, diterima=None):
        """Validasi pembayaran. Return kembalian (Rupiah). Non-tunai harus pas."""
        if diterima is not None and diterima != tagihan:
            raise PembayaranError(
                f"Pembayaran {self.nama} harus pas {rupiah(tagihan)}.")
        return 0


class Tunai(MetodePembayaran):
    nama = "Tunai"

    def biaya_admin(self, jumlah):
        return 0

    def proses(self, tagihan, diterima=None):
        if diterima is None:
            diterima = tagihan
        if diterima < tagihan:
            raise PembayaranError(
                f"Uang tunai kurang {rupiah(tagihan - diterima)} (tagihan {rupiah(tagihan)}).")
        return diterima - tagihan


class TransferBank(MetodePembayaran):
    nama = "Transfer Bank"
    PENYEDIA = ("BCA", "Mandiri", "BNI", "BRI", "BSI")
    BIAYA_FLAT = 2_500

    def biaya_admin(self, jumlah):
        return self.BIAYA_FLAT


class QRIS(MetodePembayaran):
    nama = "QRIS"
    PERSEN = 0.007  # 0,7%

    def biaya_admin(self, jumlah):
        return math.ceil(jumlah * self.PERSEN)


class EWallet(MetodePembayaran):
    nama = "E-Wallet"
    PENYEDIA = ("GoPay", "OVO", "DANA", "ShopeePay", "LinkAja")
    PERSEN = 0.015  # 1,5%

    def biaya_admin(self, jumlah):
        return math.ceil(jumlah * self.PERSEN)


class KartuDebitKredit(MetodePembayaran):
    nama = "Kartu Debit/Kredit"
    PENYEDIA = ("Debit", "Kredit")
    PERSEN = {"Debit": 0.01, "Kredit": 0.025}

    def biaya_admin(self, jumlah):
        return math.ceil(jumlah * self.PERSEN[self.penyedia])


METODE_TERSEDIA = {m.nama: m for m in (Tunai, TransferBank, QRIS, EWallet, KartuDebitKredit)}


def buat_metode(nama, penyedia=""):
    """Pabrik metode pembayaran dari nama yang tampil di GUI."""
    try:
        return METODE_TERSEDIA[nama](penyedia)
    except KeyError:
        raise PembayaranError(f"Metode pembayaran '{nama}' tidak dikenal.")


# ---------- Kendaraan (inheritance + polymorphism) ----------
class Kendaraan(ABC):
    def __init__(self, merk, plat, harga_per_hari):
        if not merk.strip() or not plat.strip():
            raise InputTidakValidError("Merk dan plat nomor wajib diisi.")
        self.merk = merk.strip()
        self.plat = plat.strip().upper()
        self.harga_per_hari = harga_per_hari  # lewat setter (validasi)
        self._tersedia = True

    @property
    def harga_per_hari(self):
        return self._harga_per_hari

    @harga_per_hari.setter
    def harga_per_hari(self, nilai):
        if nilai <= 0:
            raise InputTidakValidError("Harga sewa harus lebih dari 0.")
        self._harga_per_hari = nilai

    @property
    def tersedia(self):
        return self._tersedia

    def sewa(self):
        if not self._tersedia:
            raise KendaraanTidakTersediaError(f"{self.merk} ({self.plat}) sedang disewa.")
        self._tersedia = False

    def kembalikan(self):
        self._tersedia = True

    @property
    @abstractmethod
    def jenis(self):
        ...

    @property
    @abstractmethod
    def detail(self):
        ...

    @abstractmethod
    def hitung_biaya(self, hari, dengan_supir=False):
        ...

    # ----- penyimpanan -----
    def ke_dict(self):
        return {"jenis": self.jenis, "merk": self.merk, "plat": self.plat,
                "harga_per_hari": self.harga_per_hari}

    @staticmethod
    def dari_dict(d):
        if d["jenis"] == "Mobil":
            return Mobil(d["merk"], d["plat"], d["harga_per_hari"],
                         d.get("kapasitas", 4), d.get("transmisi", "Manual"))
        if d["jenis"] == "Motor":
            return Motor(d["merk"], d["plat"], d["harga_per_hari"], d.get("cc", 125))
        raise InputTidakValidError(f"Jenis kendaraan tidak dikenal: {d['jenis']}")


class Mobil(Kendaraan):
    BIAYA_SUPIR_PER_HARI = 150_000

    def __init__(self, merk, plat, harga_per_hari, kapasitas=4, transmisi="Manual"):
        super().__init__(merk, plat, harga_per_hari)
        self.kapasitas = kapasitas
        self.transmisi = transmisi

    @property
    def jenis(self):
        return "Mobil"

    @property
    def detail(self):
        return f"{self.kapasitas} kursi · {self.transmisi}"

    def ke_dict(self):
        return {**super().ke_dict(), "kapasitas": self.kapasitas, "transmisi": self.transmisi}

    def hitung_biaya(self, hari, dengan_supir=False):
        total = self.harga_per_hari * hari
        if dengan_supir:
            total += self.BIAYA_SUPIR_PER_HARI * hari
        return total


class Motor(Kendaraan):
    def __init__(self, merk, plat, harga_per_hari, cc=125):
        super().__init__(merk, plat, harga_per_hari)
        self.cc = cc

    @property
    def jenis(self):
        return "Motor"

    @property
    def detail(self):
        return f"{self.cc} cc · Helm gratis"

    def ke_dict(self):
        return {**super().ke_dict(), "cc": self.cc}

    def hitung_biaya(self, hari, dengan_supir=False):
        if dengan_supir:
            raise SyaratSewaError("Motor tidak bisa disewa dengan supir.")
        total = self.harga_per_hari * hari
        if hari >= 7:  # diskon sewa mingguan
            total *= 0.9
        return int(total)


# ---------- Pelanggan ----------
class Pelanggan:
    def __init__(self, id_pelanggan, nama, telepon, alamat="", no_identitas="", no_sim=""):
        if not nama.strip():
            raise InputTidakValidError("Nama pelanggan wajib diisi.")

        # rapikan nomor telepon: buang spasi/tanda, ubah +62 / 62 menjadi 0
        telepon = telepon.strip()
        for ch in " -.()":
            telepon = telepon.replace(ch, "")
        if telepon.startswith("+62"):
            telepon = "0" + telepon[3:]
        elif telepon.startswith("62"):
            telepon = "0" + telepon[2:]
        if not telepon.isdigit() or not (8 <= len(telepon) <= 15):
            raise InputTidakValidError("Nomor telepon harus angka, 8-15 digit.")

        # No. identitas: KTP 16 digit atau paspor (huruf + angka)
        no_identitas = no_identitas.strip().upper()
        for ch in " -.":
            no_identitas = no_identitas.replace(ch, "")
        if not no_identitas:
            raise InputTidakValidError("No. KTP / paspor wajib diisi.")
        if no_identitas.isdigit():
            if len(no_identitas) != 16:
                raise InputTidakValidError("No. KTP harus 16 digit.")
        elif (not no_identitas.isalnum() or not no_identitas[0].isalpha()
              or not any(c.isdigit() for c in no_identitas)
              or not (6 <= len(no_identitas) <= 15)):
            raise InputTidakValidError(
                "No. KTP harus 16 digit, atau nomor paspor 6-15 huruf/angka.")

        # No. SIM opsional (tidak perlu kalau sewa dengan supir)
        no_sim = no_sim.strip()
        for ch in " -.":
            no_sim = no_sim.replace(ch, "")
        if no_sim and (not no_sim.isdigit() or not (12 <= len(no_sim) <= 16)):
            raise InputTidakValidError("No. SIM harus angka 12-16 digit, atau kosongkan.")

        self.id = id_pelanggan
        self.nama = nama.strip()
        self.telepon = telepon
        self.alamat = alamat.strip()
        self.no_identitas = no_identitas
        self.no_sim = no_sim

    def ke_dict(self):
        return {"id": self.id, "nama": self.nama, "telepon": self.telepon, "alamat": self.alamat,
                "no_identitas": self.no_identitas, "no_sim": self.no_sim}

    @classmethod
    def dari_dict(cls, d):
        return cls(d["id"], d["nama"], d["telepon"], d.get("alamat", ""),
                   d["no_identitas"], d.get("no_sim", ""))


# ---------- Penyewaan (encapsulation: atribut private + property read-only) ----------
class Penyewaan:
    STATUS_AKTIF, STATUS_SELESAI, STATUS_BATAL = "aktif", "selesai", "batal"
    BATAS_HARI = 365
    DENDA_PERSEN = 0.5  # denda per hari terlambat = 50% dari tarif harian

    def __init__(self, id_sewa, pelanggan, kendaraan, hari, dengan_supir=False, tanggal=None,
                 metode=None, diterima=None):
        # semua validasi dulu; kendaraan baru ditandai disewa di langkah terakhir,
        # jadi jika ada yang gagal tidak ada perubahan yang tertinggal
        if type(hari) is not int or not 1 <= hari <= self.BATAS_HARI:
            raise InputTidakValidError(
                f"Durasi sewa harus bilangan bulat 1-{self.BATAS_HARI} hari.")
        if not dengan_supir and not pelanggan.no_sim:
            raise SyaratSewaError(
                "Sewa tanpa supir wajib punya No. SIM. Lengkapi data pelanggan atau pilih dengan supir.")
        total = kendaraan.hitung_biaya(hari, dengan_supir)  # polymorphism (Motor menolak supir)
        metode = metode or Tunai()
        biaya_admin = metode.biaya_admin(total)
        kembalian = metode.proses(total + biaya_admin, diterima)  # polymorphism (aturan bayar per metode)
        kendaraan.sewa()

        self._metode = metode
        self._biaya_admin = biaya_admin
        self._dibayar = total + biaya_admin   # lunas di muka saat sewa dibuat
        self._kembalian = kembalian

        self._id = id_sewa
        self._pelanggan = pelanggan
        self._kendaraan = kendaraan
        self._hari = hari
        self._dengan_supir = dengan_supir
        self._tarif_harian = kendaraan.harga_per_hari  # disimpan agar tidak berubah jika harga diedit
        self._tanggal = tanggal or datetime.now()
        self._tanggal_kembali = None
        self._status = self.STATUS_AKTIF
        self._total = total
        self._denda = 0

    # ----- akses baca (tidak bisa diubah dari luar) -----
    @property
    def id(self):
        return self._id

    @property
    def pelanggan(self):
        return self._pelanggan

    @property
    def kendaraan(self):
        return self._kendaraan

    @property
    def hari(self):
        return self._hari

    @property
    def dengan_supir(self):
        return self._dengan_supir

    @property
    def tanggal(self):
        return self._tanggal

    @property
    def tanggal_kembali(self):
        return self._tanggal_kembali

    @property
    def status(self):
        return self._status

    @property
    def aktif(self):
        return self._status == self.STATUS_AKTIF

    @property
    def total(self):
        """Biaya sewa sesuai durasi yang dipesan (belum termasuk denda)."""
        return self._total

    @property
    def denda(self):
        return self._denda

    @property
    def total_akhir(self):
        """Biaya sewa + denda. Sewa yang dibatalkan tidak dikenai biaya."""
        if self._status == self.STATUS_BATAL:
            return 0
        return self._total + self._denda

    @property
    def jatuh_tempo(self):
        return self._tanggal + timedelta(days=self._hari)

    # ----- pembayaran -----
    @property
    def metode(self):
        return self._metode

    @property
    def biaya_admin(self):
        """Biaya layanan metode pembayaran (dibayar penyewa, bukan pendapatan rental)."""
        return self._biaya_admin

    @property
    def dibayar(self):
        """Jumlah yang dibayar di muka saat sewa dibuat (biaya sewa + biaya admin)."""
        return self._dibayar

    @property
    def kembalian(self):
        return self._kembalian

    @property
    def refund(self):
        """Dana yang dikembalikan ke penyewa. Sewa batal = seluruh pembayaran di muka."""
        return self._dibayar if self._status == self.STATUS_BATAL else 0

    @property
    def sisa_tagihan(self):
        """Denda yang masih harus dibayar saat kendaraan dikembalikan (dibayar dengan metode
        yang sama, tanpa biaya admin tambahan)."""
        return self._denda if self._status == self.STATUS_SELESAI else 0

    @property
    def total_dibayar_penyewa(self):
        """Total uang yang akhirnya dikeluarkan penyewa (bersih dari refund)."""
        if self._status == self.STATUS_BATAL:
            return self._dibayar - self.refund
        return self._dibayar + self._denda

    @property
    def no_invoice(self):
        return f"INV-{self._tanggal:%Y%m%d}-{self._id:04d}"

    def terlambat(self, sekarang=None):
        """True jika sewa masih aktif dan sudah lewat jatuh tempo."""
        return self.aktif and (sekarang or datetime.now()) > self.jatuh_tempo

    def rincian(self):
        return {"Biaya sewa": self._total, "Denda": self._denda, "Total": self.total_akhir}

    def rincian_pembayaran(self):
        """Rincian lengkap untuk struk, semua dalam Rupiah."""
        return {
            "Biaya sewa": self._total,
            f"Biaya admin ({self._metode.label})": self._biaya_admin,
            "Dibayar di muka": self._dibayar,
            "Denda": self._denda,
            "Refund": self.refund,
            "Total dibayar penyewa": self.total_dibayar_penyewa,
        }

    # ----- aksi -----
    def selesai(self, tanggal=None):
        """Kendaraan dikembalikan. Biaya sewa tetap sesuai durasi pesanan (tidak ada refund jika
        lebih cepat); terlambat dikenai denda per hari (dibulatkan ke atas)."""
        self._pastikan_aktif()
        kembali = tanggal or datetime.now()
        if kembali < self._tanggal:
            raise InputTidakValidError("Tanggal kembali tidak boleh sebelum tanggal sewa.")
        telat = (kembali - self.jatuh_tempo).total_seconds()
        if telat > 0:
            self._denda = int(self._tarif_harian * self.DENDA_PERSEN * math.ceil(telat / 86400))
        self._status = self.STATUS_SELESAI
        self._tanggal_kembali = kembali
        self._kendaraan.kembalikan()

    def batal(self):
        self._pastikan_aktif()
        self._status = self.STATUS_BATAL
        self._tanggal_kembali = datetime.now()
        self._kendaraan.kembalikan()

    # ----- penyimpanan -----
    def ke_dict(self):
        """Termasuk salinan data pelanggan & kendaraan, agar riwayat tetap utuh walau keduanya
        sudah dihapus dari daftar."""
        return {
            "id": self._id, "pelanggan": self._pelanggan.ke_dict(), "kendaraan": self._kendaraan.ke_dict(),
            "hari": self._hari, "dengan_supir": self._dengan_supir, "tarif_harian": self._tarif_harian,
            "tanggal": self._tanggal.isoformat(),
            "tanggal_kembali": self._tanggal_kembali.isoformat() if self._tanggal_kembali else None,
            "status": self._status, "total": self._total, "denda": self._denda,
            "metode": {"nama": self._metode.nama, "penyedia": self._metode.penyedia},
            "biaya_admin": self._biaya_admin, "dibayar": self._dibayar, "kembalian": self._kembalian,
        }

    @classmethod
    def dari_dict(cls, d, pelanggan, kendaraan):
        """Bangun ulang sewa dari data tersimpan (tanpa efek samping ke kendaraan)."""
        if d["status"] not in (cls.STATUS_AKTIF, cls.STATUS_SELESAI, cls.STATUS_BATAL):
            raise InputTidakValidError(f"Status sewa tidak dikenal: {d['status']}")
        s = cls.__new__(cls)
        s._id, s._pelanggan, s._kendaraan = d["id"], pelanggan, kendaraan
        s._hari, s._dengan_supir, s._tarif_harian = d["hari"], d["dengan_supir"], d["tarif_harian"]
        s._tanggal = datetime.fromisoformat(d["tanggal"])
        s._tanggal_kembali = datetime.fromisoformat(d["tanggal_kembali"]) if d["tanggal_kembali"] else None
        s._status, s._total, s._denda = d["status"], d["total"], d["denda"]
        s._metode = buat_metode(d["metode"]["nama"], d["metode"]["penyedia"])
        s._biaya_admin, s._dibayar, s._kembalian = d["biaya_admin"], d["dibayar"], d["kembalian"]
        return s

    def _pastikan_aktif(self):
        if not self.aktif:
            raise SewaSudahSelesaiError(f"Sewa #{self._id} sudah berstatus {self._status}.")


# ---------- Manager (collection) ----------
class RentalManager:
    def __init__(self, contoh=True, file_data=None):
        """file_data: path file JSON untuk penyimpanan otomatis (None = hanya di memori)."""
        self.kendaraan = {}   # dict: plat -> Kendaraan
        self.pelanggan = []   # list
        self.penyewaan = []   # list
        self._no_pelanggan = 0
        self._no_sewa = 0
        self.file_data = None
        self.galat_simpan = ""   # pesan jika penyimpanan terakhir gagal (mis. disk penuh)
        if file_data and os.path.exists(file_data):
            self.muat(file_data)
        elif contoh:
            self._isi_contoh()
        self.file_data = file_data
        self._auto()             # buat file pada pemakaian pertama

    # ----- penyimpanan otomatis (JSON) -----
    def simpan(self, path):
        data = {
            "versi": 1, "no_pelanggan": self._no_pelanggan, "no_sewa": self._no_sewa,
            "kendaraan": [k.ke_dict() for k in self.kendaraan.values()],
            "pelanggan": [p.ke_dict() for p in self.pelanggan],
            "penyewaan": [s.ke_dict() for s in self.penyewaan],
        }
        tmp = path + ".tmp"   # tulis ke file sementara dulu agar file lama tidak rusak jika gagal
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)

    def _auto(self):
        if not self.file_data:
            return
        try:
            self.simpan(self.file_data)
            self.galat_simpan = ""
        except OSError as e:
            self.galat_simpan = str(e)

    def muat(self, path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            self.kendaraan = {}
            for d in data["kendaraan"]:
                k = Kendaraan.dari_dict(d)
                self.kendaraan[k.plat] = k
            self.pelanggan = [Pelanggan.dari_dict(d) for d in data["pelanggan"]]
            self.penyewaan = []
            for d in data["penyewaan"]:
                s = self._bangun_sewa(d)
                self.penyewaan.append(s)
                if s.aktif:
                    s.kendaraan._tersedia = False
            self._no_pelanggan = max([data.get("no_pelanggan", 0)] + [p.id for p in self.pelanggan])
            self._no_sewa = max([data.get("no_sewa", 0)] + [s.id for s in self.penyewaan])
        except (OSError, ValueError, KeyError, TypeError, RentalError) as e:
            raise DataRusakError(f"File data tidak bisa dibaca: {e}") from e

    def _bangun_sewa(self, d):
        """Pakai objek pelanggan/kendaraan yang masih ada; jika sudah dihapus, pakai salinannya."""
        p = next((x for x in self.pelanggan if x.id == d["pelanggan"]["id"]), None) \
            or Pelanggan.dari_dict(d["pelanggan"])
        live = self.kendaraan.get(d["kendaraan"]["plat"])
        if live and (d["status"] == Penyewaan.STATUS_AKTIF or live.merk == d["kendaraan"]["merk"]):
            k = live
        elif d["status"] == Penyewaan.STATUS_AKTIF:
            raise InputTidakValidError("Sewa aktif merujuk kendaraan yang tidak ada.")
        else:
            k = Kendaraan.dari_dict(d["kendaraan"])
        return Penyewaan.dari_dict(d, p, k)

    def tambah_kendaraan(self, k):
        if k.plat in self.kendaraan:
            raise InputTidakValidError(f"Plat {k.plat} sudah terdaftar.")
        self.kendaraan[k.plat] = k
        self._auto()

    def hapus_kendaraan(self, plat):
        k = self.cari_kendaraan(plat)
        if not k.tersedia:
            raise KendaraanTidakTersediaError("Kendaraan sedang disewa, tidak bisa dihapus.")
        del self.kendaraan[plat]
        self._auto()

    def cari_kendaraan(self, plat):
        try:
            return self.kendaraan[plat]
        except KeyError:
            raise DataTidakDitemukanError(f"Kendaraan {plat} tidak ditemukan.")

    def tambah_pelanggan(self, nama, telepon, alamat="", no_identitas="", no_sim=""):
        p = Pelanggan(self._no_pelanggan + 1, nama, telepon, alamat, no_identitas, no_sim)
        self._cek_unik(p)
        self._no_pelanggan += 1
        self.pelanggan.append(p)
        self._auto()
        return p

    def _cek_unik(self, calon, kecuali=None):
        """Telepon, KTP/paspor, dan SIM tidak boleh dipakai dua pelanggan."""
        for p in self.pelanggan:
            if p is kecuali:
                continue
            if p.telepon == calon.telepon:
                raise InputTidakValidError(f"No. telepon {calon.telepon} sudah dipakai pelanggan lain.")
            if p.no_identitas == calon.no_identitas:
                raise InputTidakValidError(
                    f"No. KTP / paspor {calon.no_identitas} sudah terdaftar atas nama {p.nama}.")
            if calon.no_sim and p.no_sim == calon.no_sim:
                raise InputTidakValidError(
                    f"No. SIM {calon.no_sim} sudah terdaftar atas nama {p.nama}.")

    def ubah_pelanggan(self, id_pelanggan, nama, telepon, alamat="", no_identitas="", no_sim=""):
        p = self.cari_pelanggan(id_pelanggan)
        baru = Pelanggan(p.id, nama, telepon, alamat, no_identitas, no_sim)  # validasi dulu
        self._cek_unik(baru, kecuali=p)
        p.nama, p.telepon, p.alamat = baru.nama, baru.telepon, baru.alamat
        p.no_identitas, p.no_sim = baru.no_identitas, baru.no_sim
        self._auto()
        return p

    def hapus_pelanggan(self, id_pelanggan):
        p = self.cari_pelanggan(id_pelanggan)
        if any(s.aktif and s.pelanggan is p for s in self.penyewaan):
            raise InputTidakValidError("Pelanggan masih punya sewa aktif, tidak bisa dihapus.")
        self.pelanggan.remove(p)
        self._auto()

    def cari_pelanggan(self, id_pelanggan):
        for p in self.pelanggan:
            if p.id == id_pelanggan:
                return p
        raise DataTidakDitemukanError("Pelanggan tidak ditemukan.")

    def buat_sewa(self, id_pelanggan, plat, hari, dengan_supir=False, metode=None, diterima=None):
        """metode: objek MetodePembayaran (default Tunai); diterima: uang tunai yang diserahkan."""
        p = self.cari_pelanggan(id_pelanggan)
        k = self.cari_kendaraan(plat)
        s = Penyewaan(self._no_sewa + 1, p, k, hari, dengan_supir, None, metode, diterima)  # kendaraan.sewa() ada di dalamnya
        self._no_sewa += 1  # nomor baru dipakai hanya jika sewa berhasil dibuat
        self.penyewaan.append(s)
        self._auto()
        return s

    def cari_sewa(self, id_sewa):
        for s in self.penyewaan:
            if s.id == id_sewa:
                return s
        raise DataTidakDitemukanError("Penyewaan tidak ditemukan.")

    def selesaikan_sewa(self, id_sewa):
        s = self.cari_sewa(id_sewa)
        s.selesai()
        self._auto()
        return s

    def batalkan_sewa(self, id_sewa):
        s = self.cari_sewa(id_sewa)
        s.batal()
        self._auto()
        return s

    def _isi_contoh(self):
        for k in (
            Mobil("Toyota Avanza", "G 1234 AB", 350_000, 7, "Manual"),
            Mobil("Honda Brio", "G 5678 CD", 300_000, 5, "Matic"),
            Mobil("Daihatsu Xenia", "G 4321 EF", 320_000, 7, "Manual"),
            Motor("Honda Vario", "G 1111 XY", 90_000, 125),
            Motor("Yamaha NMAX", "G 2222 ZZ", 130_000, 155),
            Motor("Honda Beat", "G 3333 QQ", 75_000, 110),
        ):
            self.tambah_kendaraan(k)
        self.tambah_pelanggan("Budi Santoso", "081234567890", "Pekalongan",
                             "3374010101900001", "123456789012")
        self.tambah_pelanggan("Siti Aminah", "085711223344", "Pemalang",
                             "3327010202950002", "123456789013")


class Laporan:
    """Laporan usaha. Opsional dibatasi periode (berdasarkan tanggal sewa, inklusif):
    Laporan(manager, dari=date(2026, 1, 1), sampai=date(2026, 1, 31))."""

    KOLOM_RIWAYAT = ("No. Invoice", "Tanggal sewa", "Pelanggan", "Kendaraan", "Plat", "Durasi (hari)",
                     "Supir", "Metode bayar", "Biaya sewa", "Biaya admin", "Denda", "Refund",
                     "Total dibayar", "Status")

    def __init__(self, manager, dari=None, sampai=None):
        self.m = manager
        self.dari, self.sampai = dari, sampai

    # ----- data dasar -----
    def _sewa(self, status=None):
        hasil = []
        for s in self.m.penyewaan:
            tgl = s.tanggal.date()
            if self.dari and tgl < self.dari:
                continue
            if self.sampai and tgl > self.sampai:
                continue
            if status is None or s.status == status:
                hasil.append(s)
        return hasil

    def _selesai(self):
        return self._sewa(Penyewaan.STATUS_SELESAI)

    # ----- armada -----
    def total_kendaraan(self):
        return len(self.m.kendaraan)

    def kendaraan_tersedia(self):
        return sum(1 for k in self.m.kendaraan.values() if k.tersedia)

    def tingkat_okupansi(self):
        """Persentase armada yang sedang disewa saat ini."""
        total = self.total_kendaraan()
        return 0.0 if not total else (total - self.kendaraan_tersedia()) / total * 100

    # ----- transaksi -----
    def sewa_aktif(self):
        return len(self._sewa(Penyewaan.STATUS_AKTIF))

    def sewa_terlambat(self):
        return sum(1 for s in self._sewa(Penyewaan.STATUS_AKTIF) if s.terlambat())

    def jumlah_per_status(self):
        return {st: len(self._sewa(st)) for st in
                (Penyewaan.STATUS_AKTIF, Penyewaan.STATUS_SELESAI, Penyewaan.STATUS_BATAL)}

    def jumlah_dengan_supir(self):
        return sum(1 for s in self._sewa() if s.dengan_supir and s.status != Penyewaan.STATUS_BATAL)

    # ----- keuangan (Rupiah) -----
    def pendapatan(self):
        """Biaya sewa + denda dari sewa selesai (tidak termasuk biaya admin pembayaran)."""
        return sum(s.total_akhir for s in self._selesai())

    def pendapatan_sewa_murni(self):
        return sum(s.total for s in self._selesai())

    def total_denda(self):
        return sum(s.denda for s in self._selesai())

    def total_biaya_admin(self):
        """Biaya layanan pembayaran yang dikumpulkan dari sewa yang tidak dibatalkan."""
        return sum(s.biaya_admin for s in self._sewa() if s.status != Penyewaan.STATUS_BATAL)

    def total_refund(self):
        return sum(s.refund for s in self._sewa(Penyewaan.STATUS_BATAL))

    def uang_masuk(self):
        """Total uang diterima dari penyewa setelah dikurangi refund (termasuk biaya admin)."""
        return sum(s.total_dibayar_penyewa for s in self._sewa())

    def pendapatan_per_jenis(self):
        hasil = {}
        for s in self._selesai():
            hasil[s.kendaraan.jenis] = hasil.get(s.kendaraan.jenis, 0) + s.total_akhir
        return hasil

    def pendapatan_per_metode(self):
        """{nama metode: {'transaksi': n, 'uang_masuk': Rupiah}} untuk sewa yang tidak batal."""
        hasil = {}
        for s in self._sewa():
            if s.status == Penyewaan.STATUS_BATAL:
                continue
            d = hasil.setdefault(s.metode.nama, {"transaksi": 0, "uang_masuk": 0})
            d["transaksi"] += 1
            d["uang_masuk"] += s.total_dibayar_penyewa
        return hasil

    # ----- statistik -----
    def rata_rata_durasi(self):
        selesai = self._selesai()
        return sum(s.hari for s in selesai) / len(selesai) if selesai else 0.0

    def rata_rata_nilai_transaksi(self):
        selesai = self._selesai()
        return sum(s.total_akhir for s in selesai) // len(selesai) if selesai else 0

    def kendaraan_terlaris(self, n=5):
        """[(merk, plat, jumlah sewa, pendapatan)] dari sewa selesai, urut jumlah lalu pendapatan."""
        data = {}
        for s in self._selesai():
            k = s.kendaraan
            d = data.setdefault(k.plat, [k.merk, k.plat, 0, 0])
            d[2] += 1
            d[3] += s.total_akhir
        return sorted(map(tuple, data.values()), key=lambda r: (-r[2], -r[3]))[:n]

    def pelanggan_teratas(self, n=5):
        """[(nama, jumlah sewa, total belanja)] dari sewa selesai."""
        data = {}
        for s in self._selesai():
            d = data.setdefault(s.pelanggan.id, [s.pelanggan.nama, 0, 0])
            d[1] += 1
            d[2] += s.total_akhir
        return sorted(map(tuple, data.values()), key=lambda r: (-r[2], -r[1]))[:n]

    # ----- riwayat transaksi rinci -----
    def riwayat(self, status=None):
        """Satu baris per transaksi (urut terbaru), kunci sesuai KOLOM_RIWAYAT."""
        baris = []
        for s in reversed(self._sewa(status)):
            baris.append({
                "No. Invoice": s.no_invoice,
                "Tanggal sewa": f"{s.tanggal:%d-%m-%Y}",
                "Pelanggan": s.pelanggan.nama,
                "Kendaraan": s.kendaraan.merk,
                "Plat": s.kendaraan.plat,
                "Durasi (hari)": s.hari,
                "Supir": "Ya" if s.dengan_supir else "Tidak",
                "Metode bayar": s.metode.label,
                "Biaya sewa": s.total,
                "Biaya admin": s.biaya_admin,
                "Denda": s.denda,
                "Refund": s.refund,
                "Total dibayar": s.total_dibayar_penyewa,
                "Status": s.status.capitalize(),
            })
        return baris

    def ekspor_csv(self, path, status=None):
        """Simpan riwayat ke CSV (titik koma sebagai pemisah agar rapi di Excel Indonesia)."""
        baris = self.riwayat(status)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=self.KOLOM_RIWAYAT, delimiter=";")
            w.writeheader()
            w.writerows(baris)
        return len(baris)


# =====================================================================
# BAGIAN 2 - TAMPILAN GUI (tkinter bawaan, gaya dark modern)
# =====================================================================
BG = "#0f172a"
SIDEBAR = "#111c33"
CARD = "#1e293b"
CARD_HOVER = "#273449"
BORDER = "#334155"
ACCENT = "#6366f1"
ACCENT_HOVER = "#4f46e5"
OK = "#22c55e"
WARN = "#f59e0b"
DANGER = "#ef4444"
CYAN = "#06b6d4"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
FONT = "Segoe UI"


def lbl(parent, text, size=10, bold=False, fg=TEXT, bg=None, **kw):
    return tk.Label(
        parent, text=text, fg=fg, bg=bg or parent.cget("bg"),
        font=(FONT, size, "bold" if bold else "normal"), **kw,
    )


def btn(parent, text, cmd, bg=ACCENT, hover=ACCENT_HOVER, fg="white", padx=16, pady=8):
    """Tombol berbentuk Label (warna tampil sama di Windows/Mac/Linux)."""
    b = tk.Label(parent, text=text, bg=bg, fg=fg, font=(FONT, 10, "bold"),
                 padx=padx, pady=pady, cursor="hand2")
    b.bind("<Button-1>", lambda e: cmd())
    b.bind("<Enter>", lambda e: b.config(bg=hover))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b


def badge(parent, text, color):
    return tk.Label(parent, text=text, bg=color, fg="white",
                    font=(FONT, 8, "bold"), padx=8, pady=2)


def card(parent, **kw):
    return tk.Frame(parent, bg=CARD, highlightthickness=1,
                    highlightbackground=BORDER, **kw)


def field(parent, label, width=22):
    """Kolom input dengan label di atasnya. Return (frame, entry)."""
    f = tk.Frame(parent, bg=parent.cget("bg"))
    lbl(f, label, 9, fg=MUTED).pack(anchor="w")
    e = tk.Entry(f, width=width, bg=BG, fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=(FONT, 11), highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT)
    e.pack(fill="x", ipady=5, pady=(3, 0))
    return f, e


def combo(parent, label, width=24):
    f = tk.Frame(parent, bg=parent.cget("bg"))
    lbl(f, label, 9, fg=MUTED).pack(anchor="w")
    c = ttk.Combobox(f, width=width, state="readonly", font=(FONT, 10))
    c.pack(fill="x", ipady=3, pady=(3, 0))
    return f, c


def judul(parent, teks, sub):
    f = tk.Frame(parent, bg=parent.cget("bg"))
    lbl(f, teks, 22, True).pack(anchor="w")
    lbl(f, sub, 10, fg=MUTED).pack(anchor="w")
    return f


class Segmented(tk.Frame):
    """Tombol pilihan bergaya segmented (Semua | Mobil | Motor)."""

    def __init__(self, parent, values, command):
        super().__init__(parent, bg=CARD)
        self.command, self.value, self.items = command, values[0], {}
        for v in values:
            b = tk.Label(self, text=v, font=(FONT, 10, "bold"), padx=18, pady=6, cursor="hand2")
            b.pack(side="left", padx=2, pady=2)
            b.bind("<Button-1>", lambda e, v=v: self.set(v, True))
            self.items[v] = b
        self.set(values[0])

    def set(self, v, notify=False):
        self.value = v
        for k, b in self.items.items():
            b.config(bg=ACCENT if k == v else CARD, fg="white" if k == v else MUTED)
        if notify:
            self.command()

    def get(self):
        return self.value


class ScrollFrame(tk.Frame):
    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(win, width=e.width))

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()


# ---------------- Dashboard ----------------
class DashboardPage(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app
        judul(self, "Dashboard", "Ringkasan aktivitas rental").pack(anchor="w", pady=(0, 18))
        self.stats = tk.Frame(self, bg=BG)
        self.stats.pack(fill="x")
        lbl(self, "Penyewaan Aktif", 14, True, bg=BG).pack(anchor="w", pady=(22, 8))
        self.aktif = ScrollFrame(self)
        self.aktif.pack(fill="both", expand=True)

    def refresh(self):
        for w in self.stats.winfo_children():
            w.destroy()
        lap = Laporan(self.app.manager)
        data = [
            ("Total Kendaraan", lap.total_kendaraan(), ACCENT),
            ("Tersedia", lap.kendaraan_tersedia(), OK),
            ("Sedang Disewa", lap.sewa_aktif(), WARN),
            ("Pendapatan", rupiah(lap.pendapatan()), CYAN),
        ]
        for i, (nama, nilai, warna) in enumerate(data):
            self.stats.columnconfigure(i, weight=1, uniform="s")
            c = card(self.stats)
            c.grid(row=0, column=i, padx=6, sticky="nsew")
            tk.Frame(c, bg=warna, height=4).pack(fill="x")
            lbl(c, nama, 10, fg=MUTED).pack(anchor="w", padx=16, pady=(12, 0))
            lbl(c, str(nilai), 20, True).pack(anchor="w", padx=16, pady=(0, 14))

        self.aktif.clear()
        aktif = [s for s in self.app.manager.penyewaan if s.aktif]
        if not aktif:
            lbl(self.aktif.inner, "Belum ada penyewaan aktif.", 10, fg=MUTED).pack(anchor="w")
        for s in aktif:
            r = card(self.aktif.inner)
            r.pack(fill="x", pady=4, padx=(0, 8))
            lbl(r, f"{s.kendaraan.merk}  ·  {s.pelanggan.nama}", 11, True).pack(side="left", padx=14, pady=12)
            lbl(r, f"{s.hari} hari  ·  {rupiah(s.total)}", 10, fg=MUTED).pack(side="right", padx=14)


# ---------------- Kendaraan ----------------
class KendaraanPage(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", pady=(0, 12))
        judul(head, "Kendaraan", "Kelola armada mobil dan motor").pack(side="left")
        btn(head, "+  Tambah Kendaraan", self.dialog_tambah).pack(side="right")
        self.filter = Segmented(self, ["Semua", "Mobil", "Motor"], self.refresh)
        self.filter.pack(anchor="w", pady=(0, 12))
        self.area = ScrollFrame(self)
        self.area.pack(fill="both", expand=True)

    def refresh(self):
        self.area.clear()
        pilih = self.filter.get()
        items = [k for k in self.app.manager.kendaraan.values() if pilih == "Semua" or k.jenis == pilih]
        for c in range(3):
            self.area.inner.columnconfigure(c, weight=1, uniform="k")
        for i, k in enumerate(items):
            c = card(self.area.inner)
            c.grid(row=i // 3, column=i % 3, padx=6, pady=6, sticky="nsew")
            top = tk.Frame(c, bg=CARD)
            top.pack(fill="x", padx=16, pady=(14, 0))
            lbl(top, "🚗" if k.jenis == "Mobil" else "🏍️", 24).pack(side="left")
            badge(top, "Tersedia" if k.tersedia else "Disewa", OK if k.tersedia else WARN).pack(side="right")
            lbl(c, k.merk, 13, True).pack(anchor="w", padx=16, pady=(8, 0))
            lbl(c, f"{k.plat}  ·  {k.detail}", 9, fg=MUTED).pack(anchor="w", padx=16)
            lbl(c, f"{rupiah(k.harga_per_hari)} / hari", 11, True, fg=ACCENT).pack(anchor="w", padx=16, pady=(6, 0))
            btn(c, "Hapus", lambda p=k.plat: self.hapus(p), bg=CARD, hover="#3b1d26",
                fg=DANGER, padx=10, pady=3).pack(anchor="e", padx=14, pady=(4, 12))

    def hapus(self, plat):
        if messagebox.askyesno("Hapus", f"Hapus kendaraan {plat}?"):
            try:
                self.app.manager.hapus_kendaraan(plat)
            except RentalError as e:
                messagebox.showerror("Gagal", str(e))
            self.app.refresh_all()

    def dialog_tambah(self):
        win = tk.Toplevel(self, bg=BG)
        win.title("Tambah Kendaraan")
        win.geometry("340x520")
        win.resizable(False, False)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        body = tk.Frame(win, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=20)
        f_j, c_jenis = combo(body, "Jenis kendaraan")
        c_jenis["values"] = ["Mobil", "Motor"]
        c_jenis.set("Mobil")
        f_m, e_merk = field(body, "Merk / model")
        f_p, e_plat = field(body, "Plat nomor")
        f_h, e_harga = field(body, "Harga per hari (angka)")
        f_x, e_extra = field(body, "Jumlah kursi (mobil) / cc (motor)")
        f_t, c_trans = combo(body, "Transmisi (khusus mobil)")
        c_trans["values"] = ["Manual", "Matic"]
        c_trans.set("Manual")
        for f in (f_j, f_m, f_p, f_h, f_x, f_t):
            f.pack(fill="x", pady=6)

        def simpan():
            try:
                harga, extra = int(e_harga.get()), int(e_extra.get())
            except ValueError:
                messagebox.showerror("Input salah", "Harga dan kursi/cc harus angka.", parent=win)
                return
            try:
                if c_jenis.get() == "Mobil":
                    k = Mobil(e_merk.get(), e_plat.get(), harga, extra, c_trans.get())
                else:
                    k = Motor(e_merk.get(), e_plat.get(), harga, extra)
                self.app.manager.tambah_kendaraan(k)
            except RentalError as e:
                messagebox.showerror("Gagal", str(e), parent=win)
                return
            win.destroy()
            self.app.refresh_all()

        btn(body, "Simpan", simpan, pady=10).pack(fill="x", pady=(16, 0))


# ---------------- Pelanggan ----------------
class PelangganPage(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app
        judul(self, "Pelanggan", "Data penyewa terdaftar").pack(anchor="w", pady=(0, 12))

        form = card(self)
        form.pack(fill="x", pady=(0, 12))
        inner = tk.Frame(form, bg=CARD)
        inner.pack(fill="x", padx=14, pady=14)
        for c in range(3):
            inner.columnconfigure(c, weight=1, uniform="input")
        f1, self.e_nama = field(inner, "Nama lengkap", 18)
        f2, self.e_telp = field(inner, "No. telepon", 14)
        f3, self.e_ident = field(inner, "No. KTP / paspor", 16)
        f4, self.e_sim = field(inner, "No. SIM (opsional)", 14)
        f5, self.e_alamat = field(inner, "Alamat", 18)
        f1.grid(row=0, column=0, sticky="ew", padx=(0, 12), pady=(0, 10))
        f2.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=(0, 10))
        f3.grid(row=0, column=2, sticky="ew", pady=(0, 10))
        f4.grid(row=1, column=0, sticky="ew", padx=(0, 12))
        f5.grid(row=1, column=1, sticky="ew", padx=(0, 12))
        btn(inner, "+  Tambah", self.tambah).grid(row=1, column=2, sticky="se")
        for e in (self.e_nama, self.e_telp, self.e_ident, self.e_sim, self.e_alamat):
            e.bind("<Return>", lambda ev: self.tambah())

        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", pady=(0, 8))
        self.lbl_jumlah = lbl(bar, "", 10, fg=MUTED)
        self.lbl_jumlah.pack(side="left")
        self.e_cari = tk.Entry(bar, width=28, bg=BG, fg=TEXT, insertbackground=TEXT,
                               relief="flat", font=(FONT, 10), highlightthickness=1,
                               highlightbackground=BORDER, highlightcolor=ACCENT)
        self.e_cari.pack(side="right", ipady=5)
        self.e_cari.bind("<KeyRelease>", lambda ev: self.refresh())
        lbl(bar, "Cari nama / telepon / identitas   ", 9, fg=MUTED).pack(side="right")

        self.area = ScrollFrame(self)
        self.area.pack(fill="both", expand=True)
        self.e_nama.focus_set()

    def tambah(self):
        try:
            self.app.manager.tambah_pelanggan(
                self.e_nama.get(), self.e_telp.get(), self.e_alamat.get(),
                self.e_ident.get(), self.e_sim.get(),
            )
        except RentalError as e:
            messagebox.showerror("Input tidak valid", str(e))
            return
        for e in (self.e_nama, self.e_telp, self.e_ident, self.e_sim, self.e_alamat):
            e.delete(0, "end")
        self.e_nama.focus_set()
        self.app.refresh_all()

    def hapus(self, p):
        if not messagebox.askyesno("Hapus Pelanggan",
                                   f'Hapus pelanggan "{p.nama}"?\n'
                                   "Riwayat sewa yang sudah selesai tetap tersimpan."):
            return
        try:
            self.app.manager.hapus_pelanggan(p.id)
        except RentalError as e:
            messagebox.showerror("Gagal", str(e))
        self.app.refresh_all()

    def dialog_edit(self, p):
        win = tk.Toplevel(self, bg=BG)
        win.title("Edit Pelanggan")
        win.geometry("380x470")
        win.resizable(False, False)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        body = tk.Frame(win, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=20)
        f1, e_nama = field(body, "Nama lengkap", 26)
        f2, e_telp = field(body, "No. telepon", 26)
        f3, e_ident = field(body, "No. KTP / paspor", 26)
        f4, e_sim = field(body, "No. SIM (opsional)", 26)
        f5, e_alamat = field(body, "Alamat", 26)
        for f in (f1, f2, f3, f4, f5):
            f.pack(fill="x", pady=5)
        e_nama.insert(0, p.nama)
        e_telp.insert(0, p.telepon)
        e_ident.insert(0, p.no_identitas)
        e_sim.insert(0, p.no_sim)
        e_alamat.insert(0, p.alamat)

        def simpan():
            try:
                self.app.manager.ubah_pelanggan(
                    p.id, e_nama.get(), e_telp.get(), e_alamat.get(),
                    e_ident.get(), e_sim.get(),
                )
            except RentalError as e:
                messagebox.showerror("Gagal", str(e), parent=win)
                return
            win.destroy()
            self.app.refresh_all()

        for e in (e_nama, e_telp, e_ident, e_sim, e_alamat):
            e.bind("<Return>", lambda ev: simpan())
        btn(body, "Simpan Perubahan", simpan, pady=10).pack(fill="x", pady=(12, 0))
        e_nama.focus_set()

    def refresh(self):
        self.area.clear()
        semua = self.app.manager.pelanggan
        kata = self.e_cari.get().strip().lower()
        data = [
            p for p in semua
            if not kata
            or kata in p.nama.lower()
            or kata in p.telepon
            or kata in p.alamat.lower()
            or kata in p.no_identitas.lower()
            or kata in p.no_sim
        ]
        if kata:
            self.lbl_jumlah.config(text=f"{len(data)} dari {len(semua)} pelanggan")
        else:
            self.lbl_jumlah.config(text=f"{len(semua)} pelanggan terdaftar")

        if not data:
            tk.Label(self.area.inner, text="👥", bg=BG, fg=MUTED,
                     font=(FONT, 26)).pack(pady=(24, 0))
            teks = "Tidak ada pelanggan yang cocok dengan pencarian." if kata \
                else "Belum ada pelanggan. Tambahkan lewat form di atas."
            lbl(self.area.inner, teks, 10, fg=MUTED).pack(pady=(6, 0))
            return

        for p in data:
            r = card(self.area.inner)
            r.pack(fill="x", pady=4, padx=(0, 8))
            tk.Label(r, text=p.nama[:1].upper(), bg=ACCENT, fg="white", width=3,
                     font=(FONT, 13, "bold")).pack(side="left", padx=14, pady=12, ipady=4)
            col = tk.Frame(r, bg=CARD)
            col.pack(side="left", pady=10)
            lbl(col, p.nama, 11, True).pack(anchor="w")
            lbl(col, f"{p.telepon}  ·  {p.alamat or '-'}", 9, fg=MUTED).pack(anchor="w")
            lbl(col, f"KTP/Paspor {p.no_identitas}  ·  SIM {p.no_sim or '-'}", 9, fg=MUTED).pack(anchor="w")

            aksi = tk.Frame(r, bg=CARD)
            aksi.pack(side="right", padx=14, pady=12)
            btn(aksi, "Hapus", lambda p=p: self.hapus(p), bg=CARD, hover="#3b1d26",
                fg=DANGER, padx=10, pady=3).pack(side="right")
            btn(aksi, "Edit", lambda p=p: self.dialog_edit(p), bg=CARD, hover="#2b3a52",
                fg=CYAN, padx=10, pady=3).pack(side="right", padx=(0, 6))
            lbl(aksi, f"ID #{p.id}", 9, fg=MUTED).pack(side="right", padx=(0, 12))

# ---------------- Penyewaan ----------------
class PenyewaanPage(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app
        judul(self, "Penyewaan", "Buat transaksi sewa baru, kembalikan, atau batalkan").pack(anchor="w", pady=(0, 12))
        form = card(self)
        form.pack(fill="x", pady=(0, 12))
        inner = tk.Frame(form, bg=CARD)
        inner.pack(fill="x", padx=14, pady=14)
        f1, self.cb_p = combo(inner, "Pelanggan", 20)
        f2, self.cb_k = combo(inner, "Kendaraan tersedia", 26)
        f3, self.e_hari = field(inner, "Lama sewa (hari)", 8)
        for f in (f1, f2, f3):
            f.pack(side="left", padx=(0, 12))
        self.var_supir = tk.BooleanVar(value=False)
        tk.Checkbutton(inner, text="Dengan supir", variable=self.var_supir, command=self.update_total,
                       bg=CARD, fg=TEXT, selectcolor=BG, activebackground=CARD, activeforeground=TEXT,
                       font=(FONT, 10), bd=0, highlightthickness=0).pack(side="left", anchor="s", padx=(0, 12), pady=(0, 6))
        btn(inner, "Sewa Sekarang", self.sewa).pack(side="left", anchor="s")

        # ---- baris pembayaran ----
        bayar = tk.Frame(form, bg=CARD)
        bayar.pack(fill="x", padx=14, pady=(0, 6))
        f4, self.cb_metode = combo(bayar, "Metode pembayaran", 20)
        f5, self.cb_penyedia = combo(bayar, "Bank / dompet digital", 16)
        f6, self.e_terima = field(bayar, "Uang diterima (Rp, tunai)", 16)
        for f in (f4, f5, f6):
            f.pack(side="left", padx=(0, 12))
        self.cb_metode["values"] = list(METODE_TERSEDIA)
        self.cb_metode.set("Tunai")
        self.cb_metode.bind("<<ComboboxSelected>>", self._ganti_metode)
        self.cb_penyedia.bind("<<ComboboxSelected>>", self.update_total)
        self.e_terima.bind("<KeyRelease>", self.update_total)

        self.lbl_total = lbl(form, "", 11, True, fg=OK, bg=CARD, justify="left")
        self.lbl_total.pack(anchor="w", padx=14, pady=(0, 12))
        self._ganti_metode()
        self.cb_p.bind("<<ComboboxSelected>>", self.update_total)
        self.cb_k.bind("<<ComboboxSelected>>", self.update_total)
        self.e_hari.bind("<KeyRelease>", self.update_total)
        self.area = ScrollFrame(self)
        self.area.pack(fill="both", expand=True)

    def _ganti_metode(self, *_):
        """Sesuaikan kolom penyedia & uang tunai dengan metode yang dipilih."""
        pilihan = METODE_TERSEDIA[self.cb_metode.get()].PENYEDIA
        self.cb_penyedia["values"] = list(pilihan)
        self.cb_penyedia.set(pilihan[0] if pilihan else "")
        self.cb_penyedia.config(state="readonly" if pilihan else "disabled")
        self.e_terima.config(state="normal")
        if self.cb_metode.get() != "Tunai":  # uang diterima hanya relevan untuk tunai
            self.e_terima.delete(0, "end")
            self.e_terima.config(state="disabled")
        self.update_total()

    def _metode_terpilih(self):
        return buat_metode(self.cb_metode.get(), self.cb_penyedia.get())

    def update_total(self, *_):
        try:
            hari = int(self.e_hari.get())
            k = self.app.manager.cari_kendaraan(self.cb_k.get().split(" | ")[0])
            if not 1 <= hari <= Penyewaan.BATAS_HARI:
                raise ValueError
            biaya = k.hitung_biaya(hari, self.var_supir.get())
            p = self.app.manager.cari_pelanggan(int(self.cb_p.get().rsplit("#", 1)[1]))
            if not self.var_supir.get() and not p.no_sim:
                self.lbl_total.config(
                    text=f"{p.nama} belum punya No. SIM: pilih 'Dengan supir' atau lengkapi data pelanggan.",
                    fg=WARN)
                return
            metode = self._metode_terpilih()
            admin = metode.biaya_admin(biaya)
            tagihan = biaya + admin
            teks = (f"Biaya sewa {rupiah(biaya)}  +  admin {metode.label} {rupiah(admin)}"
                    f"\nTotal bayar: {rupiah(tagihan)}")
            warna = OK
            if self.cb_metode.get() == "Tunai" and self.e_terima.get().strip():
                diterima = parse_rupiah(self.e_terima.get())
                if diterima >= tagihan:
                    teks += f"   ·   Kembalian: {rupiah(diterima - tagihan)}"
                else:
                    teks += f"   ·   Kurang: {rupiah(tagihan - diterima)}"
                    warna = WARN
            self.lbl_total.config(text=teks, fg=warna)
        except SyaratSewaError as e:
            self.lbl_total.config(text=str(e), fg=WARN)
        except (ValueError, IndexError, RentalError):
            self.lbl_total.config(text="")

    def sewa(self):
        try:
            hari = int(self.e_hari.get())
        except ValueError:
            messagebox.showerror("Input salah", "Lama sewa harus berupa angka.")
            return
        if not self.cb_p.get() or not self.cb_k.get():
            messagebox.showwarning("Lengkapi data", "Pilih pelanggan dan kendaraan terlebih dahulu.")
            return
        try:
            id_p = int(self.cb_p.get().rsplit("#", 1)[1])
            plat = self.cb_k.get().split(" | ")[0]
            metode = self._metode_terpilih()
            diterima = parse_rupiah(self.e_terima.get()) if (
                self.cb_metode.get() == "Tunai" and self.e_terima.get().strip()) else None
            s = self.app.manager.buat_sewa(id_p, plat, hari, self.var_supir.get(), metode, diterima)
        except RentalError as e:
            messagebox.showerror("Gagal", str(e))
            return
        struk = (f"Sewa dibuat  ({s.no_invoice})\n\n"
                 f"Biaya sewa: {rupiah(s.total)}\n"
                 f"Biaya admin ({s.metode.label}): {rupiah(s.biaya_admin)}\n"
                 f"Total dibayar: {rupiah(s.dibayar)}\n")
        if s.kembalian:
            struk += f"Kembalian: {rupiah(s.kembalian)}\n"
        struk += f"\nJatuh tempo: {s.jatuh_tempo:%d-%m-%Y}"
        messagebox.showinfo("Berhasil", struk)
        self.e_hari.delete(0, "end")
        self.var_supir.set(False)
        self._ganti_metode()
        self.app.refresh_all()

    def kembalikan(self, id_sewa):
        try:
            s = self.app.manager.selesaikan_sewa(id_sewa)
        except RentalError as e:
            messagebox.showerror("Gagal", str(e))
        else:
            if s.denda:
                messagebox.showwarning(
                    "Terlambat",
                    f"Kendaraan terlambat dikembalikan.\nBiaya sewa: {rupiah(s.total)}\n"
                    f"Denda: {rupiah(s.denda)}  (dibayar sekarang via {s.metode.label})\n"
                    f"Total sewa + denda: {rupiah(s.total_akhir)}")
        self.app.refresh_all()

    def batalkan(self, id_sewa):
        s = self.app.manager.cari_sewa(id_sewa)
        if not messagebox.askyesno(
                "Batalkan sewa",
                f"Batalkan sewa ini? Kendaraan akan tersedia lagi.\n"
                f"Refund {rupiah(s.dibayar)} dikembalikan via {s.metode.label}."):
            return
        try:
            self.app.manager.batalkan_sewa(id_sewa)
        except RentalError as e:
            messagebox.showerror("Gagal", str(e))
        self.app.refresh_all()

    def refresh(self):
        m = self.app.manager
        plg = [f"{p.nama} #{p.id}" for p in m.pelanggan]
        knd = [f"{k.plat} | {k.merk}" for k in m.kendaraan.values() if k.tersedia]
        self.cb_p["values"], self.cb_k["values"] = plg, knd
        self.cb_p.set(plg[0] if plg else "")
        self.cb_k.set(knd[0] if knd else "")
        self.update_total()
        self.area.clear()
        for s in reversed(m.penyewaan):
            r = card(self.area.inner)
            r.pack(fill="x", pady=4, padx=(0, 8))
            col = tk.Frame(r, bg=CARD)
            col.pack(side="left", padx=14, pady=10)
            lbl(col, f"#{s.id}  {s.kendaraan.merk}", 11, True).pack(anchor="w")
            supir = "  ·  + supir" if s.dengan_supir else ""
            periode = f"{s.tanggal:%d-%m-%Y} s/d {s.jatuh_tempo:%d-%m-%Y}"
            if s.tanggal_kembali and s.status == Penyewaan.STATUS_SELESAI:
                periode += f"  ·  kembali {s.tanggal_kembali:%d-%m-%Y}"
            if s.denda:
                periode += f"  ·  denda {rupiah(s.denda)}"
            lbl(col, f"{s.pelanggan.nama}  ·  {s.hari} hari{supir}  ·  {periode}", 9, fg=MUTED).pack(anchor="w")
            bayar = f"{s.no_invoice}  ·  {s.metode.label}  ·  sewa {rupiah(s.total)} + admin {rupiah(s.biaya_admin)}"
            if s.status == Penyewaan.STATUS_BATAL:
                bayar += f"  ·  refund {rupiah(s.refund)}"
            lbl(col, bayar, 9, fg=MUTED).pack(anchor="w")
            if s.aktif:
                btn(r, "Kembalikan", lambda i=s.id: self.kembalikan(i), WARN, "#d97706", padx=12, pady=6).pack(side="right", padx=(4, 14))
                btn(r, "Batalkan", lambda i=s.id: self.batalkan(i), CARD, "#3b1d26", fg=DANGER, padx=12, pady=6).pack(side="right", padx=4)
            elif s.status == Penyewaan.STATUS_SELESAI:
                badge(r, "Selesai", OK).pack(side="right", padx=14)
            else:
                badge(r, "Dibatalkan", DANGER).pack(side="right", padx=14)
            lbl(r, rupiah(s.total_dibayar_penyewa if s.status != Penyewaan.STATUS_AKTIF else s.dibayar),
                11, True, fg=ACCENT).pack(side="right", padx=8)
            if s.terlambat():
                badge(r, "Terlambat", DANGER).pack(side="right", padx=4)


# ---------------- Laporan ----------------
class LaporanPage(tk.Frame):
    PERIODE = ["Semua", "Hari ini", "7 hari", "30 hari", "Bulan ini"]
    KOLOM_TABEL = (  # (kolom di Laporan.riwayat, lebar, rata)
        ("No. Invoice", 130, "w"), ("Tanggal sewa", 90, "center"), ("Pelanggan", 130, "w"),
        ("Kendaraan", 130, "w"), ("Durasi (hari)", 80, "center"), ("Metode bayar", 150, "w"),
        ("Biaya sewa", 100, "e"), ("Biaya admin", 90, "e"), ("Denda", 90, "e"),
        ("Refund", 90, "e"), ("Total dibayar", 110, "e"), ("Status", 80, "center"),
    )

    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", pady=(0, 10))
        judul(head, "Laporan", "Keuangan, kinerja armada, dan riwayat transaksi (Rupiah)").pack(side="left")
        btn(head, "Ekspor CSV", self.ekspor, bg=CARD, hover=CARD_HOVER, fg=CYAN).pack(side="right")

        filt = tk.Frame(self, bg=BG)
        filt.pack(fill="x", pady=(0, 10))
        lbl(filt, "Periode  ", 9, fg=MUTED, bg=BG).pack(side="left")
        self.f_periode = Segmented(filt, self.PERIODE, self.refresh)
        self.f_periode.pack(side="left")
        lbl(filt, "      Status  ", 9, fg=MUTED, bg=BG).pack(side="left")
        self.f_status = Segmented(filt, ["Semua", "Aktif", "Selesai", "Batal"], self.refresh)
        self.f_status.pack(side="left")

        self.area = ScrollFrame(self)
        self.area.pack(fill="both", expand=True)

    # ----- helper -----
    def _laporan(self):
        hari_ini = datetime.now().date()
        pilih = self.f_periode.get()
        dari = {"Hari ini": hari_ini, "7 hari": hari_ini - timedelta(days=6),
                "30 hari": hari_ini - timedelta(days=29),
                "Bulan ini": hari_ini.replace(day=1)}.get(pilih)
        return Laporan(self.app.manager, dari, hari_ini if dari else None)

    def _status(self):
        return {"Semua": None, "Aktif": Penyewaan.STATUS_AKTIF, "Selesai": Penyewaan.STATUS_SELESAI,
                "Batal": Penyewaan.STATUS_BATAL}[self.f_status.get()]

    def ekspor(self):
        lap, status = self._laporan(), self._status()
        path = filedialog.asksaveasfilename(
            title="Simpan laporan", defaultextension=".csv", filetypes=[("CSV", "*.csv")],
            initialfile=f"laporan_rentalgo_{datetime.now():%Y%m%d}.csv")
        if not path:
            return
        try:
            n = lap.ekspor_csv(path, status)
        except OSError as e:
            messagebox.showerror("Gagal menyimpan", str(e))
            return
        messagebox.showinfo("Berhasil", f"{n} transaksi diekspor ke:\n{path}")

    def _kartu_row(self, parent, data):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 10))
        for i, (nama, nilai, warna, sub) in enumerate(data):
            row.columnconfigure(i, weight=1, uniform="lap")
            c = card(row)
            c.grid(row=0, column=i, padx=5, sticky="nsew")
            tk.Frame(c, bg=warna, height=4).pack(fill="x")
            lbl(c, nama, 9, fg=MUTED).pack(anchor="w", padx=14, pady=(10, 0))
            lbl(c, str(nilai), 15, True).pack(anchor="w", padx=14)
            lbl(c, sub, 8, fg=MUTED).pack(anchor="w", padx=14, pady=(0, 10))

    def _bagian(self, judul_teks):
        box = card(self.area.inner)
        box.pack(fill="x", pady=(0, 12), padx=(0, 8))
        lbl(box, judul_teks, 12, True, bg=CARD).pack(anchor="w", padx=18, pady=(14, 8))
        return box

    def _bar(self, box, teks, nilai, total, warna=ACCENT):
        lbl(box, teks, 10, bg=CARD).pack(anchor="w", padx=18)
        trough = tk.Frame(box, bg=BG, height=10)
        trough.pack(fill="x", padx=18, pady=(3, 10))
        trough.pack_propagate(False)
        tk.Frame(trough, bg=warna).place(relx=0, rely=0, relwidth=min(1, nilai / (total or 1)), relheight=1)

    def _kosong(self, box, teks="Belum ada data pada periode ini."):
        lbl(box, teks, 10, fg=MUTED, bg=CARD).pack(anchor="w", padx=18, pady=(0, 14))

    # ----- isi halaman -----
    def refresh(self):
        self.area.clear()
        lap = self._laporan()
        st = lap.jumlah_per_status()
        inner = self.area.inner

        self._kartu_row(inner, [
            ("Pendapatan (sewa + denda)", rupiah(lap.pendapatan()), OK, "dari sewa selesai"),
            ("Uang masuk bersih", rupiah(lap.uang_masuk()), CYAN, "termasuk admin, setelah refund"),
            ("Total denda", rupiah(lap.total_denda()), DANGER, f"{lap.sewa_terlambat()} sewa terlambat sekarang"),
            ("Biaya admin bayar", rupiah(lap.total_biaya_admin()), WARN, "tidak termasuk pendapatan"),
            ("Total refund", rupiah(lap.total_refund()), ACCENT, f"{st['batal']} sewa batal"),
        ])
        self._kartu_row(inner, [
            ("Transaksi selesai", st["selesai"], OK, f"{st['aktif']} aktif  ·  {st['batal']} batal"),
            ("Rata-rata nilai sewa", rupiah(lap.rata_rata_nilai_transaksi()), CYAN, "per transaksi selesai"),
            ("Rata-rata durasi", f"{lap.rata_rata_durasi():.1f} hari".replace(".", ","), WARN, "per transaksi selesai"),
            ("Okupansi armada", f"{lap.tingkat_okupansi():.0f}%", ACCENT,
             f"{lap.total_kendaraan() - lap.kendaraan_tersedia()} dari {lap.total_kendaraan()} unit disewa"),
            ("Sewa dengan supir", lap.jumlah_dengan_supir(), CYAN, "tidak termasuk yang batal"),
        ])

        box = self._bagian("Pendapatan per Jenis Kendaraan")
        per = lap.pendapatan_per_jenis()
        if not per:
            self._kosong(box)
        for jenis, nilai in per.items():
            self._bar(box, f"{jenis}  ·  {rupiah(nilai)}", nilai, sum(per.values()))

        box = self._bagian("Uang Masuk per Metode Pembayaran")
        met = lap.pendapatan_per_metode()
        if not met:
            self._kosong(box)
        total_met = sum(d["uang_masuk"] for d in met.values())
        for nama, d in sorted(met.items(), key=lambda x: -x[1]["uang_masuk"]):
            persen = d["uang_masuk"] / total_met * 100 if total_met else 0
            self._bar(box, f"{nama}  ·  {d['transaksi']} transaksi  ·  {rupiah(d['uang_masuk'])}  ({persen:.0f}%)",
                      d["uang_masuk"], total_met, CYAN)

        box = self._bagian("Kendaraan Terlaris")
        top = lap.kendaraan_terlaris()
        if not top:
            self._kosong(box)
        for i, (merk, plat, n, uang) in enumerate(top, 1):
            self._bar(box, f"{i}. {merk} ({plat})  ·  {n}x disewa  ·  {rupiah(uang)}", n, top[0][2], OK)

        box = self._bagian("Pelanggan Teratas")
        top = lap.pelanggan_teratas()
        if not top:
            self._kosong(box)
        for i, (nama, n, uang) in enumerate(top, 1):
            self._bar(box, f"{i}. {nama}  ·  {n}x sewa  ·  {rupiah(uang)}", uang, top[0][2], WARN)

        box = self._bagian("Riwayat Transaksi")
        baris = lap.riwayat(self._status())
        if not baris:
            self._kosong(box, "Belum ada transaksi pada filter ini.")
            return
        wrap = tk.Frame(box, bg=CARD)
        wrap.pack(fill="x", padx=18, pady=(0, 14))
        nama_kolom = [k for k, _, _ in self.KOLOM_TABEL]
        tree = ttk.Treeview(wrap, columns=nama_kolom, show="headings", height=min(10, len(baris)))
        for k, lebar, rata in self.KOLOM_TABEL:
            tree.heading(k, text=k)
            tree.column(k, width=lebar, anchor=rata, stretch=False)
        uang = {"Biaya sewa", "Biaya admin", "Denda", "Refund", "Total dibayar"}
        for b in baris:
            tree.insert("", "end", values=[rupiah(b[k]) if k in uang else b[k] for k in nama_kolom])
        sy = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        wrap.columnconfigure(0, weight=1)
        lbl(box, f"{len(baris)} transaksi  ·  geser tabel ke kanan untuk kolom lainnya", 9, fg=MUTED,
            bg=CARD).pack(anchor="w", padx=18, pady=(0, 12))


# ---------------- Aplikasi utama ----------------
FILE_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rentalgo_data.json")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RentalGo - Sistem Rental Kendaraan")
        self.geometry("1150x700")
        self.minsize(980, 600)
        self.configure(bg=BG)
        peringatan = ""
        try:
            self.manager = RentalManager(file_data=FILE_DATA)
        except DataRusakError as e:
            cadangan = FILE_DATA + ".rusak"
            os.replace(FILE_DATA, cadangan)   # simpan file lama agar tidak hilang
            self.manager = RentalManager(file_data=FILE_DATA)
            peringatan = (f"{e}\n\nFile lama disimpan sebagai:\n{cadangan}\n"
                          "Aplikasi dimulai dengan data baru.")
        self._gaya()

        side = tk.Frame(self, bg=SIDEBAR, width=230)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        logo = tk.Frame(side, bg=SIDEBAR)
        logo.pack(anchor="w", padx=20, pady=(28, 28))
        lbl(logo, "🚘", 18, True, bg=SIDEBAR).pack(side="left")
        lbl(logo, "RentalGo", 18, True, bg=SIDEBAR).pack(side="left", padx=(8, 0))

        self.content = tk.Frame(self, bg=BG)
        self.content.pack(side="left", fill="both", expand=True, padx=28, pady=24)

        self.pages = {
            "Dashboard": DashboardPage(self.content, self),
            "Kendaraan": KendaraanPage(self.content, self),
            "Pelanggan": PelangganPage(self.content, self),
            "Penyewaan": PenyewaanPage(self.content, self),
            "Laporan": LaporanPage(self.content, self),
        }
        ikon = {"Dashboard": "📊", "Kendaraan": "🚗", "Pelanggan": "👥", "Penyewaan": "🧾", "Laporan": "📈"}
        self.nav = {}
        for nama in self.pages:
            b = tk.Label(side, text=f"  {ikon[nama]}   {nama}", anchor="w", bg=SIDEBAR, fg=TEXT,
                         font=(FONT, 11), padx=14, pady=10, cursor="hand2")
            b.pack(fill="x", padx=12, pady=2)
            b.bind("<Button-1>", lambda e, n=nama: self.tampil(n))
            b.bind("<Enter>", lambda e, n=nama: n != self.aktif and self.nav[n].config(bg=CARD_HOVER))
            b.bind("<Leave>", lambda e, n=nama: n != self.aktif and self.nav[n].config(bg=SIDEBAR))
            self.nav[nama] = b

        self.bind_all("<MouseWheel>", self._wheel)
        self.bind_all("<Button-4>", lambda e: self._scroll(e, -1))
        self.bind_all("<Button-5>", lambda e: self._scroll(e, 1))
        self.aktif = ""
        self.tampil("Dashboard")
        if peringatan:
            self.after(300, lambda: messagebox.showwarning("Data tidak terbaca", peringatan))

    def _gaya(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("TCombobox", fieldbackground=BG, background=CARD, foreground=TEXT,
                     arrowcolor=TEXT, bordercolor=BORDER, lightcolor=BG, darkcolor=BG,
                     selectbackground=BG, selectforeground=TEXT)
        st.map("TCombobox", fieldbackground=[("readonly", BG)], foreground=[("readonly", TEXT)])
        st.configure("Vertical.TScrollbar", background=CARD, troughcolor=BG, bordercolor=BG,
                     arrowcolor=MUTED, lightcolor=CARD, darkcolor=CARD)
        st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                     rowheight=26, borderwidth=0, font=(FONT, 9))
        st.configure("Treeview.Heading", background=BG, foreground=MUTED, relief="flat",
                     font=(FONT, 9, "bold"))
        st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
        st.map("Treeview.Heading", background=[("active", BG)])
        st.configure("Horizontal.TScrollbar", background=CARD, troughcolor=BG, bordercolor=BG,
                     arrowcolor=MUTED, lightcolor=CARD, darkcolor=CARD)
        self.option_add("*TCombobox*Listbox.background", CARD)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", ACCENT)

    def _wheel(self, e):
        self._scroll(e, -1 if e.delta > 0 else 1)

    def _scroll(self, e, arah):
        try:
            w = self.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError):
            return
        while w is not None:
            if isinstance(w, ScrollFrame):
                w.canvas.yview_scroll(arah * 2, "units")
                return
            w = w.master

    def tampil(self, nama):
        for p in self.pages.values():
            p.pack_forget()
        for n, b in self.nav.items():
            b.config(bg=ACCENT if n == nama else SIDEBAR)
        self.aktif = nama
        self.pages[nama].pack(fill="both", expand=True)
        self.pages[nama].refresh()

    def refresh_all(self):
        self.pages[self.aktif].refresh()
        if self.manager.galat_simpan:
            messagebox.showwarning("Data belum tersimpan",
                                   f"Perubahan terakhir gagal disimpan ke file:\n{self.manager.galat_simpan}")
            self.manager.galat_simpan = ""


if __name__ == "__main__":
    try:  # tampilan lebih tajam di Windows
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    App().mainloop()
