"""Class Pembayaran: pembayaran biaya sewa atau denda (Tahap C)."""

from models.pengecualian import JumlahBayarKurangError


class Pembayaran:
    """Satu pembayaran untuk satu tagihan.

    Status awal Belum Lunas, berubah jadi Lunas setelah proses() berhasil.
    Tidak ada DP atau cicilan: dibayar penuh atau ditolak.
    """

    METODE_TUNAI = "Tunai"
    METODE_TRANSFER = "Transfer"
    METODE = (METODE_TUNAI, METODE_TRANSFER)
    STATUS_BELUM = "Belum Lunas"
    STATUS_LUNAS = "Lunas"

    def __init__(self, metode, jumlah, tagihan, status=None):
        if metode not in self.METODE:
            raise ValueError("Metode bayar harus Tunai atau Transfer.")
        self._metode = metode
        self._jumlah = self._validasi_angka(jumlah, "Jumlah bayar")
        self._tagihan = self._validasi_angka(tagihan, "Tagihan")
        self._status = status or self.STATUS_BELUM
        if self._status not in (self.STATUS_BELUM, self.STATUS_LUNAS):
            raise ValueError("Status pembayaran tidak dikenal.")

    @staticmethod
    def _validasi_angka(nilai, nama):
        if isinstance(nilai, bool) or not isinstance(nilai, (int, float)) or nilai < 0:
            raise ValueError(f"{nama} harus angka tidak negatif.")
        return round(float(nilai), 2)

    @property
    def metode(self):
        return self._metode

    @property
    def jumlah(self):
        return self._jumlah

    @property
    def tagihan(self):
        return self._tagihan

    @property
    def status(self):
        return self._status

    @property
    def kembalian(self):
        """Selisih uang yang dikembalikan (0 jika belum lunas)."""
        if self._status != self.STATUS_LUNAS:
            return 0
        return round(self._jumlah - self._tagihan, 2)

    def proses(self):
        """Memvalidasi pembayaran penuh lalu menandai Lunas."""
        if self._jumlah < self._tagihan:
            raise JumlahBayarKurangError(
                f"Jumlah bayar Rp{self._jumlah:,.0f} kurang dari "
                f"tagihan Rp{self._tagihan:,.0f}.")
        self._status = self.STATUS_LUNAS
        return self

    def __str__(self):
        return (f"{self._metode} Rp{self._jumlah:,.0f} "
                f"({self._status}, kembalian Rp{self.kembalian:,.0f})")
