"""Menyimpan dan memuat data rental ke/dari file JSON (stdlib).

Penyimpanan dibuat aman:
- penulisan atomik lewat file sementara lalu os.replace;
- backup otomatis file lama sebelum ditimpa;
- validasi struktur data sebelum ditulis;
- file rusak tidak pernah ditimpa diam-diam (status dilaporkan ke controller);
- setiap perubahan penting dicatat ke log.
"""

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from models.kendaraan import Mobil, Motor
from models.pembayaran import Pembayaran
from models.pelanggan import Pelanggan
from models.pengecualian import PenyimpananError
from models.pengguna import Pengguna

VERSI_DATA = 2
KUNCI_WAJIB = ("kendaraan", "pelanggan", "transaksi")
STATUS_OK = "ok"
STATUS_TIDAK_ADA = "tidak_ada"
STATUS_RUSAK = "rusak"
STATUS_TIDAK_VALID = "tidak_valid"


# ----------------------------- serialisasi model -----------------------------
def kendaraan_ke_dict(kendaraan):
    data = {"jenis": kendaraan.jenis(), "plat": kendaraan.plat,
            "merk": kendaraan.merk, "tarif": kendaraan.tarif_per_hari,
            "tersedia": kendaraan.tersedia,
            "foto": kendaraan.foto}
    if isinstance(kendaraan, Mobil):
        data["tambahan"] = kendaraan.kapasitas
    else:
        data["tambahan"] = kendaraan.cc
    return data


def kendaraan_dari_dict(data):
    kelas = Mobil if data["jenis"] == "Mobil" else Motor
    kendaraan = kelas(data["plat"], data["merk"], data["tarif"],
                      data["tambahan"], foto=data.get("foto"))
    if not data.get("tersedia", True):
        kendaraan.sewakan()  # status diubah lewat method, bukan setter publik
    return kendaraan


def pelanggan_ke_dict(pelanggan):
    return {"id_pelanggan": pelanggan.id_pelanggan, "nama": pelanggan.nama,
            "nik": pelanggan.nik, "no_hp": pelanggan.no_hp,
            "alamat": pelanggan.alamat, "sim": pelanggan.sim,
            "aktif": pelanggan.aktif}


def pelanggan_dari_dict(data):
    """Data lama tanpa identitas/status baru tetap bisa dimuat."""
    pelanggan = Pelanggan(
        data["id_pelanggan"], data["nama"],
        nik=data.get("nik") or None,
        no_hp=data.get("no_hp") or None,
        alamat=data.get("alamat") or None,
        sim=data.get("sim") or None)
    if data.get("aktif") is False:
        pelanggan.nonaktifkan()
    return pelanggan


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
            "biaya_sewa": penyewaan.biaya_sewa,
            "pembayaran": pembayaran_ke_dict(penyewaan.pembayaran),
            "pembayaran_denda": pembayaran_ke_dict(penyewaan.pembayaran_denda)}


def pengguna_ke_dict(pengguna):
    return pengguna.ke_dict()


def pengguna_dari_dict(data):
    return Pengguna.dari_dict(data)


# ------------------------------- baca/tulis --------------------------------
def validasi_struktur(data):
    """Mengembalikan daftar masalah; list kosong berarti struktur valid."""
    masalah = []
    if not isinstance(data, dict):
        return ["Isi file database bukan objek JSON."]
    for kunci in KUNCI_WAJIB:
        if kunci not in data:
            masalah.append(f"Kunci '{kunci}' tidak ditemukan.")
        elif not isinstance(data[kunci], list):
            masalah.append(f"Kunci '{kunci}' harus berupa list.")
    if "pengguna" in data and not isinstance(data["pengguna"], list):
        masalah.append("Kunci 'pengguna' harus berupa list.")
    return masalah


def migrasi(data):
    """Menambahkan field baru tanpa menghapus data lama.

    Mengembalikan (data, berubah). Data lama tetap kompatibel.
    """
    berubah = False
    if not isinstance(data, dict):
        return data, False
    if data.get("versi") != VERSI_DATA:
        data["versi"] = VERSI_DATA
        berubah = True
    if "pengguna" not in data:
        data["pengguna"] = []
        berubah = True
    for pelanggan in data.get("pelanggan", []):
        if isinstance(pelanggan, dict) and "aktif" not in pelanggan:
            pelanggan["aktif"] = True
            berubah = True
    for transaksi in data.get("transaksi", []):
        if not isinstance(transaksi, dict) or "biaya_sewa" in transaksi:
            continue
        # Pertahankan nilai historis dari tagihan pembayaran lama bila ada,
        # agar perubahan tarif kendaraan tidak mengubah riwayat.
        pembayaran = transaksi.get("pembayaran")
        if isinstance(pembayaran, dict) and pembayaran.get("tagihan") is not None:
            transaksi["biaya_sewa"] = round(float(pembayaran["tagihan"]), 2)
        berubah = True
    return data, berubah


def muat_detail(path):
    """Membaca JSON dan mengembalikan (data, status, pesan).

    status: ok / tidak_ada / rusak / tidak_valid.
    """
    tujuan = Path(path)
    if not tujuan.exists():
        return None, STATUS_TIDAK_ADA, "File database belum ada."
    try:
        with open(tujuan, encoding="utf-8") as berkas:
            data = json.load(berkas)
    except (OSError, ValueError, TypeError) as kesalahan:
        return None, STATUS_RUSAK, f"File database tidak dapat dibaca: {kesalahan}"
    masalah = validasi_struktur(data)
    if masalah:
        return None, STATUS_TIDAK_VALID, "; ".join(masalah)
    return data, STATUS_OK, ""


def muat(path):
    """Kompatibilitas lama: data valid atau None."""
    data, status, _ = muat_detail(path)
    return data if status == STATUS_OK else None


def _catat_log(path, pesan):
    """Mencatat perubahan data penting (best effort, tidak boleh mengganggu)."""
    try:
        tujuan = Path(path).resolve().parent / "riwayat_perubahan.log"
        with open(tujuan, "a", encoding="utf-8") as berkas:
            berkas.write(f"{datetime.now().isoformat(timespec='seconds')} | {pesan}\n")
    except OSError:
        pass


def buat_backup(path):
    """Membuat backup rolling (.bak) dan backup bertanggal.

    Tidak melempar error agar kegagalan backup tidak membatalkan penyimpanan,
    tetapi mengembalikan path backup atau None.
    """
    sumber = Path(path)
    if not sumber.exists():
        return None
    try:
        cadangan = sumber.with_suffix(sumber.suffix + ".bak")
        shutil.copy2(sumber, cadangan)
        folder = sumber.resolve().parent / "backups"
        folder.mkdir(parents=True, exist_ok=True)
        stempel = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        bertanggal = folder / f"{sumber.stem}_{stempel}{sumber.suffix}"
        shutil.copy2(sumber, bertanggal)
        _pangkas_backup(folder, sumber.stem, maksimal=20)
        return cadangan
    except OSError:
        return None


def _pangkas_backup(folder, awalan, maksimal=20):
    try:
        berkas = sorted(folder.glob(f"{awalan}_*"), key=lambda p: p.stat().st_mtime)
        for lama in berkas[:-maksimal]:
            lama.unlink(missing_ok=True)
    except OSError:
        pass


def simpan(path, data):
    """Menulis JSON secara atomik. Melempar PenyimpananError jika gagal."""
    masalah = validasi_struktur(data)
    if masalah:
        raise PenyimpananError("Struktur data tidak valid: " + "; ".join(masalah))
    tujuan = Path(path)
    try:
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        buat_backup(tujuan)
        berkas_sementara = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", delete=False,
            dir=str(tujuan.parent), prefix=".data_", suffix=".tmp")
        try:
            with berkas_sementara as berkas:
                json.dump(data, berkas, indent=2, ensure_ascii=False)
                berkas.flush()
                os.fsync(berkas.fileno())
            os.replace(berkas_sementara.name, tujuan)
        except Exception:
            try:
                os.unlink(berkas_sementara.name)
            except OSError:
                pass
            raise
        return True
    except PenyimpananError:
        raise
    except OSError as kesalahan:
        raise PenyimpananError(f"Gagal menyimpan database: {kesalahan}") from kesalahan
