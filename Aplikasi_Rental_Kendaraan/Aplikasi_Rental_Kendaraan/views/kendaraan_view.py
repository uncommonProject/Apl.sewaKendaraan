import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import simpan_pesan


def detail(kendaraan):
    """Kapasitas untuk Mobil, CC untuk Motor."""
    if kendaraan.jenis() == "Mobil":
        return kendaraan.kapasitas
    if kendaraan.jenis() == "Motor":
        return kendaraan.cc
    return "-"


def status_label(kendaraan):
    """Status dengan warna memakai emoji."""
    return "🟢 Tersedia" if kendaraan.tersedia else "🔴 Disewa"


def tabel_armada(daftar):
    """Tabel armada yang dipakai beranda dan halaman kendaraan."""
    st.dataframe(
        [{"Jenis": k.jenis(), "Merek": k.merk, "Plat": k.plat,
          "Kapasitas/CC": detail(k),
          "Tarif/hari": f"Rp{k.tarif_per_hari:,.0f}",
          "Status": status_label(k)} for k in daftar],
        hide_index=True)


def render(ctrl):
    st.subheader("🚙 Daftar armada")

    filter_kolom, cari_kolom = st.columns([1, 2])
    with filter_kolom:
        filter_jenis = st.radio(
            "Filter jenis", ["Semua", "Mobil", "Motor"], horizontal=True,
            key="filter_jenis_kendaraan")
    with cari_kolom:
        cari = st.text_input(
            "🔎 Cari merek atau plat",
            help="Ketik sebagian nama merek atau plat, lalu tabel otomatis menyaring.",
            key="cari_kendaraan")

    daftar = ctrl.daftar_kendaraan()
    if filter_jenis != "Semua":
        daftar = [k for k in daftar if k.jenis() == filter_jenis]
    if cari.strip():
        kata = cari.strip().lower()
        daftar = [k for k in daftar
                  if kata in k.merk.lower() or kata in k.plat.lower()]

    if daftar:
        tabel_armada(daftar)
        st.caption(f"Menampilkan {len(daftar)} kendaraan.")
    else:
        st.info("Tidak ada kendaraan yang cocok. Ubah filter atau kata kunci.")

    with st.expander("➕ Tambah kendaraan baru"):
        with st.form("form_kendaraan", clear_on_submit=True):
            kiri, kanan = st.columns(2)
            with kiri:
                jenis = st.radio(
                    "Jenis", ["Mobil", "Motor"], horizontal=True,
                    key="jenis_kendaraan_baru")
                plat = st.text_input(
                    "Plat nomor", help="Contoh: G 1234 AB.")
                merk = st.text_input(
                    "Merek", help="Contoh: Toyota Avanza.")
            with kanan:
                tarif = st.number_input(
                    "Tarif per hari (Rp)", min_value=0, value=100000,
                    step=10000, help="Tarif dasar sebelum asuransi/diskon.")
                tambahan = st.number_input(
                    "Kapasitas kursi (Mobil) / CC (Motor)", min_value=1,
                    value=5, help="Isi kursi untuk Mobil, CC untuk Motor.")
            kirim = st.form_submit_button("💾 Simpan kendaraan")
        if kirim:
            try:
                k = ctrl.tambah_kendaraan(jenis, plat, merk, tarif, int(tambahan))
            except KESALAHAN as e:
                st.error(str(e))
            else:
                simpan_pesan("success", f"{k.jenis()} {k.merk} berhasil ditambahkan.")
                st.rerun()
