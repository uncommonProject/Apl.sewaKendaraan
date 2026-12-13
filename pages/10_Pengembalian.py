import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import sewa_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Pengembalian Kendaraan", "🔄",
                       "Proses pengembalian, hitung denda, dan simpan riwayat",
                       peran="admin")
sewa_view.render_pengembalian(ctrl)
