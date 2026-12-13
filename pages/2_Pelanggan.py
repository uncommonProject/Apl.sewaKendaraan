import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import pelanggan_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Kelola Pelanggan", "👥",
                       "Kelola data, akun, dan riwayat pelanggan",
                       peran="admin")
pelanggan_view.render(ctrl)
