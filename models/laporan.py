"""Class Laporan (Anggota D)."""

from models.pengecualian import DataLaporanKosongError  # noqa: F401 - kompatibilitas
from models.penyewaan import Penyewaan


class Laporan:
    """Menyimpan seluruh transaksi dan membuat struk serta rekap."""

    def __init__(self):
        self._data = []  # list transaksi (objek Penyewaan)

    def tambah(self, penyewaan):
        self._data.append(penyewaan)

    def jumlah_transaksi(self):
        return len(self._data)

    def semua(self):
        """Mengembalikan salinan list seluruh transaksi."""
        return list(self._data)

    def cari_transaksi_aktif(self, kendaraan):
        """Mencari transaksi aktif untuk kendaraan tertentu (atau None)."""
        for transaksi in self._data:
            if (transaksi.kendaraan is kendaraan
                    and transaksi.status == Penyewaan.STATUS_AKTIF):
                return transaksi
        return None

    @staticmethod
    def _baris_pembayaran(pembayaran):
        if pembayaran is None:
            return "Pembayaran: -"
        return "\n".join([
            f"Metode    : {pembayaran.metode}",
            f"Bayar     : Rp{pembayaran.jumlah:,.0f} ({pembayaran.status})",
            f"Kembalian : Rp{pembayaran.kembalian:,.0f}",
        ])

    def cetak_struk(self, penyewaan):
        garis = "=" * 36
        return "\n".join([
            garis,
            "STRUK RENTAL KENDARAAN",
            garis,
            f"Pelanggan : {penyewaan.pelanggan.nama}",
            f"Kendaraan : {penyewaan.kendaraan.merk} ({penyewaan.kendaraan.plat})",
            f"Jenis     : {penyewaan.kendaraan.jenis()}",
            f"Durasi    : {penyewaan.hari} hari",
            f"Mulai     : {penyewaan.tanggal_mulai}",
            f"Jatuh tempo: {penyewaan.jatuh_tempo}",
            f"Kembali   : {penyewaan.tanggal_kembali or '-'}",
            f"Total sewa: Rp{penyewaan.total_biaya():,.0f}",
            self._baris_pembayaran(penyewaan.pembayaran),
            garis,
        ])

    def cetak_struk_pengembalian(self, penyewaan):
        """Struk khusus saat kendaraan dikembalikan."""
        garis = "=" * 36
        return "\n".join([
            garis,
            "STRUK PENGEMBALIAN",
            garis,
            f"Pelanggan : {penyewaan.pelanggan.nama}",
            f"Kendaraan : {penyewaan.kendaraan.merk} ({penyewaan.kendaraan.plat})",
            f"Kembali   : {penyewaan.tanggal_kembali or '-'}",
            f"Telat     : {penyewaan.keterlambatan} hari",
            f"Denda     : Rp{penyewaan.denda:,.0f}",
            self._baris_pembayaran(penyewaan.pembayaran_denda),
            f"Total     : Rp{penyewaan.total_pendapatan():,.0f}",
            garis,
        ])

    def total_pendapatan(self):
        """Belum ada transaksi dianggap normal, bukan error."""
        return sum(p.total_pendapatan() for p in self._data)

    def rekap_per_jenis(self):
        """Dictionary: jenis kendaraan -> total pendapatan (kosong jika belum ada)."""
        rekap = {}
        for p in self._data:
            jenis = p.kendaraan.jenis()
            rekap[jenis] = rekap.get(jenis, 0) + p.total_pendapatan()
        return rekap
