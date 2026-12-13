"""View penyewaan: sewa langsung admin, persetujuan, pengembalian,
serta katalog dan pengajuan untuk pelanggan."""

from datetime import date, timedelta

import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import path_foto, simpan_pesan

STATUS_TRANSAKSI = {
    "menunggu": "⏳ Menunggu",
    "aktif": "🔑 Aktif",
    "selesai": "✅ Selesai",
    "ditolak": "❌ Ditolak",
}


def info_keterlambatan(transaksi):
    try:
        telat = (transaksi.hitung_keterlambatan()
                 if transaksi.status == "aktif" else transaksi.keterlambatan)
    except KESALAHAN:
        telat = 0
    return ("🔴 Terlambat" if telat > 0 else "🟢 Tepat Waktu"), telat


def tampilkan_struk(judul, kunci, nama_file):
    teks = st.session_state.get(kunci)
    if not teks:
        return
    with st.expander(judul, expanded=True):
        st.code(teks, language=None)
        st.download_button(f"⬇️ Unduh {nama_file}", data=teks,
                           file_name=nama_file, mime="text/plain")


def _tanggal(nilai, bawaan=None):
    try:
        return date.fromisoformat(str(nilai)[:10])
    except (TypeError, ValueError):
        return bawaan or date.today()


def _baris_riwayat(transaksi):
    status_telat, telat = info_keterlambatan(transaksi)
    return {
        "Pelanggan": transaksi.pelanggan.nama,
        "Kendaraan": f"{transaksi.kendaraan.merk} ({transaksi.kendaraan.plat})",
        "Mulai": str(transaksi.tanggal_mulai)[:10],
        "Jatuh tempo": transaksi.jatuh_tempo,
        "Kembali": str(transaksi.tanggal_kembali)[:10]
        if transaksi.tanggal_kembali else "-",
        "Telat": telat,
        "Keterlambatan": status_telat,
        "Denda": f"Rp{transaksi.denda:,.0f}",
        "Bayar sewa": (transaksi.pembayaran.status
                       if transaksi.pembayaran else "-"),
        "Bayar denda": (transaksi.pembayaran_denda.status
                        if transaksi.pembayaran_denda else "-"),
        "Status": STATUS_TRANSAKSI.get(transaksi.status, transaksi.status),
        "Total": f"Rp{transaksi.total_pendapatan():,.0f}",
    }


def _tabel(riwayat):
    st.dataframe([_baris_riwayat(t) for t in riwayat], hide_index=True)


# ============================ ADMIN: DATA SEWA =============================
def _form_sewa_langsung(ctrl):
    pelanggan = [p for p in ctrl.daftar_pelanggan() if p.aktif]
    tersedia = ctrl.daftar_kendaraan_tersedia()
    if not pelanggan:
        st.info("Belum ada pelanggan aktif. Tambahkan pelanggan terlebih dahulu.")
        return
    if not tersedia:
        st.info("Semua kendaraan sedang disewa.")
        return

    st.markdown("#### Sewa langsung (admin)")
    kiri, kanan = st.columns(2)
    with kiri:
        pilihan_p = st.selectbox(
            "Pelanggan", range(len(pelanggan)),
            format_func=lambda i: f"{pelanggan[i].nama} ({pelanggan[i].id_pelanggan})",
            key="sewa_admin_pelanggan")
        indeks_k = st.selectbox(
            "Kendaraan tersedia", range(len(tersedia)),
            format_func=lambda i: tersedia[i].info(), key="sewa_admin_kendaraan")
        mulis = st.date_input("Tanggal mulai", value=date.today(),
                              key="sewa_admin_mulai")
        hari = st.number_input("Lama sewa (hari)", min_value=1, value=1, step=1,
                               key="sewa_admin_hari")
    kendaraan = tersedia[indeks_k]
    pelanggan_pilih = pelanggan[pilihan_p]
    tagihan = kendaraan.hitung_biaya(int(hari))
    with kanan:
        st.metric("Estimasi total", f"Rp{tagihan:,.0f}")
        st.metric("Jatuh tempo", (mulis + timedelta(days=int(hari))).isoformat())
        metode = st.selectbox("Metode pembayaran", ["Tunai", "Transfer"],
                              key="sewa_admin_metode")
        jumlah = st.number_input("Jumlah bayar (Rp)", min_value=0,
                                 value=int(tagihan), step=10000,
                                 key="sewa_admin_jumlah")
    if st.button("🔑 Proses sewa", key="tombol_sewa_admin"):
        try:
            struk = ctrl.proses_sewa(
                pelanggan_pilih.id_pelanggan, kendaraan, int(hari),
                metode_bayar=metode, jumlah_bayar=jumlah,
                tanggal_mulai=mulis.isoformat())
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            st.session_state["struk"] = struk
            simpan_pesan("success", "Sewa berhasil diproses.")
            st.rerun()
    tampilkan_struk("🧾 Struk sewa terakhir", "struk", "struk_sewa.txt")


def render(ctrl):
    st.subheader("📑 Data penyewaan")
    tab_sewa, tab_data = st.tabs(["➕ Sewa Langsung", "📜 Semua Penyewaan"])

    with tab_sewa:
        _form_sewa_langsung(ctrl)

    with tab_data:
        riwayat = ctrl.riwayat_transaksi()
        if not riwayat:
            st.info("Belum ada transaksi.")
            return
        filter_status = st.multiselect(
            "Filter status", list(STATUS_TRANSAKSI.keys()),
            default=list(STATUS_TRANSAKSI.keys()), key="filter_status_sewa")
        cari = st.text_input("🔎 Cari nama pelanggan atau plat",
                             key="cari_transaksi")
        daftar = [t for t in riwayat if t.status in filter_status]
        if cari.strip():
            kata = cari.strip().lower()
            daftar = [t for t in daftar
                      if kata in t.pelanggan.nama.lower()
                      or kata in t.kendaraan.plat.lower()]
        daftar = list(reversed(daftar))
        _tabel(daftar)

        if daftar:
            st.subheader("🔍 Detail transaksi")
            for t in daftar[:20]:
                with st.expander(
                        f"{t.pelanggan.nama} · {t.kendaraan.merk} "
                        f"({t.kendaraan.plat}) · {STATUS_TRANSAKSI.get(t.status)}"):
                    kiri, kanan = st.columns(2)
                    with kiri:
                        st.write(f"**Mulai:** {t.tanggal_mulai}")
                        st.write(f"**Jatuh tempo:** {t.jatuh_tempo}")
                        st.write(f"**Kembali:** {t.tanggal_kembali or '-'}")
                        st.write(f"**Lama sewa:** {t.hari} hari")
                    with kanan:
                        st.write(f"**Total sewa:** Rp{t.total_biaya():,.0f}")
                        st.write(f"**Denda:** Rp{t.denda:,.0f}")
                        st.write(f"**Total:** Rp{t.total_pendapatan():,.0f}")
                        if t.pembayaran:
                            st.write(f"**Pembayaran:** {t.pembayaran.metode} · "
                                     f"{t.pembayaran.status}")
                        else:
                            st.write("**Pembayaran:** -")


# ========================== ADMIN: PERSETUJUAN =============================
def render_persetujuan(ctrl):
    st.subheader("⏳ Pengajuan menunggu persetujuan")
    menunggu = ctrl.pengajuan_menunggu()
    if not menunggu:
        st.info("Tidak ada pengajuan yang menunggu.")
        return

    for transaksi in menunggu:
        kunci = (f"{transaksi.pelanggan.id_pelanggan}_"
                 f"{transaksi.kendaraan.plat}_"
                 f"{str(transaksi.tanggal_mulai)}")
        with st.container(border=True):
            kiri, kanan = st.columns(2)
            with kiri:
                st.write(f"**Pelanggan:** {transaksi.pelanggan.nama} "
                         f"({transaksi.pelanggan.id_pelanggan})")
                st.write(f"**Kendaraan:** {transaksi.kendaraan.merk} "
                         f"({transaksi.kendaraan.plat})")
                st.write(f"**Mulai:** {transaksi.tanggal_mulai}")
                st.write(f"**Jatuh tempo:** {transaksi.jatuh_tempo}")
            with kanan:
                st.write(f"**Lama sewa:** {transaksi.hari} hari")
                st.write(f"**Total:** Rp{transaksi.total_biaya():,.0f}")
                if transaksi.pembayaran:
                    st.write(f"**Pembayaran:** {transaksi.pembayaran.metode} · "
                             f"Rp{transaksi.pembayaran.jumlah:,.0f} · "
                             f"{transaksi.pembayaran.status}")
                st.write(f"**Status:** ⏳ Menunggu")

            col_setuju, col_tolak = st.columns(2)
            if col_setuju.button("✅ Setujui", key=f"setuju_{kunci}"):
                try:
                    ctrl.setujui_pengajuan(transaksi)
                except KESALAHAN as kesalahan:
                    st.error(str(kesalahan))
                else:
                    simpan_pesan("success", "Pengajuan berhasil disetujui.")
                    st.rerun()
            if col_tolak.button("❌ Tolak", key=f"tolak_{kunci}"):
                try:
                    ctrl.tolak_pengajuan(transaksi)
                except KESALAHAN as kesalahan:
                    st.error(str(kesalahan))
                else:
                    simpan_pesan("info", "Pengajuan berhasil ditolak.")
                    st.rerun()

            with st.expander("🔄 Ubah jadwal sebelum disetujui"):
                mulai = st.date_input(
                    "Tanggal mulai", value=_tanggal(transaksi.tanggal_mulai),
                    key=f"mulai_{kunci}")
                hari = st.number_input(
                    "Lama sewa (hari)", min_value=1, value=int(transaksi.hari),
                    step=1, key=f"hari_{kunci}")
                if st.button("Simpan jadwal", key=f"ubah_{kunci}"):
                    try:
                        ctrl.ubah_jadwal_pengajuan(transaksi, mulai, int(hari))
                    except KESALAHAN as kesalahan:
                        st.error(str(kesalahan))
                    else:
                        simpan_pesan("success", "Jadwal pengajuan diperbarui.")
                        st.rerun()


# ========================= ADMIN: PENGEMBALIAN ============================
def render_pengembalian(ctrl):
    st.subheader("🔄 Pengembalian kendaraan")
    disewa = ctrl.kendaraan_disewa()
    if not disewa:
        st.info("Tidak ada kendaraan yang sedang disewa.")
    else:
        pilih = st.selectbox(
            "Kendaraan yang dikembalikan", range(len(disewa)),
            format_func=lambda i: disewa[i].info(), key="kembali_kendaraan")
        kendaraan = disewa[pilih]
        transaksi = ctrl.cari_transaksi_aktif(kendaraan)
        tanggal = st.date_input("Tanggal kembali", value=date.today(),
                                key="kembali_tanggal")
        if transaksi:
            try:
                telat = transaksi.hitung_keterlambatan(str(tanggal))
                denda = transaksi.hitung_denda_untuk(str(tanggal))
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                kiri, tengah, kanan = st.columns(3)
                kiri.metric("Pelanggan", transaksi.pelanggan.nama)
                tengah.metric("Jatuh tempo", transaksi.jatuh_tempo)
                kanan.metric("Perkiraan denda", f"Rp{denda:,.0f}")
                if telat > 0:
                    st.warning(f"🔴 Terlambat {telat} hari.")
                else:
                    st.success("🟢 Tepat waktu, tidak ada denda.")
        if st.button("🔄 Proses pengembalian", key="tombol_kembalikan"):
            try:
                struk = ctrl.kembalikan(kendaraan, tanggal_kembali=str(tanggal))
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                st.session_state["struk_kembali"] = struk
                simpan_pesan("success", "Kendaraan sudah dikembalikan.")
                st.rerun()
    tampilkan_struk("🧾 Struk pengembalian terakhir", "struk_kembali",
                    "struk_pengembalian.txt")

    st.subheader("📜 Riwayat pengembalian")
    selesai = [t for t in ctrl.riwayat_transaksi()
               if t.status == "selesai"]
    if selesai:
        st.dataframe([{
            "Pelanggan": t.pelanggan.nama,
            "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
            "Jatuh tempo": t.jatuh_tempo,
            "Tanggal kembali": str(t.tanggal_kembali)[:10]
            if t.tanggal_kembali else "-",
            "Telat (hari)": t.keterlambatan,
            "Denda": f"Rp{t.denda:,.0f}",
            "Total": f"Rp{t.total_pendapatan():,.0f}",
        } for t in reversed(selesai)], hide_index=True)
    else:
        st.caption("Belum ada pengembalian.")


# ============================ PELANGGAN: SEWA ==============================
def _katalog(ctrl):
    st.markdown("#### Katalog kendaraan tersedia")
    kiri, kanan = st.columns([1, 2])
    with kiri:
        filter_jenis = st.radio("Filter jenis", ["Semua", "Mobil", "Motor"],
                                horizontal=True, key="katalog_filter")
    with kanan:
        cari = st.text_input("🔎 Cari merek atau plat", key="katalog_cari")
    daftar = ctrl.daftar_kendaraan_tersedia()
    if filter_jenis != "Semua":
        daftar = [k for k in daftar if k.jenis() == filter_jenis]
    if cari.strip():
        kata = cari.strip().lower()
        daftar = [k for k in daftar
                  if kata in k.merk.lower() or kata in k.plat.lower()]
    if not daftar:
        st.info("Tidak ada kendaraan yang cocok.")
        return
    st.dataframe([{
        "Jenis": k.jenis(), "Merek": k.merk, "Plat": k.plat,
        "Detail": f"{k.kapasitas} kursi" if k.jenis() == "Mobil" else f"{k.cc} cc",
        "Tarif/hari": f"Rp{k.tarif_per_hari:,.0f}",
    } for k in daftar], hide_index=True)
    for k in daftar:
        with st.expander(f"{k.jenis()} · {k.merk} ({k.plat})"):
            kiri, kanan = st.columns([1, 2])
            with kiri:
                foto = path_foto(k.foto)
                if foto:
                    st.image(str(foto), use_container_width=True)
                else:
                    st.caption("Foto belum tersedia.")
            with kanan:
                st.write(f"**Jenis:** {k.jenis()}")
                st.write(f"**Merek:** {k.merk}")
                st.write(f"**Plat:** {k.plat}")
                st.write(f"**Tarif/hari:** Rp{k.tarif_per_hari:,.0f}")
                if k.jenis() == "Mobil":
                    st.write(f"**Kapasitas:** {k.kapasitas} kursi")
                else:
                    st.write(f"**CC:** {k.cc}")
                st.write("**Status:** 🟢 Tersedia")
                if st.button("Pilih kendaraan ini", key=f"pilih_{k.plat}"):
                    st.session_state["plat_dipilih"] = k.plat
                    st.success("Kendaraan dipilih. Lengkapi form pengajuan di tab "
                               "Ajukan Sewa.")


def _form_ajukan(ctrl):
    st.markdown("#### Form pengajuan penyewaan")
    tersedia = ctrl.daftar_kendaraan_tersedia()
    if not tersedia:
        st.info("Semua kendaraan sedang disewa.")
        return
    pelanggan = ctrl.pelanggan_saya()
    st.caption(f"Pengajuan atas nama **{pelanggan.nama}** "
               f"({pelanggan.id_pelanggan}).")
    if pelanggan.sim is None:
        st.warning("Lengkapi jenis SIM di Profil Saya sebelum mengajukan sewa.")

    plat_dipilih = st.session_state.get("plat_dipilih")
    indeks_awal = next((i for i, k in enumerate(tersedia)
                        if k.plat == plat_dipilih), 0)
    indeks = st.selectbox(
        "Kendaraan", range(len(tersedia)), index=indeks_awal,
        format_func=lambda i: tersedia[i].info(), key="ajukan_kendaraan")
    kendaraan = tersedia[indeks]

    kiri, kanan = st.columns(2)
    with kiri:
        mulai = st.date_input("Tanggal mulai", value=date.today(),
                              key="ajukan_mulai")
        kembali = st.date_input(
            "Tanggal pengembalian",
            value=date.today() + timedelta(days=1), key="ajukan_kembali")
    try:
        hari = ctrl.hitung_hari(mulai, kembali)
    except KESALAHAN as kesalahan:
        st.error(str(kesalahan))
        return
    tagihan = kendaraan.hitung_biaya(hari)
    with kanan:
        st.metric("Lama sewa", f"{hari} hari")
        st.metric("Estimasi biaya", f"Rp{tagihan:,.0f}")
        st.metric("Jatuh tempo", (mulai + timedelta(days=hari)).isoformat())
        metode = st.selectbox("Metode pembayaran", ["Tunai", "Transfer"],
                              key="ajukan_metode")
        jumlah = st.number_input("Jumlah bayar (Rp)", min_value=0,
                                 value=int(tagihan), step=10000,
                                 key="ajukan_jumlah")
    if st.button("📨 Ajukan penyewaan", key="tombol_ajukan"):
        try:
            ctrl.ajukan_pengajuan_pelanggan(
                kendaraan, mulai, kembali, metode_bayar=metode,
                jumlah_bayar=jumlah)
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            st.session_state.pop("plat_dipilih", None)
            simpan_pesan("success",
                         "Pengajuan dikirim. Tunggu persetujuan admin.")
            st.rerun()


def _status_dan_riwayat(ctrl):
    riwayat = ctrl.riwayat_transaksi()
    st.markdown("#### Status pengajuan saya")
    menunggu = [t for t in riwayat if t.status == "menunggu"]
    if menunggu:
        for t in menunggu:
            st.info(
                f"{t.kendaraan.merk} ({t.kendaraan.plat}) · mulai "
                f"{str(t.tanggal_mulai)[:10]} · {t.hari} hari · "
                f"Rp{t.total_biaya():,.0f} · ⏳ Menunggu persetujuan admin")
    else:
        st.caption("Tidak ada pengajuan yang menunggu.")

    st.markdown("#### Riwayat penyewaan saya")
    if not riwayat:
        st.info("Belum ada riwayat penyewaan.")
        return
    st.dataframe([{
        "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
        "Mulai": str(t.tanggal_mulai)[:10],
        "Jatuh tempo": t.jatuh_tempo,
        "Kembali": str(t.tanggal_kembali)[:10] if t.tanggal_kembali else "-",
        "Hari": t.hari,
        "Status": STATUS_TRANSAKSI.get(t.status, t.status),
        "Denda": f"Rp{t.denda:,.0f}",
        "Total": f"Rp{t.total_pendapatan():,.0f}",
    } for t in reversed(riwayat)], hide_index=True)


def _pembayaran(ctrl):
    riwayat = ctrl.riwayat_transaksi()
    transaksi = [t for t in riwayat if t.pembayaran]
    if not transaksi:
        st.info("Belum ada data pembayaran.")
        return
    st.dataframe([{
        "Kendaraan": f"{t.kendaraan.merk} ({t.kendaraan.plat})",
        "Metode": t.pembayaran.metode,
        "Tagihan": f"Rp{t.pembayaran.tagihan:,.0f}",
        "Dibayar": f"Rp{t.pembayaran.jumlah:,.0f}",
        "Status": t.pembayaran.status,
        "Denda": f"Rp{t.denda:,.0f}",
        "Status denda": t.pembayaran_denda.status
        if t.pembayaran_denda else "-",
    } for t in reversed(transaksi)], hide_index=True)


def render_pelanggan(ctrl):
    st.subheader("🔑 Sewa kendaraan")
    tab_katalog, tab_ajukan, tab_status, tab_bayar = st.tabs(
        ["🚙 Katalog", "📨 Ajukan Sewa", "📋 Status & Riwayat", "💳 Pembayaran"])
    with tab_katalog:
        _katalog(ctrl)
    with tab_ajukan:
        _form_ajukan(ctrl)
    with tab_status:
        _status_dan_riwayat(ctrl)
    with tab_bayar:
        _pembayaran(ctrl)
