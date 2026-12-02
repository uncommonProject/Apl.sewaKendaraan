import csv
import io

import streamlit as st


def buat_csv(riwayat):
    """Mengubah riwayat menjadi teks CSV memakai library bawaan Python."""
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


def render(ctrl):
    riwayat = ctrl.riwayat_transaksi()
    data = ctrl.ringkasan_laporan()
    total_sewa = sum(p.total_biaya() for p in riwayat)
    total_denda = sum(p.denda for p in riwayat)

    st.subheader("💰 Ringkasan pendapatan")
    kiri, tengah, kanan = st.columns(3)
    kiri.metric("Biaya sewa", f"Rp{total_sewa:,.0f}")
    tengah.metric("Denda", f"Rp{total_denda:,.0f}")
    kanan.metric("Total pendapatan", f"Rp{data['total']:,.0f}")

    if not riwayat:
        st.info(
            "Belum ada transaksi. Daftarkan pelanggan di halaman Pelanggan, "
            "lalu proses sewa di halaman Sewa Kendaraan agar laporan ini terisi.")
        return

    st.subheader("📊 Pendapatan per jenis kendaraan")
    if data["rekap"]:
        st.bar_chart(data["rekap"])
        rekap_baris = []
        for jenis, jumlah in data["rekap"].items():
            rekap_baris.append({
                "Jenis": jenis,
                "Jumlah transaksi": sum(
                    1 for p in riwayat if p.kendaraan.jenis() == jenis),
                "Pendapatan": f"Rp{jumlah:,.0f}",
            })
        st.dataframe(rekap_baris, hide_index=True)
    else:
        st.info("Rekap belum tersedia.")

    st.subheader("📜 Riwayat transaksi")
    st.dataframe(
        [{"Pelanggan": p.pelanggan.nama,
          "Kendaraan": f"{p.kendaraan.merk} ({p.kendaraan.plat})",
          "Mulai": p.tanggal_mulai,
          "Jatuh tempo": p.jatuh_tempo,
          "Kembali": p.tanggal_kembali or "-",
          "Hari": p.hari,
          "Keterlambatan": ("🔴 Terlambat" if p.keterlambatan > 0
                            else "🟢 Tepat Waktu"),
          "Denda": f"Rp{p.denda:,.0f}",
          "Metode bayar": p.pembayaran.metode if p.pembayaran else "-",
          "Pembayaran": p.pembayaran.status if p.pembayaran else "-",
          "Status": p.status,
          "Total": f"Rp{p.total_pendapatan():,.0f}"} for p in riwayat],
        hide_index=True)

    st.download_button(
        "⬇️ Unduh laporan CSV", data=buat_csv(riwayat),
        file_name="laporan_rental.csv", mime="text/csv")
