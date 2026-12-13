"""Beranda Sistem Rental Kendaraan (Streamlit).

Menjalankan: streamlit run app.py
Dashboard ditampilkan berbeda sesuai peran akun yang login.
"""

from views.dashboard_view import dashboard_admin, dashboard_pelanggan
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman(
    "Rental Kendaraan", "🚗", "Sistem Manajemen Rental Kendaraan")
pengguna = ctrl.pelaku

if pengguna.admin:
    dashboard_admin(ctrl)
else:
    dashboard_pelanggan(ctrl)
