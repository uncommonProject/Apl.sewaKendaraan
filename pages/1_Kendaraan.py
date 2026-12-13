import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import kendaraan_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Kelola Kendaraan", "🚘",
                       "Tambah, cari, filter, edit, dan hapus kendaraan",
                       peran="admin")
kendaraan_view.render(ctrl)
