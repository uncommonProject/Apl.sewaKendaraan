"""View laporan pendapatan dan riwayat transaksi (admin)."""

import csv
import io
from datetime import datetime

import streamlit as st

STATUS_LABEL = {
    "menunggu": "Menunggu",
    "aktif": "Aktif",
    "selesai": "Selesai",
    "ditolak": "Ditolak",
}
STATUS_DIHITUNG = ("aktif", "selesai")


def buat_csv(riwayat):
    keluaran = io.StringIO()
    penulis = csv.writer(keluaran)
    penulis.writerow([
        "Pelanggan", "Kendaraan", "Mulai", "Jatuh tempo", "Kembali",
        "Hari", "Telat", "Denda", "Metode bayar", "Pembayaran",
        "Status", "Total"])
    for p in riwayat:
        penulis.writerow([
            p.pelanggan.nama,
            f"{p.kendaraan.merk} ({p.kendaraan.plat})",
            p.tanggal_mulai, p.jatuh_tempo, p.tanggal_kembali or "-",
            p.hari, p.keterlambatan, f"{p.denda:,.0f}",
            p.pembayaran.metode if p.pembayaran else "-",
            p.pembayaran.status if p.pembayaran else "-",
            p.status, f"{p.total_pendapatan():,.0f}"])
    return keluaran.getvalue()


def _bulan(tanggal):
    try:
        return datetime.fromisoformat(str(tanggal)[:10]).strftime("%Y-%m")
    except ValueError:
        return "-"


def render(ctrl):
    riwayat = ctrl.riwayat_transaksi()
    data = ctrl.ringkasan_laporan()
    dihitung = [p for p in riwayat if p.status in STATUS_DIHITUNG]
    total_sewa = sum(p.total_biaya() for p in dihitung)
    total_denda = sum(p.denda for p in dihitung)

    st.subheader("💰 Ringkasan pendapatan")
    kiri, tengah, kanan, ekstra = st.columns(4)
    kiri.metric("Biaya sewa", f"Rp{total_sewa:,.0f}")
    tengah.metric("Denda", f"Rp{total_denda:,.0f}")
    kanan.metric("Total pendapatan", f"Rp{data['total']:,.0f}")
    ekstra.metric("Transaksi dihitung", len(dihitung))
    st.caption("Pendapatan menghitung transaksi aktif dan selesai. "
               "Pengajuan menunggu/ditolak tidak dihitung.")

    if not riwayat:
        st.info(
            "Belum ada transaksi. Tambahkan pelanggan lalu proses penyewaan "
            "agar laporan ini terisi.")
        return

    st.subheader("📊 Pendapatan per jenis kendaraan")
    if data["rekap"]:
        st.bar_chart(data["rekap"])
        st.dataframe([{
            "Jenis": jenis,
            "Jumlah transaksi": sum(
                1 for p in riwayat
                if p.kendaraan.jenis() == jenis and p.status in STATUS_DIHITUNG),
            "Pendapatan": f"Rp{jumlah:,.0f}",
        } for jenis, jumlah in data["rekap"].items()], hide_index=True)
    else:
        st.info("Rekap pendapatan belum tersedia.")

    grafik = {}
    for transaksi in riwayat:
        bulan = _bulan(transaksi.tanggal_mulai)
        grafik[bulan] = grafik.get(bulan, 0) + 1
    if grafik:
        st.subheader("📈 Jumlah penyewaan per bulan")
        st.bar_chart(dict(sorted(grafik.items())))

    st.subheader("📜 Riwayat transaksi")
    st.dataframe(
        [{"Pelanggan": p.pelanggan.nama,
          "Kendaraan": f"{p.kendaraan.merk} ({p.kendaraan.plat})",
          "Mulai": str(p.tanggal_mulai)[:10],
          "Jatuh tempo": p.jatuh_tempo,
          "Kembali": str(p.tanggal_kembali)[:10] if p.tanggal_kembali else "-",
          "Hari": p.hari,
          "Keterlambatan": ("🔴 Terlambat" if p.keterlambatan > 0
                            else "🟢 Tepat Waktu"),
          "Denda": f"Rp{p.denda:,.0f}",
          "Metode bayar": p.pembayaran.metode if p.pembayaran else "-",
          "Pembayaran": p.pembayaran.status if p.pembayaran else "-",
          "Status": STATUS_LABEL.get(p.status, p.status),
          "Total": f"Rp{p.total_pendapatan():,.0f}"} for p in riwayat],
        hide_index=True)

    st.download_button(
        "⬇️ Unduh laporan CSV", data=buat_csv(riwayat),
        file_name="laporan_rental.csv", mime="text/csv")
