"""Komponen bersama, sesi login, dan navigasi berbasis peran."""

from pathlib import Path

import streamlit as st

from controllers.rental_controller import RentalController
from models.pengecualian import AutentikasiError
from views.tema import hero, terapkan_tema

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "database" / "data.json"
FOTO_FOLDER = ROOT / "database" / "foto"

KUNCI_SESI = ("username", "peran", "id_pelanggan")


# --------------------------------- foto ------------------------------------
def pastikan_foto_folder():
    FOTO_FOLDER.mkdir(parents=True, exist_ok=True)


def simpan_foto(uploaded_file, plat):
    """Simpan unggahan foto ke folder, kembalikan path relatif."""
    pastikan_foto_folder()
    if uploaded_file is None:
        return None
    ekstensi = (uploaded_file.name.rsplit(".", 1)[-1].lower()
                if "." in uploaded_file.name else "png")
    nama_file = f"{plat.replace(' ', '_').replace('/', '_')}.{ekstensi}"
    tujuan = FOTO_FOLDER / nama_file
    with open(tujuan, "wb") as berkas:
        berkas.write(uploaded_file.getbuffer())
    return f"database/foto/{nama_file}"


def path_foto(relatif):
    if not relatif:
        return None
    tujuan = ROOT / relatif
    return tujuan if tujuan.exists() else None


# ------------------------------- controller --------------------------------
def ambil_controller():
    """Controller baru setiap rerun, selalu membaca database terbaru."""
    return RentalController(path=str(DATA_PATH))


# -------------------------------- session ----------------------------------
def pengguna_dari_sesi(ctrl):
    """Mengambil ulang pengguna dari database, bukan dari data sesi.

    Dengan begitu perubahan role/peran tidak bisa dipalsukan lewat session_state.
    """
    username = st.session_state.get("username")
    if not username:
        return None
    try:
        pengguna = ctrl.cari_pengguna(username)
    except AutentikasiError:
        keluar_sesi(tanpa_rerun=True)
        return None
    if not pengguna.aktif:
        keluar_sesi(tanpa_rerun=True)
        return None
    return pengguna


def masuk_sesi(pengguna):
    st.session_state["username"] = pengguna.username
    st.session_state["peran"] = pengguna.peran
    st.session_state["id_pelanggan"] = pengguna.id_pelanggan


def keluar_sesi(tanpa_rerun=False):
    for kunci in KUNCI_SESI:
        st.session_state.pop(kunci, None)
    for kunci in ("pesan", "login_password", "login_username",
                  "_reset_login_password"):
        st.session_state.pop(kunci, None)
    if not tanpa_rerun:
        st.rerun()


def logout():
    keluar_sesi()


# --------------------------------- pesan -----------------------------------
def simpan_pesan(jenis, teks):
    st.session_state["pesan"] = (jenis, teks)


def tampilkan_pesan():
    pesan = st.session_state.pop("pesan", None)
    if pesan:
        jenis, teks = pesan
        if jenis == "success":
            st.success(teks)
        elif jenis == "info":
            st.info(teks)
        elif jenis == "warning":
            st.warning(teks)
        else:
            st.error(teks)


# ------------------------------- navigasi ----------------------------------
def _tautan(daftar):
    for path, label in daftar:
        st.page_link(path, label=label)


def sidebar_pengguna(ctrl, pengguna):
    with st.sidebar:
        st.markdown(f"### 👤 {pengguna.nama}")
        lencana = "🛡️ Admin" if pengguna.admin else "🙋 Pelanggan"
        st.caption(lencana)
        st.divider()
        if pengguna.admin:
            st.markdown("**Menu Admin**")
            _tautan([
                ("app.py", "🏠 Dashboard"),
                ("pages/1_Kendaraan.py", "🚘 Kelola Kendaraan"),
                ("pages/2_Pelanggan.py", "👥 Kelola Pelanggan"),
                ("pages/3_Sewa.py", "📑 Data Penyewaan"),
                ("pages/6_Persetujuan.py", "✅ Persetujuan Penyewaan"),
                ("pages/10_Pengembalian.py", "🔄 Pengembalian Kendaraan"),
                ("pages/4_Laporan.py", "📊 Laporan"),
                ("pages/9_Pengaturan_Akun.py", "⚙️ Pengaturan Akun"),
                ("pages/5_Uji_Sistem.py", "🧪 Uji Sistem"),
            ])
        else:
            st.markdown("**Menu Pelanggan**")
            _tautan([
                ("app.py", "🏠 Beranda"),
                ("pages/7_Sewa_Saya.py", "🔑 Sewa Kendaraan"),
                ("pages/8_Profil_Saya.py", "👤 Profil Saya"),
                ("pages/9_Pengaturan_Akun.py", "⚙️ Pengaturan Akun"),
            ])
        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            logout()


# ------------------------------ halaman utama ------------------------------
def siapkan_halaman(judul, ikon, subjudul="", peran=None):
    """Menyiapkan halaman dan menegakkan login serta peran pengguna."""
    st.set_page_config(
        page_title=f"{judul} - Rental Kendaraan", page_icon=ikon, layout="wide")
    terapkan_tema()
    ctrl = ambil_controller()
    pengguna = pengguna_dari_sesi(ctrl)

    if pengguna is None:
        hero("Rental Kendaraan", "🚗", "Silakan masuk atau daftar untuk melanjutkan")
        from views.auth_view import render_auth
        render_auth(ctrl)
        st.stop()

    if peran is not None and pengguna.peran != peran:
        hero(judul, ikon, subjudul)
        st.error("Akses ditolak. Halaman ini tidak sesuai dengan peran akun Anda.")
        sidebar_pengguna(ctrl, pengguna)
        st.stop()

    ctrl.set_pelaku(pengguna)
    st.session_state["peran"] = pengguna.peran
    st.session_state["id_pelanggan"] = pengguna.id_pelanggan

    if ctrl.error_terakhir:
        st.warning(
            "⚠️ Masalah penyimpanan data: " + ctrl.error_terakhir +
            " Data di layar mungkin belum tersimpan permanen.")

    hero(judul, ikon, subjudul)
    tampilkan_pesan()
    sidebar_pengguna(ctrl, pengguna)
    return ctrl
