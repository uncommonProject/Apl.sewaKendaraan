"""Menyimpan dan memuat data rental ke/dari file JSON (stdlib)."""

import json
from pathlib import Path

from models.kendaraan import Mobil, Motor
from models.pembayaran import Pembayaran
from models.pelanggan import Pelanggan


def kendaraan_ke_dict(kendaraan):
    data = {"jenis": kendaraan.jenis(), "plat": kendaraan.plat,
            "merk": kendaraan.merk, "tarif": kendaraan.tarif_per_hari,
            "tersedia": kendaraan.tersedia}
    if isinstance(kendaraan, Mobil):
        data["tambahan"] = kendaraan.kapasitas
    else:
        data["tambahan"] = kendaraan.cc
    return data


def kendaraan_dari_dict(data):
    kelas = Mobil if data["jenis"] == "Mobil" else Motor
    kendaraan = kelas(data["plat"], data["merk"], data["tarif"], data["tambahan"])
    if not data.get("tersedia", True):
        kendaraan.sewakan()  # status diubah lewat method, bukan setter publik
    return kendaraan


def pelanggan_ke_dict(pelanggan):
    return {"id_pelanggan": pelanggan.id_pelanggan, "nama": pelanggan.nama,
            "nik": pelanggan.nik, "no_hp": pelanggan.no_hp,
            "alamat": pelanggan.alamat, "sim": pelanggan.sim}


def pelanggan_dari_dict(data):
    """Data lama tanpa identitas baru tetap bisa dimuat."""
    return Pelanggan(
        data["id_pelanggan"], data["nama"],
        nik=data.get("nik") or None,
        no_hp=data.get("no_hp") or None,
        alamat=data.get("alamat") or None,
        sim=data.get("sim") or None)


def pembayaran_ke_dict(pembayaran):
    if pembayaran is None:
        return None
    return {"metode": pembayaran.metode, "jumlah": pembayaran.jumlah,
            "tagihan": pembayaran.tagihan, "status": pembayaran.status}


def pembayaran_dari_dict(data):
    """Data transaksi lama tanpa pembayaran tetap bisa dimuat."""
    return Pembayaran(data["metode"], data["jumlah"], data["tagihan"],
                      status=data.get("status"))


def penyewaan_ke_dict(penyewaan):
    return {"plat": penyewaan.kendaraan.plat,
            "id_pelanggan": penyewaan.pelanggan.id_pelanggan,
            "hari": penyewaan.hari, "status": penyewaan.status,
            "tanggal_mulai": penyewaan.tanggal_mulai,
            "tanggal_kembali": penyewaan.tanggal_kembali,
            "keterlambatan": penyewaan.keterlambatan,
            "denda": penyewaan.denda,
            "pembayaran": pembayaran_ke_dict(penyewaan.pembayaran),
            "pembayaran_denda": pembayaran_ke_dict(penyewaan.pembayaran_denda)}


def muat(path):
    """Membaca JSON. Mengembalikan None jika file hilang atau rusak."""
    try:
        with open(path, encoding="utf-8") as berkas:
            data = json.load(berkas)
        if not all(k in data for k in ("kendaraan", "pelanggan", "transaksi")):
            return None
        return data
    except (OSError, ValueError, TypeError):
        return None


def simpan(path, data):
    """Menulis JSON. Mengembalikan True jika berhasil."""
    try:
        tujuan = Path(path)
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        with open(tujuan, "w", encoding="utf-8") as berkas:
            json.dump(data, berkas, indent=2, ensure_ascii=False)
        return True
    except OSError:
        return False
