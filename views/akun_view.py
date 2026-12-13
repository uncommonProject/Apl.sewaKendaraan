"""View profil pelanggan dan pengaturan akun."""

import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import simpan_pesan


def _form_password(ctrl):
    st.subheader("🔑 Ubah password")
    if st.session_state.pop("_reset_password", False):
        for kunci in ("pw_lama", "pw_baru", "pw_ulang"):
            st.session_state.pop(kunci, None)
    with st.form("form_ubah_password"):
        lama = st.text_input("Password lama", type="password", key="pw_lama")
        baru = st.text_input("Password baru", type="password", key="pw_baru",
                             help="Minimal 6 karakter.")
        ulang = st.text_input("Ulangi password baru", type="password",
                              key="pw_ulang")
        kirim = st.form_submit_button("Simpan password baru")
    if kirim:
        try:
            ctrl.ubah_password_saya(lama, baru, ulang)
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            st.session_state["_reset_password"] = True
            simpan_pesan("success", "Password berhasil diubah.")
            st.rerun()


def render_pengaturan(ctrl):
    pengguna = ctrl.pelaku
    st.subheader("⚙️ Pengaturan akun")
    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown("#### Informasi akun")
        st.write(f"**Username:** `{pengguna.username}`")
        st.write(f"**Nama:** {pengguna.nama}")
        st.write(f"**Peran:** {'🛡️ Admin' if pengguna.admin else '🙋 Pelanggan'}")
        st.write(f"**Status:** {'Aktif' if pengguna.aktif else 'Nonaktif'}")
        if pengguna.id_pelanggan:
            st.write(f"**ID pelanggan terhubung:** {pengguna.id_pelanggan}")
    with kanan:
        st.markdown("#### Ketentuan password")
        st.caption("Password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt "
                   "acak. Password asli tidak pernah disimpan di database.")
        st.caption("Gunakan minimal 6 karakter dan jangan bagikan password Anda.")

    _form_password(ctrl)

    if pengguna.admin:
        st.subheader("🗄️ Status penyimpanan database")
        status = ctrl.status_penyimpanan()
        kolom = st.columns(4)
        kolom[0].metric("Kendaraan", status["kendaraan"])
        kolom[1].metric("Pelanggan", status["pelanggan"])
        kolom[2].metric("Akun", status["pengguna"])
        kolom[3].metric("Transaksi", status["transaksi"])
        st.code(status["path"], language=None)
        if status["error"]:
            st.error("Masalah penyimpanan: " + status["error"])
        else:
            st.success("Penyimpanan database terbaca normal.")
        if st.button("💾 Buat backup database sekarang", key="tombol_backup"):
            try:
                path = ctrl.buat_backup()
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                st.success(f"Backup dibuat: {path}")
        st.caption("Backup otomatis juga dibuat setiap kali data disimpan "
                   "(`database/data.json.bak` dan folder `database/backups`).")


def render_profil_pelanggan(ctrl):
    pelanggan = ctrl.pelanggan_saya()
    st.subheader("👤 Profil saya")
    st.caption(f"ID pelanggan **{pelanggan.id_pelanggan}** tidak dapat diubah. "
               "Hubungi admin bila ID perlu diperbaiki.")

    akun = ctrl.akun_pelanggan(pelanggan.id_pelanggan)
    if akun is not None:
        st.caption(f"Username login: `{akun.username}` · "
                   f"Status akun: {'Aktif' if akun.aktif else 'Nonaktif'}")

    with st.form("form_profil_pelanggan"):
        kiri, kanan = st.columns(2)
        with kiri:
            nama = st.text_input("Nama lengkap", value=pelanggan.nama,
                                 key="profil_nama")
            nik = st.text_input("NIK (16 digit)", value=pelanggan.nik,
                                key="profil_nik")
            alamat = st.text_area("Alamat", value=pelanggan.alamat,
                                  key="profil_alamat")
        with kanan:
            no_hp = st.text_input("No. HP", value=pelanggan.no_hp,
                                  key="profil_hp")
            opsi = ["A", "C"]
            sim = st.selectbox(
                "Jenis SIM", opsi, key="profil_sim",
                index=0 if pelanggan.sim == "A" else 1,
                format_func=lambda s: "A (Mobil)" if s == "A" else "C (Motor)")
        simpan = st.form_submit_button("💾 Simpan profil")
    if simpan:
        try:
            ctrl.ubah_profil_saya(nama, nik, no_hp, alamat, sim)
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            simpan_pesan("success", "Profil berhasil diperbarui.")
            st.rerun()

    st.divider()
    st.subheader("📊 Ringkasan aktivitas saya")
    stat = ctrl.statistik_pelanggan()
    kolom = st.columns(4)
    kolom[0].metric("Transaksi", stat["transaksi"])
    kolom[1].metric("Menunggu", stat["menunggu"])
    kolom[2].metric("Aktif", stat["aktif"])
    kolom[3].metric("Selesai", stat["selesai"])
