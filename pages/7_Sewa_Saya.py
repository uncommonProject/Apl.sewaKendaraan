import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import sewa_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Sewa Kendaraan", "🔑",
                       "Lihat katalog, ajukan sewa, dan pantau status Anda",
                       peran="pelanggan")
sewa_view.render_pelanggan(ctrl)
