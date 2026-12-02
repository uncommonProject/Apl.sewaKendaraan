import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import simpan_pesan


def render(ctrl):
    st.subheader("👤 Pendaftaran pelanggan")

    with st.container(border=True):
        with st.form("form_pelanggan", clear_on_submit=True):
            kiri, kanan = st.columns(2)
            with kiri:
                id_p = st.text_input(
                    "ID pelanggan",
                    help="Identitas unik, contoh: P1. Tidak boleh ganda.")
                nama = st.text_input(
                    "Nama pelanggan", help="Nama lengkap yang akan tampil di struk.")
                nik = st.text_input(
                    "NIK (16 digit)", help="16 digit angka. Tabel hanya menampilkan 4 digit terakhir.")
            with kanan:
                no_hp = st.text_input(
                    "No. HP", help="Contoh: 081234567890 atau +6281234567890.")
                alamat = st.text_area(
                    "Alamat", help="Alamat lengkap sesuai identitas.")
                sim = st.selectbox(
                    "Jenis SIM", ["", "A", "C"],
                    format_func=lambda s: s or "Belum diisi",
                    help="A untuk Mobil, C untuk Motor. Boleh kosong untuk data lama.")
            kirim = st.form_submit_button("💾 Daftarkan pelanggan")

        if kirim:
            try:
                p = ctrl.daftarkan_pelanggan(
                    id_p, nama, nik=nik, no_hp=no_hp, alamat=alamat, sim=sim or None)
            except KESALAHAN as e:
                st.error(str(e))
            else:
                st.toast(f"{p.nama} berhasil didaftarkan.", icon="✅")
                simpan_pesan("success", f"Pelanggan {p.nama} berhasil didaftarkan.")
                st.rerun()

    st.subheader("📋 Data pelanggan")
    cari = st.text_input(
        "🔎 Cari nama", help="Ketik sebagian nama untuk menyaring tabel.")
    semua = ctrl.daftar_pelanggan()
    if cari.strip():
        kata = cari.strip().lower()
        semua = [p for p in semua if kata in p.nama.lower()]

    if semua:
        st.dataframe(
            [{"ID": p.id_pelanggan, "Nama": p.nama,
              "NIK": p.nik_tampil, "No. HP": p.no_hp or "-",
              "Alamat": p.alamat or "-", "SIM": p.sim or "-",
              "Jumlah sewa": len(p.get_riwayat())} for p in semua],
            hide_index=True)
        st.caption(f"Menampilkan {len(semua)} pelanggan. NIK disamarkan.")
    elif ctrl.daftar_pelanggan():
        st.info("Tidak ada pelanggan yang cocok. Ubah kata kunci pencarian.")
    else:
        st.info("Belum ada pelanggan terdaftar. Isi form di atas untuk mendaftar.")
