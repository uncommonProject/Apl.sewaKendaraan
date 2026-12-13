import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import akun_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Profil Saya", "👤",
                       "Kelola identitas dan ringkasan aktivitas Anda",
                       peran="pelanggan")
akun_view.render_profil_pelanggan(ctrl)
