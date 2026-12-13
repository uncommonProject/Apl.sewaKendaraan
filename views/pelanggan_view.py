"""View pengelolaan pelanggan: tambah, cari, detail, edit, hapus/nonaktif."""

import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import simpan_pesan

PREFIX_BARU = "pelanggan_baru_"
STATUS_TRANSAKSI = {
    "menunggu": "⏳ Menunggu",
    "aktif": "🔑 Aktif",
    "selesai": "✅ Selesai",
    "ditolak": "❌ Ditolak",
}


def _bersihkan_form(prefix):
    for kunci in list(st.session_state.keys()):
        if kunci.startswith(prefix):
            st.session_state.pop(kunci, None)


def _form_tambah(ctrl):
    if st.session_state.pop("_reset_pelanggan_baru", False):
        _bersihkan_form(PREFIX_BARU)
    with st.expander("➕ Tambah pelanggan baru", expanded=False):
        with st.form("form_pelanggan_baru"):
            kiri, kanan = st.columns(2)
            with kiri:
                id_p = st.text_input("ID pelanggan *", key=PREFIX_BARU + "id",
                                     help="Identitas unik, contoh: P1.")
                nama = st.text_input("Nama lengkap *", key=PREFIX_BARU + "nama")
                nik = st.text_input("NIK (16 digit) *", key=PREFIX_BARU + "nik")
            with kanan:
                no_hp = st.text_input("No. HP *", key=PREFIX_BARU + "hp",
                                      help="Contoh: 081234567890 atau +6281234567890.")
                alamat = st.text_area("Alamat *", key=PREFIX_BARU + "alamat")
                sim = st.selectbox("Jenis SIM *", ["A", "C"],
                                   key=PREFIX_BARU + "sim",
                                   format_func=lambda s: "A (Mobil)" if s == "A"
                                   else "C (Motor)")
            buat_akun = st.checkbox(
                "Buatkan akun login untuk pelanggan ini",
                key=PREFIX_BARU + "buat_akun")
            if buat_akun:
                akun_kiri, akun_kanan = st.columns(2)
                with akun_kiri:
                    username = st.text_input("Username akun *",
                                             key=PREFIX_BARU + "username")
                    password = st.text_input("Password akun *", type="password",
                                             key=PREFIX_BARU + "password")
                with akun_kanan:
                    konfirmasi = st.text_input("Ulangi password *",
                                               type="password",
                                               key=PREFIX_BARU + "konfirmasi")
            else:
                username = password = konfirmasi = None
            kirim = st.form_submit_button("💾 Simpan pelanggan")
        if kirim:
            try:
                pelanggan = ctrl.tambah_pelanggan_admin(
                    id_p, nama, nik, no_hp, alamat, sim,
                    username=username if buat_akun else None,
                    password=password if buat_akun else None,
                    konfirmasi=konfirmasi if buat_akun else None)
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                st.session_state["_reset_pelanggan_baru"] = True
                pesan = f"Pelanggan {pelanggan.nama} berhasil ditambahkan."
                if buat_akun:
                    pesan += " Akun login sudah dibuat."
                simpan_pesan("success", pesan)
                st.rerun()


def _form_edit(ctrl, pelanggan):
    kunci = f"editp_{pelanggan.id_pelanggan}_"
    with st.form(f"form_editp_{pelanggan.id_pelanggan}"):
        kiri, kanan = st.columns(2)
        with kiri:
            nama = st.text_input("Nama lengkap", value=pelanggan.nama,
                                 key=kunci + "nama")
            nik = st.text_input("NIK (16 digit)", value=pelanggan.nik,
                                key=kunci + "nik")
            alamat = st.text_area("Alamat", value=pelanggan.alamat,
                                  key=kunci + "alamat")
        with kanan:
            no_hp = st.text_input("No. HP", value=pelanggan.no_hp,
                                  key=kunci + "hp")
            sim = st.selectbox(
                "Jenis SIM", ["A", "C"], key=kunci + "sim",
                index=0 if pelanggan.sim == "A" else 1,
                format_func=lambda s: "A (Mobil)" if s == "A" else "C (Motor)")
            aktif = st.checkbox("Akun/data pelanggan aktif",
                                value=pelanggan.aktif, key=kunci + "aktif")
        simpan = st.form_submit_button("💾 Simpan perubahan")
    if simpan:
        try:
            hasil = ctrl.edit_pelanggan(
                pelanggan.id_pelanggan, nama=nama, nik=nik, no_hp=no_hp,
                alamat=alamat, sim=sim, aktif=aktif)
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            simpan_pesan("success", f"Data {hasil.nama} berhasil diperbarui.")
            st.rerun()


def _aksi_hapus(ctrl, pelanggan):
    with st.container(border=True):
        st.markdown("**Hapus / nonaktifkan pelanggan**")
        st.caption("Pelanggan dengan riwayat transaksi akan dinonaktifkan agar "
                   "riwayat tetap aman. Transaksi aktif harus diselesaikan dulu.")
        konfirmasi = st.checkbox(
            "Saya yakin ingin menghapus/menonaktifkan pelanggan ini",
            key=f"konfirmasi_hapus_p_{pelanggan.id_pelanggan}")
        if st.button("🗑️ Hapus / nonaktifkan", disabled=not konfirmasi,
                     key=f"hapus_p_{pelanggan.id_pelanggan}"):
            try:
                aksi, pesan = ctrl.hapus_pelanggan(pelanggan.id_pelanggan)
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                simpan_pesan("success" if aksi == "hapus" else "info", pesan)
                st.rerun()


def _kelola_akun(ctrl, pelanggan):
    akun = ctrl.akun_pelanggan(pelanggan.id_pelanggan)
    if akun is None:
        st.markdown("**Belum memiliki akun login**")
        kunci = f"akun_{pelanggan.id_pelanggan}_"
        with st.form(f"form_akun_{pelanggan.id_pelanggan}"):
            username = st.text_input("Username", key=kunci + "username")
            password = st.text_input("Password", type="password",
                                     key=kunci + "password")
            konfirmasi = st.text_input("Ulangi password", type="password",
                                       key=kunci + "konfirmasi")
            kirim = st.form_submit_button("Buatkan akun")
        if kirim:
            try:
                ctrl.buat_akun_pelanggan(
                    pelanggan.id_pelanggan, username, password, konfirmasi)
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                simpan_pesan("success", "Akun pelanggan berhasil dibuat.")
                st.rerun()
        return

    st.markdown(f"**Akun login:** `{akun.username}` · "
                f"{'Aktif' if akun.aktif else 'Nonaktif'}")
    with st.expander("🔑 Reset password pelanggan"):
        kunci = f"reset_{pelanggan.id_pelanggan}_"
        with st.form(f"form_reset_{pelanggan.id_pelanggan}"):
            baru = st.text_input("Password baru", type="password",
                                 key=kunci + "baru")
            konfirmasi = st.text_input("Ulangi password baru", type="password",
                                       key=kunci + "konfirmasi")
            kirim = st.form_submit_button("Reset password")
        if kirim:
            try:
                ctrl.reset_password_pelanggan(
                    pelanggan.id_pelanggan, baru, konfirmasi)
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                simpan_pesan("success", "Password pelanggan berhasil direset.")
                st.rerun()


def _riwayat(ctrl, pelanggan):
    riwayat = ctrl.riwayat_pelanggan(pelanggan.id_pelanggan)
    if not riwayat:
        st.info("Pelanggan ini belum memiliki riwayat penyewaan.")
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
    } for t in riwayat], hide_index=True)


def render(ctrl):
    st.subheader("👥 Pendaftaran & pengelolaan pelanggan")
    _form_tambah(ctrl)

    cari = st.text_input("🔎 Cari nama, NIK, atau ID pelanggan",
                         key="cari_pelanggan")
    semua = ctrl.daftar_pelanggan()
    if cari.strip():
        kata = cari.strip().lower()
        semua = [p for p in semua
                 if kata in p.nama.lower() or kata in p.id_pelanggan.lower()
                 or kata in (p.nik or "")]
    semua = sorted(semua, key=lambda p: p.nama.lower())

    if semua:
        st.dataframe([{
            "ID": p.id_pelanggan,
            "Nama": p.nama,
            "NIK": p.nik_tampil,
            "No. HP": p.no_hp or "-",
            "Alamat": p.alamat or "-",
            "SIM": p.sim or "-",
            "Status": "🟢 Aktif" if p.aktif else "⚪ Nonaktif",
            "Akun": ("✅" if ctrl.punya_akun_pelanggan(p.id_pelanggan) else "—"),
            "Jumlah sewa": len(p.get_riwayat()),
        } for p in semua], hide_index=True)
        st.caption(f"Menampilkan {len(semua)} pelanggan. NIK disamarkan "
                   "pada tabel; NIK lengkap hanya di detail.")
    elif ctrl.daftar_pelanggan():
        st.info("Tidak ada pelanggan yang cocok. Ubah kata kunci pencarian.")
    else:
        st.info("Belum ada pelanggan terdaftar. Isi form di atas untuk menambah.")

    if semua:
        st.subheader("✏️ Edit, detail, dan hapus pelanggan")
    for pelanggan in semua:
        label = (f"{pelanggan.nama} · {pelanggan.id_pelanggan} · "
                 f"{'Aktif' if pelanggan.aktif else 'Nonaktif'}")
        with st.expander(label):
            tab_detail, tab_edit, tab_riwayat, tab_akun, tab_hapus = st.tabs(
                ["📄 Detail", "✏️ Edit", "📜 Riwayat", "🔐 Akun", "🗑️ Hapus"])
            with tab_detail:
                st.write(f"**ID pelanggan:** {pelanggan.id_pelanggan}")
                st.write(f"**Nama:** {pelanggan.nama}")
                st.write(f"**NIK:** {pelanggan.nik or '-'}")
                st.write(f"**No. HP:** {pelanggan.no_hp or '-'}")
                st.write(f"**Alamat:** {pelanggan.alamat or '-'}")
                st.write(f"**Jenis SIM:** {pelanggan.sim or '-'}")
                st.write(f"**Status:** "
                         f"{'🟢 Aktif' if pelanggan.aktif else '⚪ Nonaktif'}")
            with tab_edit:
                _form_edit(ctrl, pelanggan)
            with tab_riwayat:
                _riwayat(ctrl, pelanggan)
            with tab_akun:
                _kelola_akun(ctrl, pelanggan)
            with tab_hapus:
                _aksi_hapus(ctrl, pelanggan)
