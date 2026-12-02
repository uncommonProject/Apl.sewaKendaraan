from datetime import date, timedelta

import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import simpan_pesan


def info_keterlambatan(transaksi):
    """Status telat untuk tabel; transaksi aktif dihitung sampai hari ini."""
    try:
        telat = (transaksi.hitung_keterlambatan()
                 if transaksi.status == "aktif" else transaksi.keterlambatan)
    except KESALAHAN:
        telat = 0
    return ("🔴 Terlambat" if telat > 0 else "🟢 Tepat Waktu"), telat


def tampilkan_struk(judul, kunci, nama_file):
    """Menampilkan struk terakhir beserta tombol unduh."""
    teks = st.session_state.get(kunci)
    if not teks:
        return
    with st.expander(judul, expanded=True):
        st.code(teks, language=None)
        st.download_button(
            f"⬇️ Unduh {nama_file}", data=teks,
            file_name=nama_file, mime="text/plain")


def render(ctrl):
    tab_sewa, tab_kembali, tab_riwayat = st.tabs(
        ["➕ Sewa Baru", "🔄 Pengembalian", "📜 Riwayat Transaksi"])

    # ---------- Sewa baru ----------
    with tab_sewa:
        tersedia = [k for k in ctrl.daftar_kendaraan() if k.tersedia]
        if not tersedia:
            st.info("Semua kendaraan sedang disewa. Silakan cek halaman Pengembalian.")
        else:
            with st.form("form_sewa"):
                id_p = st.text_input(
                    "ID pelanggan",
                    help="Pelanggan harus didaftarkan dulu di halaman Pelanggan.")
                indeks = st.selectbox(
                    "Kendaraan", range(len(tersedia)),
                    format_func=lambda i: tersedia[i].info(),
                    help="Hanya kendaraan dengan status Tersedia yang ditampilkan.")
                hari = st.number_input(
                    "Lama sewa (hari)", min_value=1, value=1, step=1,
                    help="Jatuh tempo = tanggal hari ini ditambah lama sewa.")
                kendaraan = tersedia[indeks]
                tagihan = kendaraan.hitung_biaya(int(hari))
                jatuh_tempo = date.today() + timedelta(days=int(hari))
                metode = st.selectbox(
                    "Metode pembayaran", ["Tunai", "Transfer"],
                    help="Denda saat pengembalian memakai metode yang sama.")
                jumlah = st.number_input(
                    "Jumlah bayar (Rp)", min_value=0, value=int(tagihan),
                    step=10000, help="Harus minimal sama dengan tagihan.")
                kirim = st.form_submit_button("🔑 Proses sewa")

            with st.container(border=True):
                st.markdown("#### 🧮 Ringkasan biaya")
                kiri, kanan = st.columns(2)
                kiri.metric("Estimasi total", f"Rp{tagihan:,.0f}")
                kanan.metric("Jatuh tempo", jatuh_tempo.isoformat())
                selisih = jumlah - tagihan
                if selisih < 0:
                    st.error(f"Pembayaran kurang Rp{-selisih:,.0f}.")
                elif selisih > 0:
                    st.caption(f"Kembalian: Rp{selisih:,.0f}.")
                else:
                    st.caption("Pembayaran pas dengan tagihan.")

            if kirim:
                try:
                    st.session_state["struk"] = ctrl.proses_sewa(
                        id_p, kendaraan, int(hari),
                        metode_bayar=metode, jumlah_bayar=jumlah)
                except KESALAHAN as e:
                    st.error(str(e))
                else:
                    st.toast("Sewa berhasil diproses.", icon="✅")
                    simpan_pesan("success", "Sewa berhasil diproses.")
                    st.rerun()

        tampilkan_struk("🧾 Struk sewa terakhir", "struk", "struk_sewa.txt")

    # ---------- Pengembalian ----------
    with tab_kembali:
        disewa = ctrl.kendaraan_disewa()
        kirim_kembali = False
        if not disewa:
            st.info("Tidak ada kendaraan yang sedang disewa.")
        else:
            pilih = st.selectbox(
                "Kendaraan yang dikembalikan", range(len(disewa)),
                format_func=lambda i: disewa[i].info(),
                help="Pilih kendaraan yang sedang disewa.")
            tanggal_kembali = st.date_input(
                "Tanggal kembali", value=date.today(),
                help="Tanggal sebelum mulai sewa ditolak.")
            kendaraan_kembali = disewa[pilih]
            transaksi = ctrl.cari_transaksi_aktif(kendaraan_kembali)
            if transaksi:
                try:
                    telat = transaksi.hitung_keterlambatan(str(tanggal_kembali))
                    denda = transaksi.hitung_denda_untuk(str(tanggal_kembali))
                except KESALAHAN as e:
                    st.error(str(e))
                else:
                    with st.container(border=True):
                        st.markdown("#### 📅 Informasi pengembalian")
                        kiri, kanan = st.columns(2)
                        kiri.metric("Jatuh tempo", transaksi.jatuh_tempo)
                        kanan.metric("Perkiraan denda", f"Rp{denda:,.0f}")
                        if telat > 0:
                            st.warning(f"🔴 Terlambat {telat} hari.")
                        else:
                            st.success("🟢 Tepat waktu, tidak ada denda.")
            kirim_kembali = st.button("🔄 Kembalikan kendaraan")
            if kirim_kembali:
                try:
                    st.session_state["struk_kembali"] = ctrl.kembalikan(
                        kendaraan_kembali, tanggal_kembali=str(tanggal_kembali))
                except KESALAHAN as e:
                    st.error(str(e))
                else:
                    st.toast("Kendaraan sudah dikembalikan.", icon="✅")
                    simpan_pesan("success", "Kendaraan sudah dikembalikan.")
                    st.rerun()

        tampilkan_struk(
            "🧾 Struk pengembalian terakhir", "struk_kembali", "struk_pengembalian.txt")

    # ---------- Riwayat ----------
    with tab_riwayat:
        riwayat = ctrl.riwayat_transaksi()
        if not riwayat:
            st.info("Belum ada transaksi. Gunakan tab Sewa Baru untuk memulai.")
            return
        baris = []
        for p in riwayat:
            status_telat, telat = info_keterlambatan(p)
            baris.append({
                "Pelanggan": p.pelanggan.nama,
                "Kendaraan": f"{p.kendaraan.merk} ({p.kendaraan.plat})",
                "Mulai": p.tanggal_mulai,
                "Jatuh tempo": p.jatuh_tempo,
                "Kembali": p.tanggal_kembali or "-",
                "Telat": telat,
                "Keterlambatan": status_telat,
                "Denda": f"Rp{p.denda:,.0f}",
                "Bayar sewa": p.pembayaran.status if p.pembayaran else "-",
                "Bayar denda": (p.pembayaran_denda.status
                                if p.pembayaran_denda else "-"),
                "Status": p.status,
                "Total": f"Rp{p.total_pendapatan():,.0f}",
            })
        st.dataframe(baris, hide_index=True)
