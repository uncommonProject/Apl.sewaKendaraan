import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import laporan_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Laporan", "📊",
                       "Pendapatan, statistik, dan riwayat transaksi",
                       peran="admin")
laporan_view.render(ctrl)
