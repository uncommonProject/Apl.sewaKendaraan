import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import akun_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Pengaturan Akun", "⚙️",
                       "Ubah password dan periksa keamanan akun")
akun_view.render_pengaturan(ctrl)
