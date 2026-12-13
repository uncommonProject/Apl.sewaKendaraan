import streamlit as st  # noqa: F401 - dibutuhkan Streamlit multipage

from views import sewa_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Persetujuan Penyewaan", "✅",
                       "Setujui, tolak, atau ubah jadwal pengajuan pelanggan",
                       peran="admin")
sewa_view.render_persetujuan(ctrl)
