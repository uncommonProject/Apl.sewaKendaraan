"""Dashboard admin dan pelanggan (tampilan berbeda, identitas desain sama)."""

from datetime import datetime

import streamlit as st

STATUS_LABEL = {
    "menunggu": "⏳ Menunggu",
    "aktif": "🔑 Aktif",
    "selesai": "✅ Selesai",
    "ditolak": "❌ Ditolak",
}


def rupiah(nilai):
    return f"Rp{nilai:,.0f}"


def _bulan(tanggal):
    teks = str(tanggal or "")[:10]
    try:
        return datetime.fromisoformat(teks).strftime("%Y-%m")
    except ValueError:
        return "-"


def _grafik_bulanan(riwayat):
    hitung = {}
    for transaksi in riwayat:
        bulan = _bulan(transaksi.tanggal_mulai)
        hitung[bulan] = hitung.get(bulan, 0) + 1
    return dict(sorted(hitung.items()))


def _baris_transaksi(riwayat, batas=6):
    daftar = list(reversed(riwayat))[:batas]
    return [{
        "Pelanggan": t.pelanggan.nama,
        "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
        "Mulai": str(t.tanggal_mulai)[:10],
        "Hari": t.hari,
        "Status": STATUS_LABEL.get(t.status, t.status),
        "Total": rupiah(t.total_pendapatan()),
    } for t in daftar]


def dashboard_admin(ctrl):
    data = ctrl.statistik()
    riwayat = ctrl.riwayat_transaksi()

    st.subheader("Ringkasan sistem")
    baris1 = st.columns(4)
    baris1[0].metric("🚘 Total kendaraan", data["kendaraan"])
    baris1[1].metric("🟢 Tersedia", data["tersedia"])
    baris1[2].metric("🔴 Sedang disewa", data["disewa"])
    baris1[3].metric("👥 Total pelanggan", data["pelanggan"])
    baris2 = st.columns(4)
    baris2[0].metric("📑 Total transaksi", data["transaksi"])
    baris2[1].metric("⏳ Menunggu persetujuan", data["menunggu"])
    baris2[2].metric("🔑 Sedang aktif", data["aktif"])
    baris2[3].metric("💰 Total pendapatan", rupiah(data["pendapatan"]))

    kiri, kanan = st.columns([1, 1])
    with kiri:
        st.subheader("📊 Statistik penyewaan per bulan")
        grafik = _grafik_bulanan(riwayat)
        if grafik:
            st.bar_chart(grafik)
        else:
            st.info("Belum ada transaksi untuk digrafikkan.")
    with kanan:
        st.subheader("🚙 Ketersediaan armada")
        rasio = data["tersedia"] / data["kendaraan"] if data["kendaraan"] else 0
        st.progress(rasio)
        st.caption(f"{data['tersedia']} dari {data['kendaraan']} kendaraan siap disewa.")
        rekap = ctrl.ringkasan_laporan()["rekap"]
        if rekap:
            st.bar_chart(rekap)
        else:
            st.caption("Belum ada pendapatan per jenis kendaraan.")

    st.subheader("⏳ Pengajuan menunggu persetujuan")
    menunggu = ctrl.pengajuan_menunggu()
    if menunggu:
        st.dataframe([{
            "Pelanggan": t.pelanggan.nama,
            "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
            "Mulai": str(t.tanggal_mulai)[:10],
            "Jatuh tempo": t.jatuh_tempo,
            "Hari": t.hari,
            "Total": rupiah(t.total_biaya()),
        } for t in menunggu], hide_index=True)
        st.page_link("pages/6_Persetujuan.py", label="➡️ Buka halaman persetujuan")
    else:
        st.success("Tidak ada pengajuan yang menunggu.")

    st.subheader("🕒 Transaksi terbaru")
    if riwayat:
        st.dataframe(_baris_transaksi(riwayat), hide_index=True)
    else:
        st.info("Belum ada transaksi.")

    st.subheader("⚡ Menu cepat")
    kiri, kanan = st.columns(2)
    with kiri:
        st.page_link("pages/1_Kendaraan.py", label="🚘 Kelola Kendaraan")
        st.page_link("pages/2_Pelanggan.py", label="👥 Kelola Pelanggan")
        st.page_link("pages/3_Sewa.py", label="📑 Data Penyewaan")
    with kanan:
        st.page_link("pages/4_Laporan.py", label="📊 Laporan")
        st.page_link("pages/10_Pengembalian.py", label="🔄 Pengembalian")
        st.page_link("pages/9_Pengaturan_Akun.py", label="⚙️ Pengaturan Akun")


def dashboard_pelanggan(ctrl):
    pelanggan = ctrl.pelanggan_saya()
    stat = ctrl.statistik_pelanggan()
    riwayat = ctrl.riwayat_transaksi()

    st.markdown(f"### Selamat datang, {pelanggan.nama} 👋")
    st.caption(f"ID pelanggan: **{pelanggan.id_pelanggan}** · "
               f"SIM: **{pelanggan.sim or '-'}** · Status akun: "
               f"**{'Aktif' if pelanggan.aktif else 'Nonaktif'}**")

    kolom = st.columns(4)
    kolom[0].metric("📑 Transaksi saya", stat["transaksi"])
    kolom[1].metric("⏳ Menunggu", stat["menunggu"])
    kolom[2].metric("🔑 Sedang aktif", stat["aktif"])
    kolom[3].metric("💰 Total transaksi", rupiah(stat["total"]))

    st.subheader("🚙 Kendaraan tersedia")
    tersedia = ctrl.daftar_kendaraan_tersedia()
    if tersedia:
        st.dataframe([{
            "Jenis": k.jenis(),
            "Merek": k.merk,
            "Plat": k.plat,
            "Detail": (f"{k.kapasitas} kursi" if k.jenis() == "Mobil"
                       else f"{k.cc} cc"),
            "Tarif/hari": rupiah(k.tarif_per_hari),
        } for k in tersedia], hide_index=True)
        st.page_link("pages/7_Sewa_Saya.py", label="🔑 Ajukan penyewaan")
    else:
        st.warning("Semua kendaraan sedang disewa. Silakan cek kembali nanti.")

    st.subheader("📋 Status pengajuan saya")
    menunggu = [t for t in riwayat if t.status == "menunggu"]
    if menunggu:
        st.dataframe([{
            "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
            "Mulai": str(t.tanggal_mulai)[:10],
            "Jatuh tempo": t.jatuh_tempo,
            "Hari": t.hari,
            "Total": rupiah(t.total_biaya()),
            "Status": STATUS_LABEL.get(t.status, t.status),
        } for t in menunggu], hide_index=True)
    else:
        st.info("Tidak ada pengajuan yang sedang menunggu.")

    st.subheader("🕒 Riwayat penyewaan saya")
    if riwayat:
        st.dataframe(_baris_transaksi(riwayat), hide_index=True)
        st.page_link("pages/7_Sewa_Saya.py", label="📜 Lihat semua riwayat saya")
    else:
        st.info("Belum ada riwayat penyewaan.")

    st.subheader("💳 Informasi pembayaran")
    transaksi_bayar = [t for t in riwayat if t.pembayaran]
    if transaksi_bayar:
        st.dataframe([{
            "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
            "Metode": t.pembayaran.metode,
            "Tagihan": rupiah(t.pembayaran.tagihan),
            "Dibayar": rupiah(t.pembayaran.jumlah),
            "Status": t.pembayaran.status,
            "Denda": rupiah(t.denda),
            "Status Denda": (t.pembayaran_denda.status
                             if t.pembayaran_denda else "-"),
        } for t in reversed(transaksi_bayar)], hide_index=True)
    else:
        st.caption("Belum ada data pembayaran.")
