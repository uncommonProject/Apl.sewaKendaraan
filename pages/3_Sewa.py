import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import sewa_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Data Penyewaan", "📑",
                       "Sewa langsung dan seluruh data transaksi",
                       peran="admin")
sewa_view.render(ctrl)
