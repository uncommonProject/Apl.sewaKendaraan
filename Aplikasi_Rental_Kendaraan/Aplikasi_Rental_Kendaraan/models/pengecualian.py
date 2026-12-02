"""Semua kesalahan khusus aplikasi rental kendaraan."""


class RentalError(Exception):
    """Induk semua kesalahan yang boleh ditampilkan ke pengguna."""


class TarifTidakValidError(RentalError):
    """Dilempar jika tarif per hari bukan angka positif."""


class PelangganTidakTerdaftarError(RentalError):
    """Dilempar jika ID pelanggan belum terdaftar."""


class KendaraanTidakTersediaError(RentalError):
    """Dilempar jika kendaraan sedang disewa."""


class KendaraanTidakDisewaError(RentalError):
    """Dilempar jika kendaraan dikembalikan padahal tidak sedang disewa."""


class DataLaporanKosongError(RentalError):
    """Dilempar jika data laporan diminta saat belum ada transaksi."""


class TanggalKembaliTidakValidError(RentalError):
    """Dilempar jika tanggal kembali lebih awal dari tanggal mulai sewa."""


class SIMTidakSesuaiError(RentalError):
    """Dilempar jika jenis SIM tidak sesuai dengan kendaraan yang disewa."""


class JumlahBayarKurangError(RentalError):
    """Dilempar jika jumlah pembayaran lebih kecil dari tagihan."""
