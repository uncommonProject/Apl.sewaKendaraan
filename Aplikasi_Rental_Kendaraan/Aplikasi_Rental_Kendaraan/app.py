"""Beranda Sistem Rental Kendaraan (Streamlit).

Menjalankan: streamlit run app.py
Halaman lain ada di folder pages/ dan muncul otomatis di sidebar.
"""

import streamlit as st

from views.komponen import siapkan_halaman

ctrl = siapkan_halaman(
    "Sistem Rental Kendaraan", "🚗",
    "Kelola armada, pelanggan, penyewaan, dan laporan dalam satu tempat.")

st.write("Pilih menu cepat di bawah atau gunakan navigasi di sidebar.")

data = ctrl.statistik()
pertama, kedua, ketiga = st.columns(3)
pertama.metric("🚘 Total kendaraan", data["kendaraan"])
kedua.metric("🟢 Tersedia", data["tersedia"])
ketiga.metric("🔴 Disewa", data["kendaraan"] - data["tersedia"])
keempat, kelima = st.columns(2)
keempat.metric("👥 Pelanggan", data["pelanggan"])
kelima.metric("📑 Transaksi", data["transaksi"])

st.subheader("📈 Ketersediaan armada")
rasio = data["tersedia"] / data["kendaraan"] if data["kendaraan"] else 0
st.progress(rasio)
st.caption(f"{data['tersedia']} dari {data['kendaraan']} kendaraan siap disewa.")

st.subheader("⚡ Menu cepat")
kiri, kanan = st.columns(2)
with kiri:
    st.page_link("pages/1_Kendaraan.py", label="🚘 Kelola Kendaraan")
    st.page_link("pages/2_Pelanggan.py", label="👤 Data Pelanggan")
    st.page_link("pages/3_Sewa.py", label="🔑 Sewa & Kembalikan")
with kanan:
    st.page_link("pages/4_Laporan.py", label="📊 Laporan")
    st.page_link("pages/5_Uji_Sistem.py", label="🧪 Uji Sistem")

st.subheader("🚙 Ringkasan armada")
st.dataframe(
    [{"Jenis": k.jenis(), "Merek": k.merk, "Plat": k.plat,
      "Tarif/hari": f"Rp{k.tarif_per_hari:,.0f}",
      "Status": "🟢 Tersedia" if k.tersedia else "🔴 Disewa"}
     for k in ctrl.daftar_kendaraan()],
    hide_index=True)
