"""Controller: menghubungkan tampilan (views) dengan class model.

Lapisan ini juga menjadi tempat pemeriksaan autentikasi dan otorisasi.
View hanya menampilkan; aturan hak akses tetap ditegakkan di sini.
"""

from datetime import date, datetime

from database import penyimpanan
from database.seed import data_awal
from models.kendaraan import Mobil, Motor, TarifTidakValidError
from models.laporan import Laporan, DataLaporanKosongError  # noqa: F401
from models.pembayaran import Pembayaran
from models.pelanggan import Pelanggan, PelangganTidakTerdaftarError
from models.pengecualian import (
    AksesDitolakError,
    AkunNonaktifError,
    AutentikasiError,
    JumlahBayarKurangError,
    KendaraanTidakDisewaError,
    KendaraanTidakTersediaError,
    PenyimpananError,
    RentalError,
    TanggalKembaliTidakValidError,
)
from models.pengguna import Pengguna, password_dari_environment
from models.penyewaan import Penyewaan

# Semua kesalahan yang boleh ditampilkan ke pengguna sebagai pesan
KESALAHAN = (RentalError, ValueError)

JENIS_KENDARAAN = {"Mobil": Mobil, "Motor": Motor}
STATUS_AKTIF_BERSAMA = (Penyewaan.STATUS_AKTIF, Penyewaan.STATUS_MENUNGGU)


class RentalController:
    """Mengelola kendaraan, pelanggan, akun, penyewaan, dan laporan."""

    def __init__(self, path=None, pengguna=None):
        """Path file JSON; None berarti data hanya disimpan di memori."""
        self._path = path
        self._kendaraan = data_awal()
        self._laporan = Laporan()
        self._pelanggan = {}
        self._pengguna = {}
        self._pelaku = pengguna
        self._error_terakhir = None
        if path:
            self._muat_data()
        else:
            self._pastikan_admin_awal()

    # =========================== sesi & otorisasi ===========================
    @property
    def pelaku(self):
        return self._pelaku

    @property
    def error_terakhir(self):
        return self._error_terakhir

    def set_pelaku(self, pengguna):
        """Menetapkan pengguna yang sedang login untuk pemeriksaan hak akses."""
        self._pelaku = pengguna
        return self

    def _pastikan_admin(self):
        if self._pelaku is not None and not self._pelaku.admin:
            raise AksesDitolakError(
                "Akses ditolak: fitur ini hanya untuk admin.")

    def _id_pelanggan_aktif(self, id_pelanggan=None):
        """Pelanggan hanya boleh memakai ID miliknya sendiri."""
        if self._pelaku is not None and not self._pelaku.admin:
            if not self._pelaku.id_pelanggan:
                raise AksesDitolakError(
                    "Akun ini belum terhubung dengan data pelanggan.")
            if (id_pelanggan is not None
                    and str(id_pelanggan).strip() != self._pelaku.id_pelanggan):
                raise AksesDitolakError(
                    "Anda tidak berhak mengakses data pelanggan lain.")
            return self._pelaku.id_pelanggan
        if id_pelanggan is None:
            raise ValueError("ID pelanggan wajib diisi.")
        return str(id_pelanggan).strip()

    def _milik_sendiri_atau_admin(self, id_pelanggan):
        if self._pelaku is not None and not self._pelaku.admin:
            if str(id_pelanggan) != self._pelaku.id_pelanggan:
                raise AksesDitolakError(
                    "Anda tidak berhak mengakses data pelanggan lain.")

    # ============================== autentikasi =============================
    def login(self, username, password):
        kunci = str(username or "").strip().lower()
        pengguna = self._pengguna.get(kunci)
        if pengguna is None or not pengguna.cek_password(password or ""):
            raise AutentikasiError("Username atau password salah.")
        if not pengguna.aktif:
            raise AkunNonaktifError(
                "Akun ini dinonaktifkan. Hubungi admin untuk mengaktifkan kembali.")
        return pengguna

    def cari_pengguna(self, username):
        kunci = str(username or "").strip().lower()
        pengguna = self._pengguna.get(kunci)
        if pengguna is None:
            raise AutentikasiError("Sesi tidak valid. Silakan login kembali.")
        return pengguna

    def registrasi_pelanggan(self, id_pelanggan, nama, nik, no_hp, alamat, sim,
                             username, password, konfirmasi):
        """Membuat data pelanggan sekaligus akun login (peran pelanggan)."""
        if password != konfirmasi:
            raise AutentikasiError("Konfirmasi password tidak sama.")
        id_pelanggan = str(id_pelanggan or "").strip()
        username = str(username or "").strip().lower()
        if not id_pelanggan:
            raise ValueError("ID pelanggan wajib diisi.")
        if id_pelanggan in self._pelanggan:
            raise ValueError(f"ID {id_pelanggan} sudah terdaftar.")
        if username in self._pengguna:
            raise AutentikasiError("Username sudah dipakai. Pilih username lain.")
        self._cek_nik_unik(nik)
        pelanggan = Pelanggan(id_pelanggan, nama, nik, no_hp, alamat, sim)
        pengguna = Pengguna.buat(
            username, password, Pengguna.PERAN_PELANGGAN,
            id_pelanggan=pelanggan.id_pelanggan, nama=pelanggan.nama)
        pelanggan.tandai_terdaftar()
        self._pelanggan[pelanggan.id_pelanggan] = pelanggan
        self._pengguna[pengguna.username] = pengguna
        self._simpan()
        self._catat(f"Registrasi pelanggan baru: {pelanggan.id_pelanggan}")
        return pengguna

    def buat_akun_pelanggan(self, id_pelanggan, username, password, konfirmasi):
        """Admin membuatkan akun untuk pelanggan lama yang belum punya akun."""
        self._pastikan_admin()
        pelanggan = self.cari_pelanggan(id_pelanggan)
        if self.punya_akun_pelanggan(pelanggan.id_pelanggan):
            raise AutentikasiError("Pelanggan ini sudah memiliki akun.")
        if password != konfirmasi:
            raise AutentikasiError("Konfirmasi password tidak sama.")
        username = str(username or "").strip().lower()
        if username in self._pengguna:
            raise AutentikasiError("Username sudah dipakai.")
        pengguna = Pengguna.buat(
            username, password, Pengguna.PERAN_PELANGGAN,
            id_pelanggan=pelanggan.id_pelanggan, nama=pelanggan.nama)
        self._pengguna[pengguna.username] = pengguna
        self._simpan()
        self._catat(f"Akun dibuat untuk pelanggan {pelanggan.id_pelanggan}")
        return pengguna

    def punya_akun_pelanggan(self, id_pelanggan):
        return any(p.id_pelanggan == str(id_pelanggan)
                   for p in self._pengguna.values())

    def akun_pelanggan(self, id_pelanggan):
        for pengguna in self._pengguna.values():
            if pengguna.id_pelanggan == str(id_pelanggan):
                return pengguna
        return None

    def ubah_password_saya(self, lama, baru, konfirmasi):
        if self._pelaku is None:
            raise AutentikasiError("Anda harus login terlebih dahulu.")
        self._pelaku.ubah_password(lama, baru, konfirmasi)
        self._simpan()
        self._catat(f"Password diubah: {self._pelaku.username}")
        return True

    def reset_password_pelanggan(self, id_pelanggan, baru, konfirmasi):
        self._pastikan_admin()
        pengguna = self.akun_pelanggan(id_pelanggan)
        if pengguna is None:
            raise AutentikasiError("Pelanggan ini belum memiliki akun.")
        pengguna.reset_password(baru, konfirmasi)
        self._simpan()
        self._catat(f"Password direset admin: {pengguna.username}")
        return True

    # =============================== kendaraan ==============================
    def daftar_kendaraan(self):
        return list(self._kendaraan)

    def daftar_kendaraan_tersedia(self):
        return [k for k in self._kendaraan if k.tersedia]

    def kendaraan_disewa(self):
        return [k for k in self._kendaraan if not k.tersedia]

    def cari_kendaraan(self, plat):
        return self._cari_kendaraan_plat(plat)

    def tambah_kendaraan(self, jenis, plat, merk, tarif, tambahan, foto=None):
        self._pastikan_admin()
        kelas = JENIS_KENDARAAN.get(jenis)
        if kelas is None:
            raise ValueError("Jenis kendaraan tidak dikenal.")
        kendaraan = kelas(plat, merk, tarif, tambahan, foto=foto)
        if any(k.plat.lower() == kendaraan.plat.lower() for k in self._kendaraan):
            raise ValueError(f"Plat {kendaraan.plat} sudah terdaftar.")
        self._kendaraan.append(kendaraan)
        self._simpan()
        self._catat(f"Tambah kendaraan: {kendaraan.plat}")
        return kendaraan

    def edit_kendaraan(self, plat_lama, jenis, plat, merk, tarif, tambahan,
                       tersedia=None, foto=None):
        """Mengubah data kendaraan. Riwayat transaksi selalu dilindungi."""
        self._pastikan_admin()
        lama = self._cari_kendaraan_plat(plat_lama)
        plat_baru = str(plat or "").strip()
        merk_baru = str(merk or "").strip()
        punya_riwayat = any(t.kendaraan.plat == lama.plat
                            for t in self._laporan.semua())
        transaksi_aktif = self.cari_transaksi_aktif(lama)
        if plat_baru.lower() != lama.plat.lower() and punya_riwayat:
            raise ValueError(
                "Plat tidak dapat diubah karena kendaraan memiliki riwayat transaksi.")
        if jenis != lama.jenis() and punya_riwayat:
            raise ValueError(
                "Jenis kendaraan tidak dapat diubah karena memiliki riwayat transaksi.")
        if any(k is not lama and k.plat.lower() == plat_baru.lower()
               for k in self._kendaraan):
            raise ValueError(f"Plat {plat_baru} sudah terdaftar.")
        if transaksi_aktif is not None and tersedia is True:
            raise ValueError(
                "Kendaraan sedang disewa; selesaikan pengembalian sebelum "
                "menjadikannya tersedia.")

        if jenis == lama.jenis():
            lama.ubah_identitas(plat_baru, merk_baru)
            lama.tarif_per_hari = tarif
            if jenis == "Mobil":
                lama.kapasitas = int(tambahan)
            else:
                lama.cc = int(tambahan)
            kendaraan = lama
        else:
            kelas = JENIS_KENDARAAN.get(jenis)
            if kelas is None:
                raise ValueError("Jenis kendaraan tidak dikenal.")
            kendaraan = kelas(plat_baru, merk_baru, tarif, int(tambahan),
                              foto=lama.foto)
            if not lama.tersedia:
                kendaraan.sewakan()
            indeks = self._kendaraan.index(lama)
            self._kendaraan[indeks] = kendaraan

        if tersedia is not None and transaksi_aktif is None:
            if tersedia and not kendaraan.tersedia:
                kendaraan.kembalikan()
            elif not tersedia and kendaraan.tersedia:
                kendaraan.sewakan()
        if foto:
            kendaraan.ubah_foto(foto)
        self._simpan()
        self._catat(f"Edit kendaraan: {lama.plat} -> {kendaraan.plat}")
        return kendaraan

    def hapus_kendaraan(self, plat):
        self._pastikan_admin()
        kendaraan = self._cari_kendaraan_plat(plat)
        if not kendaraan.tersedia:
            raise ValueError(
                f"{kendaraan.merk} ({kendaraan.plat}) sedang disewa dan tidak "
                "boleh dihapus.")
        if any(t.kendaraan.plat == kendaraan.plat
               for t in self._laporan.semua()):
            raise ValueError(
                f"{kendaraan.merk} ({kendaraan.plat}) memiliki riwayat transaksi "
                "sehingga tidak boleh dihapus.")
        self._kendaraan.remove(kendaraan)
        self._simpan()
        self._catat(f"Hapus kendaraan: {kendaraan.plat}")
        return kendaraan

    # =============================== pelanggan ==============================
    def daftar_pelanggan(self):
        if self._pelaku is not None and not self._pelaku.admin:
            try:
                return [self.pelanggan_saya()]
            except RentalError:
                return []
        return list(self._pelanggan.values())

    def cari_pelanggan(self, id_pelanggan=None):
        """Mengambil pelanggan; pelanggan hanya bisa mengakses dirinya sendiri."""
        kunci = self._id_pelanggan_aktif(id_pelanggan)
        try:
            return self._pelanggan[kunci]
        except KeyError:
            raise PelangganTidakTerdaftarError(
                f"Pelanggan dengan ID {kunci} belum terdaftar.")

    def pelanggan_saya(self):
        if self._pelaku is None or not self._pelaku.id_pelanggan:
            raise AutentikasiError("Akun ini belum terhubung dengan data pelanggan.")
        return self.cari_pelanggan(self._pelaku.id_pelanggan)

    def _cek_nik_unik(self, nik, kecuali_id=None):
        teks = str(nik or "").strip()
        if not teks:
            return
        for pelanggan in self._pelanggan.values():
            if pelanggan.id_pelanggan == kecuali_id:
                continue
            if pelanggan.nik and pelanggan.nik == teks:
                raise ValueError("NIK sudah terdaftar pada pelanggan lain.")

    def daftarkan_pelanggan(self, id_pelanggan, nama, nik=None, no_hp=None,
                            alamat=None, sim=None):
        """Kompatibilitas lama: menambah data pelanggan tanpa akun login."""
        pelanggan = Pelanggan(id_pelanggan, nama, nik, no_hp, alamat, sim)
        if pelanggan.id_pelanggan in self._pelanggan:
            raise ValueError(f"ID {pelanggan.id_pelanggan} sudah terdaftar.")
        self._cek_nik_unik(pelanggan.nik)
        pelanggan.tandai_terdaftar()
        self._pelanggan[pelanggan.id_pelanggan] = pelanggan
        self._simpan()
        self._catat(f"Tambah pelanggan: {pelanggan.id_pelanggan}")
        return pelanggan

    def tambah_pelanggan_admin(self, id_pelanggan, nama, nik, no_hp, alamat, sim,
                               username=None, password=None, konfirmasi=None):
        """Admin menambah pelanggan, opsional sekaligus membuat akun login."""
        self._pastikan_admin()
        pelanggan = self.daftarkan_pelanggan(
            id_pelanggan, nama, nik=nik, no_hp=no_hp, alamat=alamat, sim=sim)
        if username or password:
            try:
                self.buat_akun_pelanggan(
                    pelanggan.id_pelanggan, username, password or "", konfirmasi or "")
            except RentalError:
                # Batalkan data pelanggan bila pembuatan akun gagal.
                self._pelanggan.pop(pelanggan.id_pelanggan, None)
                self._simpan()
                raise
        return pelanggan

    def edit_pelanggan(self, id_pelanggan, nama=None, nik=None, no_hp=None,
                       alamat=None, sim=None, aktif=None):
        self._pastikan_admin()
        pelanggan = self.cari_pelanggan(id_pelanggan)
        nik_baru = None if nik is None else str(nik).strip()
        if nik_baru:
            self._cek_nik_unik(nik_baru, kecuali_id=pelanggan.id_pelanggan)
        pelanggan.ubah_identitas(nama, nik_baru, no_hp, alamat, sim)
        if aktif is not None:
            pelanggan.aktifkan() if aktif else pelanggan.nonaktifkan()
        akun = self.akun_pelanggan(pelanggan.id_pelanggan)
        if akun is not None:
            akun.ubah_nama(pelanggan.nama)
        self._simpan()
        self._catat(f"Edit pelanggan: {pelanggan.id_pelanggan}")
        return pelanggan

    def ubah_profil_saya(self, nama, nik, no_hp, alamat, sim):
        if self._pelaku is None or not self._pelaku.id_pelanggan:
            raise AutentikasiError("Akun ini belum terhubung dengan data pelanggan.")
        pelanggan = self.pelanggan_saya()
        nik_baru = str(nik or "").strip()
        if nik_baru:
            self._cek_nik_unik(nik_baru, kecuali_id=pelanggan.id_pelanggan)
        pelanggan.ubah_identitas(nama, nik_baru, no_hp, alamat, sim)
        if self._pelaku:
            self._pelaku.ubah_nama(pelanggan.nama)
        self._simpan()
        self._catat(f"Pelanggan mengubah profil: {pelanggan.id_pelanggan}")
        return pelanggan

    def hapus_pelanggan(self, id_pelanggan):
        """Hapus pelanggan tanpa riwayat; nonaktifkan jika punya riwayat."""
        self._pastikan_admin()
        pelanggan = self.cari_pelanggan(id_pelanggan)
        transaksi = [t for t in self._laporan.semua()
                     if t.pelanggan.id_pelanggan == pelanggan.id_pelanggan]
        if any(t.status in STATUS_AKTIF_BERSAMA for t in transaksi):
            raise ValueError(
                "Pelanggan masih memiliki transaksi aktif atau pengajuan. "
                "Selesaikan transaksi terlebih dahulu.")
        akun = self.akun_pelanggan(pelanggan.id_pelanggan)
        if transaksi:
            pelanggan.nonaktifkan()
            if akun is not None:
                akun.nonaktifkan()
            self._simpan()
            self._catat(f"Nonaktifkan pelanggan: {pelanggan.id_pelanggan}")
            return "nonaktif", (
                f"{pelanggan.nama} dinonaktifkan (riwayat transaksi tetap aman).")
        self._pelanggan.pop(pelanggan.id_pelanggan, None)
        if akun is not None:
            self._pengguna.pop(akun.username, None)
        self._simpan()
        self._catat(f"Hapus pelanggan: {pelanggan.id_pelanggan}")
        return "hapus", f"{pelanggan.nama} berhasil dihapus."

    def ubah_status_pelanggan(self, id_pelanggan, aktif):
        self._pastikan_admin()
        pelanggan = self.cari_pelanggan(id_pelanggan)
        pelanggan.aktifkan() if aktif else pelanggan.nonaktifkan()
        akun = self.akun_pelanggan(pelanggan.id_pelanggan)
        if akun is not None:
            akun.aktifkan() if aktif else akun.nonaktifkan()
        self._simpan()
        self._catat(
            f"{'Aktifkan' if aktif else 'Nonaktifkan'} pelanggan: "
            f"{pelanggan.id_pelanggan}")
        return pelanggan

    def riwayat_pelanggan(self, id_pelanggan=None):
        kunci = self._id_pelanggan_aktif(id_pelanggan)
        self._milik_sendiri_atau_admin(kunci)
        return [t for t in self._laporan.semua()
                if t.pelanggan.id_pelanggan == kunci]

    # =============================== penyewaan ==============================
    def cari_transaksi_aktif(self, kendaraan):
        return self._laporan.cari_transaksi_aktif(kendaraan)

    def transaksi_pelanggan(self, id_pelanggan=None):
        return self.riwayat_pelanggan(id_pelanggan)

    def pengajuan_menunggu(self):
        return [t for t in self._laporan.semua()
                if t.status == Penyewaan.STATUS_MENUNGGU]

    def _validasi_kendaraan_bisa_diajukan(self, kendaraan):
        if not kendaraan.tersedia:
            raise KendaraanTidakTersediaError(
                f"{kendaraan.merk} ({kendaraan.plat}) sedang disewa.")
        if self.cari_transaksi_aktif(kendaraan) is not None:
            raise KendaraanTidakTersediaError(
                f"{kendaraan.merk} ({kendaraan.plat}) sedang disewa.")
        if any(t.kendaraan is kendaraan
               and t.status == Penyewaan.STATUS_MENUNGGU
               for t in self._laporan.semua()):
            raise RentalError(
                f"{kendaraan.merk} ({kendaraan.plat}) sudah memiliki pengajuan "
                "yang menunggu persetujuan.")

    @staticmethod
    def hitung_hari(tanggal_mulai, tanggal_kembali):
        mulai = tanggal_mulai if isinstance(tanggal_mulai, date) else \
            date.fromisoformat(str(tanggal_mulai)[:10])
        kembali = tanggal_kembali if isinstance(tanggal_kembali, date) else \
            date.fromisoformat(str(tanggal_kembali)[:10])
        if kembali < mulai:
            raise TanggalKembaliTidakValidError(
                "Tanggal pengembalian tidak boleh lebih awal dari tanggal mulai.")
        return max(1, (kembali - mulai).days)

    def proses_sewa(self, id_pelanggan, kendaraan, hari, metode_bayar=None,
                    jumlah_bayar=None, tanggal_mulai=None):
        """Admin memproses sewa langsung (pelanggan sudah membayar di kasir)."""
        self._pastikan_admin()
        pelanggan = self.cari_pelanggan(id_pelanggan)
        if not pelanggan.aktif:
            raise ValueError("Pelanggan sedang dinonaktifkan.")
        tagihan = kendaraan.hitung_biaya(hari)
        metode = metode_bayar or Pembayaran.METODE_TUNAI
        bayar = tagihan if jumlah_bayar is None else jumlah_bayar
        pembayaran = Pembayaran(metode, bayar, tagihan).proses()
        transaksi = Penyewaan(kendaraan, pelanggan, hari,
                              tanggal_mulai=tanggal_mulai,
                              pembayaran=pembayaran)
        transaksi.proses()
        self._laporan.tambah(transaksi)
        self._simpan()
        self._catat(f"Sewa langsung: {pelanggan.id_pelanggan} - {kendaraan.plat}")
        return self._laporan.cetak_struk(transaksi)

    def ajukan_pengajuan(self, id_pelanggan, kendaraan, hari,
                         metode_bayar=None, jumlah_bayar=None, tanggal_mulai=None):
        """Pelanggan mengajukan sewa; status menunggu persetujuan admin."""
        kunci = self._id_pelanggan_aktif(id_pelanggan)
        pelanggan = self.cari_pelanggan(kunci)
        if not pelanggan.aktif:
            raise ValueError("Akun pelanggan sedang dinonaktifkan.")
        self._validasi_kendaraan_bisa_diajukan(kendaraan)
        tagihan = kendaraan.hitung_biaya(hari)
        metode = metode_bayar or Pembayaran.METODE_TUNAI
        bayar = tagihan if jumlah_bayar is None else jumlah_bayar
        if bayar < tagihan:
            raise JumlahBayarKurangError(
                f"Jumlah bayar Rp{bayar:,.0f} kurang dari tagihan "
                f"Rp{tagihan:,.0f}.")
        pembayaran = Pembayaran(metode, bayar, tagihan)
        transaksi = Penyewaan(kendaraan, pelanggan, hari,
                              tanggal_mulai=tanggal_mulai,
                              status=Penyewaan.STATUS_MENUNGGU,
                              pembayaran=pembayaran)
        self._laporan.tambah(transaksi)
        self._simpan()
        self._catat(f"Pengajuan sewa: {pelanggan.id_pelanggan} - {kendaraan.plat}")
        return transaksi

    def ajukan_pengajuan_pelanggan(self, kendaraan, tanggal_mulai,
                                   tanggal_kembali, metode_bayar=None,
                                   jumlah_bayar=None):
        pelanggan = self.pelanggan_saya()
        if not pelanggan.aktif:
            raise ValueError("Akun pelanggan sedang dinonaktifkan.")
        mulai = (tanggal_mulai if isinstance(tanggal_mulai, date)
                 else date.fromisoformat(str(tanggal_mulai)[:10]))
        if mulai < date.today():
            raise TanggalKembaliTidakValidError(
                "Tanggal mulai sewa tidak boleh di masa lalu.")
        hari = self.hitung_hari(mulai, tanggal_kembali)
        return self.ajukan_pengajuan(
            pelanggan.id_pelanggan, kendaraan, hari,
            metode_bayar=metode_bayar, jumlah_bayar=jumlah_bayar,
            tanggal_mulai=mulai.isoformat())

    def ubah_jadwal_pengajuan(self, transaksi, tanggal_mulai, hari):
        self._pastikan_admin()
        if transaksi.status not in (Penyewaan.STATUS_MENUNGGU,
                                    Penyewaan.STATUS_AKTIF):
            raise RentalError("Jadwal hanya bisa diubah untuk pengajuan/transaksi aktif.")
        transaksi.ubah_jadwal(tanggal_mulai, hari)
        self._simpan()
        self._catat(f"Ubah jadwal: {transaksi.pelanggan.id_pelanggan} - "
                    f"{transaksi.kendaraan.plat}")
        return transaksi

    def setujui_pengajuan(self, transaksi):
        self._pastikan_admin()
        if transaksi.status != Penyewaan.STATUS_MENUNGGU:
            raise RentalError("Transaksi ini bukan pengajuan sewa.")
        if not transaksi.kendaraan.tersedia:
            raise KendaraanTidakTersediaError(
                f"{transaksi.kendaraan.merk} ({transaksi.kendaraan.plat}) "
                "sudah tidak tersedia.")
        if (self.cari_transaksi_aktif(transaksi.kendaraan) is not None
                and self.cari_transaksi_aktif(transaksi.kendaraan) is not transaksi):
            raise KendaraanTidakTersediaError(
                f"{transaksi.kendaraan.merk} ({transaksi.kendaraan.plat}) "
                "sedang disewa.")
        if (transaksi.pembayaran is not None
                and transaksi.pembayaran.status != Pembayaran.STATUS_LUNAS):
            transaksi.pembayaran.proses()
        transaksi.setujui()
        self._simpan()
        self._catat(f"Setujui pengajuan: {transaksi.pelanggan.id_pelanggan} - "
                    f"{transaksi.kendaraan.plat}")
        return self._laporan.cetak_struk(transaksi)

    def tolak_pengajuan(self, transaksi):
        self._pastikan_admin()
        if transaksi.status != Penyewaan.STATUS_MENUNGGU:
            raise RentalError("Transaksi ini bukan pengajuan sewa.")
        transaksi.tolak()
        self._simpan()
        self._catat(f"Tolak pengajuan: {transaksi.pelanggan.id_pelanggan} - "
                    f"{transaksi.kendaraan.plat}")
        return "Pengajuan sewa ditolak."

    def kembalikan(self, kendaraan, tanggal_kembali=None):
        self._pastikan_admin()
        transaksi = self.cari_transaksi_aktif(kendaraan)
        if transaksi is None:
            raise KendaraanTidakDisewaError(
                f"{kendaraan.merk} ({kendaraan.plat}) tidak sedang disewa.")
        transaksi.selesaikan(tanggal_kembali)
        self._simpan()
        self._catat(f"Pengembalian: {kendaraan.plat}")
        return self._laporan.cetak_struk_pengembalian(transaksi)

    # ================================ laporan ===============================
    def ringkasan_laporan(self):
        self._pastikan_admin()
        return {"jumlah": self._laporan.jumlah_transaksi(),
                "total": self._laporan.total_pendapatan(),
                "rekap": self._laporan.rekap_per_jenis()}

    def riwayat_transaksi(self):
        semua = self._laporan.semua()
        if self._pelaku is not None and not self._pelaku.admin:
            if not self._pelaku.id_pelanggan:
                return []
            return [t for t in semua
                    if t.pelanggan.id_pelanggan == self._pelaku.id_pelanggan]
        return semua

    def statistik(self):
        self._pastikan_admin()
        semua = self._laporan.semua()
        return {"kendaraan": len(self._kendaraan),
                "tersedia": sum(1 for k in self._kendaraan if k.tersedia),
                "disewa": sum(1 for k in self._kendaraan if not k.tersedia),
                "pelanggan": len(self._pelanggan),
                "transaksi": len(semua),
                "pendapatan": self._laporan.total_pendapatan(),
                "menunggu": sum(1 for t in semua
                                if t.status == Penyewaan.STATUS_MENUNGGU),
                "aktif": sum(1 for t in semua
                             if t.status == Penyewaan.STATUS_AKTIF)}

    def statistik_pelanggan(self):
        self.pelanggan_saya()
        riwayat = self.riwayat_transaksi()
        return {"transaksi": len(riwayat),
                "aktif": sum(1 for t in riwayat
                             if t.status == Penyewaan.STATUS_AKTIF),
                "menunggu": sum(1 for t in riwayat
                                if t.status == Penyewaan.STATUS_MENUNGGU),
                "selesai": sum(1 for t in riwayat
                               if t.status == Penyewaan.STATUS_SELESAI),
                "total": sum(t.total_pendapatan() for t in riwayat
                             if t.status in (Penyewaan.STATUS_AKTIF,
                                             Penyewaan.STATUS_SELESAI)),
                "kendaraan_tersedia": len(self.daftar_kendaraan_tersedia())}

    # ============================ penyimpanan ==============================
    def status_penyimpanan(self):
        return {"path": str(self._path) if self._path else "(memori)",
                "error": self._error_terakhir,
                "versi": penyimpanan.VERSI_DATA,
                "kendaraan": len(self._kendaraan),
                "pelanggan": len(self._pelanggan),
                "pengguna": len(self._pengguna),
                "transaksi": self._laporan.jumlah_transaksi()}

    def buat_backup(self):
        self._pastikan_admin()
        if not self._path:
            raise PenyimpananError("Tidak ada file database untuk dibackup.")
        hasil = penyimpanan.buat_backup(self._path)
        if hasil is None:
            raise PenyimpananError("Backup gagal dibuat.")
        return str(hasil)

    def _data_penyimpanan(self):
        return {
            "versi": penyimpanan.VERSI_DATA,
            "kendaraan": [penyimpanan.kendaraan_ke_dict(k) for k in self._kendaraan],
            "pelanggan": [penyimpanan.pelanggan_ke_dict(p)
                          for p in self._pelanggan.values()],
            "transaksi": [penyimpanan.penyewaan_ke_dict(p)
                          for p in self._laporan.semua()],
            "pengguna": [penyimpanan.pengguna_ke_dict(u)
                         for u in sorted(self._pengguna.values(),
                                         key=lambda u: u.username)],
        }

    def _simpan(self):
        if not self._path:
            return True
        try:
            penyimpanan.simpan(self._path, self._data_penyimpanan())
            self._error_terakhir = None
            return True
        except PenyimpananError as kesalahan:
            self._error_terakhir = str(kesalahan)
            return False

    def _catat(self, pesan):
        if self._path:
            penyimpanan._catat_log(self._path, pesan)

    def _cari_kendaraan_plat(self, plat):
        teks = str(plat or "").strip()
        for kendaraan in self._kendaraan:
            if kendaraan.plat.lower() == teks.lower():
                return kendaraan
        raise ValueError(f"Kendaraan dengan plat {plat} tidak ditemukan.")

    def _pastikan_admin_awal(self):
        """Membuat akun admin awal jika belum ada (password bisa dari env)."""
        if any(u.admin for u in self._pengguna.values()):
            return False
        admin = Pengguna.buat(
            "admin", password_dari_environment(), Pengguna.PERAN_ADMIN,
            nama="Administrator")
        self._pengguna[admin.username] = admin
        return True

    def _muat_data(self):
        """Muat data lama; file rusak tidak ditimpa, hanya dilaporkan."""
        data, status, pesan = penyimpanan.muat_detail(self._path)
        if status == penyimpanan.STATUS_TIDAK_ADA:
            self._pastikan_admin_awal()
            self._simpan()
            return
        if status != penyimpanan.STATUS_OK:
            self._error_terakhir = pesan
            self._pastikan_admin_awal()
            return
        data, berubah = penyimpanan.migrasi(data)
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
                    biaya_sewa=d.get("biaya_sewa"),
                    pembayaran=(penyimpanan.pembayaran_dari_dict(d["pembayaran"])
                                if d.get("pembayaran") else None),
                    pembayaran_denda=(
                        penyimpanan.pembayaran_dari_dict(d["pembayaran_denda"])
                        if d.get("pembayaran_denda") else None))
                self._laporan.tambah(transaksi)
                pelanggan.tambah_riwayat(transaksi)
            for d in data.get("pengguna", []):
                pengguna = penyimpanan.pengguna_dari_dict(d)
                self._pengguna[pengguna.username] = pengguna
        except (KeyError, TypeError, ValueError, IndexError,
                PelangganTidakTerdaftarError, TarifTidakValidError,
                AutentikasiError) as kesalahan:
            self._kendaraan = data_awal()
            self._pelanggan = {}
            self._laporan = Laporan()
            self._pengguna = {}
            self._error_terakhir = f"Data tidak dapat dimuat sepenuhnya: {kesalahan}"
            self._pastikan_admin_awal()
            return
        baru = self._pastikan_admin_awal()
        if berubah or baru:
            self._simpan()
