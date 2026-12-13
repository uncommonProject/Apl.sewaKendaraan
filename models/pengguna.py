"""Model akun pengguna (admin dan pelanggan).

Password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak.
Tidak pernah menyimpan password dalam bentuk teks biasa.
"""

import hashlib
import hmac
import os
import re
import secrets

from models.pengecualian import AutentikasiError


class Pengguna:
    """Akun untuk login. Satu akun memiliki tepat satu peran."""

    PERAN_ADMIN = "admin"
    PERAN_PELANGGAN = "pelanggan"
    PERAN = (PERAN_ADMIN, PERAN_PELANGGAN)

    ALGORITMA = "pbkdf2_sha256"
    ITERASI = 240_000
    MIN_PANJANG_PASSWORD = 6
    POLA_USERNAME = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")

    def __init__(self, username, password_hash, peran, id_pelanggan=None,
                 nama=None, aktif=True, dibuat=None):
        if peran not in self.PERAN:
            raise ValueError("Peran pengguna tidak dikenal.")
        username = str(username or "").strip().lower()
        if not self.POLA_USERNAME.fullmatch(username):
            raise ValueError(
                "Username 3-32 karakter, hanya huruf, angka, titik, garis bawah, atau minus.")
        if not password_hash:
            raise ValueError("Hash password tidak boleh kosong.")
        self._username = username
        self._password_hash = str(password_hash)
        self._peran = peran
        self._id_pelanggan = str(id_pelanggan).strip() if id_pelanggan else None
        self._nama = str(nama).strip() if nama else username
        self._aktif = bool(aktif)
        self._dibuat = dibuat or ""

    # --- pembuatan akun ---
    @classmethod
    def buat(cls, username, password, peran, id_pelanggan=None, nama=None):
        cls._validasi_password_baru(password)
        return cls(username, cls.hash_password(password), peran,
                   id_pelanggan=id_pelanggan, nama=nama)

    @classmethod
    def _validasi_password_baru(cls, password):
        if password is None or len(str(password)) < cls.MIN_PANJANG_PASSWORD:
            raise AutentikasiError(
                f"Password minimal {cls.MIN_PANJANG_PASSWORD} karakter.")
        if str(password).strip() != str(password):
            raise AutentikasiError("Password tidak boleh diawali/diakhiri spasi.")

    @classmethod
    def hash_password(cls, password, salt=None, iterasi=None):
        salt = salt or secrets.token_hex(16)
        iterasi = iterasi or cls.ITERASI
        digest = hashlib.pbkdf2_hmac(
            "sha256", str(password).encode("utf-8"),
            bytes.fromhex(salt), iterasi)
        return f"{cls.ALGORITMA}${iterasi}${salt}${digest.hex()}"

    @staticmethod
    def _urai_hash(teks):
        try:
            algoritma, iterasi, salt, digest = str(teks).split("$", 3)
            return algoritma, int(iterasi), salt, digest
        except (ValueError, TypeError):
            return None

    def cek_password(self, password):
        """Membandingkan password dengan hash secara constant-time."""
        urai = self._urai_hash(self._password_hash)
        if urai is None:
            return False
        algoritma, iterasi, salt, digest = urai
        if algoritma != self.ALGORITMA:
            return False
        try:
            kandidat = hashlib.pbkdf2_hmac(
                "sha256", str(password).encode("utf-8"),
                bytes.fromhex(salt), iterasi).hex()
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(kandidat, digest)

    def ubah_password(self, lama, baru, konfirmasi=None):
        if not self.cek_password(lama):
            raise AutentikasiError("Password lama tidak sesuai.")
        if konfirmasi is not None and baru != konfirmasi:
            raise AutentikasiError("Konfirmasi password baru tidak sama.")
        self._validasi_password_baru(baru)
        if self.cek_password(baru):
            raise AutentikasiError("Password baru harus berbeda dari password lama.")
        self._password_hash = self.hash_password(baru)
        return True

    def reset_password(self, baru, konfirmasi=None):
        """Reset password oleh admin (tanpa meminta password lama)."""
        if konfirmasi is not None and baru != konfirmasi:
            raise AutentikasiError("Konfirmasi password baru tidak sama.")
        self._validasi_password_baru(baru)
        self._password_hash = self.hash_password(baru)
        return True

    # --- properti ---
    @property
    def username(self):
        return self._username

    @property
    def peran(self):
        return self._peran

    @property
    def id_pelanggan(self):
        return self._id_pelanggan

    @property
    def nama(self):
        return self._nama

    @property
    def aktif(self):
        return self._aktif

    @property
    def dibuat(self):
        return self._dibuat

    @property
    def admin(self):
        return self._peran == self.PERAN_ADMIN

    def nonaktifkan(self):
        self._aktif = False

    def aktifkan(self):
        self._aktif = True

    def ubah_nama(self, nama):
        teks = str(nama or "").strip()
        if teks:
            self._nama = teks

    def tautkan_pelanggan(self, id_pelanggan):
        self._id_pelanggan = str(id_pelanggan).strip() if id_pelanggan else None

    # --- serialisasi ---
    def ke_dict(self):
        return {
            "username": self._username,
            "password_hash": self._password_hash,
            "peran": self._peran,
            "id_pelanggan": self._id_pelanggan,
            "nama": self._nama,
            "aktif": self._aktif,
            "dibuat": self._dibuat,
        }

    @classmethod
    def dari_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Data pengguna tidak valid.")
        return cls(
            data.get("username"), data.get("password_hash"),
            data.get("peran") or cls.PERAN_PELANGGAN,
            id_pelanggan=data.get("id_pelanggan"),
            nama=data.get("nama"),
            aktif=data.get("aktif", True),
            dibuat=data.get("dibuat"))

    def __str__(self):
        return f"{self._username} ({self._peran})"

    def __repr__(self):
        return (f"Pengguna(username={self._username!r}, peran={self._peran!r}, "
                f"id_pelanggan={self._id_pelanggan!r})")


def password_dari_environment(nama="RENTAL_ADMIN_PASSWORD", bawaan="admin123"):
    """Password admin awal dari environment (lebih aman daripada hardcode)."""
    return os.environ.get(nama) or bawaan
