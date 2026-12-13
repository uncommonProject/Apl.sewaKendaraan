"""Halaman login dan registrasi pelanggan.

Form registrasi TIDAK memakai clear_on_submit sehingga data yang sudah
diisi tetap tersimpan ketika validasi gagal.
"""

import os

import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import masuk_sesi, simpan_pesan, tampilkan_pesan

PREFIX_DAFTAR = "daftar_"


def _bersihkan_form(prefix):
    for kunci in list(st.session_state.keys()):
        if kunci.startswith(prefix):
            st.session_state.pop(kunci, None)


def _form_masuk(ctrl):
    # Perubahan session_state untuk widget harus dilakukan SEBELUM widget dibuat.
    if st.session_state.pop("_reset_login_password", False):
        st.session_state.pop("login_password", None)
    prefill = st.session_state.pop("_prefill_login_username", None)
    if prefill is not None:
        st.session_state["login_username"] = prefill

    st.markdown("#### Masuk ke akun Anda")
    with st.form("form_login"):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        kirim = st.form_submit_button("🔐 Masuk", use_container_width=True)
    if kirim:
        try:
            pengguna = ctrl.login(username, password)
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            masuk_sesi(pengguna)
            st.session_state["_reset_login_password"] = True
            simpan_pesan("success", f"Selamat datang, {pengguna.nama}!")
            st.rerun()

    with st.expander("ℹ️ Bantuan akun"):
        st.write(
            "Akun admin dibuat otomatis saat aplikasi pertama dijalankan. "
            "Username admin: **admin**. Password admin diambil dari variabel "
            "lingkungan `RENTAL_ADMIN_PASSWORD`; jika belum diatur, gunakan "
            "password bawaan proyek.")
        if not os.environ.get("RENTAL_ADMIN_PASSWORD"):
            st.caption("Password bawaan admin: `admin123` (segera ubah di menu Pengaturan Akun).")


def _form_daftar(ctrl):
    st.markdown("#### Daftar akun pelanggan")
    st.caption("Data yang sudah diisi tidak akan hilang jika ada kesalahan validasi.")

    if st.session_state.pop("_reset_daftar", False):
        _bersihkan_form(PREFIX_DAFTAR)

    with st.form("form_daftar_akun"):
        kiri, kanan = st.columns(2)
        with kiri:
            id_p = st.text_input(
                "ID pelanggan *", key="daftar_id",
                help="Identitas unik, contoh: P1. Tidak boleh sama dengan pelanggan lain.")
            nama = st.text_input(
                "Nama lengkap *", key="daftar_nama",
                help="Nama yang tampil pada struk dan riwayat.")
            nik = st.text_input(
                "NIK (16 digit) *", key="daftar_nik",
                help="Tepat 16 digit angka. Di tabel admin hanya 4 digit terakhir yang tampil.")
            alamat = st.text_area(
                "Alamat lengkap *", key="daftar_alamat",
                help="Alamat sesuai identitas.")
        with kanan:
            no_hp = st.text_input(
                "No. HP *", key="daftar_hp",
                help="Contoh: 081234567890 atau +6281234567890.")
            sim = st.selectbox(
                "Jenis SIM *", ["A", "C"], key="daftar_sim",
                format_func=lambda s: "A (Mobil)" if s == "A" else "C (Motor)")
            username = st.text_input(
                "Username *", key="daftar_username",
                help="3-32 karakter: huruf, angka, titik, garis bawah, atau minus.")
            password = st.text_input(
                "Password *", type="password", key="daftar_pw",
                help="Minimal 6 karakter.")
            konfirmasi = st.text_input(
                "Ulangi password *", type="password", key="daftar_pw2")
        kirim = st.form_submit_button("📝 Daftar sekarang", use_container_width=True)

    if kirim:
        try:
            pengguna = ctrl.registrasi_pelanggan(
                id_p, nama, nik, no_hp, alamat, sim,
                username, password, konfirmasi)
        except KESALAHAN as kesalahan:
            st.error(str(kesalahan))
        else:
            st.session_state["_prefill_login_username"] = pengguna.username
            st.session_state["_reset_daftar"] = True
            simpan_pesan(
                "success",
                f"Akun pelanggan {pengguna.nama} berhasil dibuat. "
                "Silakan masuk dengan username dan password Anda.")
            st.rerun()


def render_auth(ctrl):
    tampilkan_pesan()
    tab_masuk, tab_daftar = st.tabs(["🔐 Masuk", "📝 Daftar Akun Pelanggan"])
    with tab_masuk:
        _form_masuk(ctrl)
    with tab_daftar:
        _form_daftar(ctrl)
