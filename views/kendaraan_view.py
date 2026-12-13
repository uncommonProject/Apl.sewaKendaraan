"""View pengelolaan kendaraan: tambah, lihat, cari, filter, edit, hapus."""

import csv
import io

import streamlit as st

from controllers.rental_controller import KESALAHAN
from views.komponen import path_foto, simpan_foto, simpan_pesan

PREFIX_BARU = "kendaraan_baru_"


def detail(kendaraan):
    """Kapasitas untuk Mobil, CC untuk Motor."""
    if kendaraan.jenis() == "Mobil":
        return kendaraan.kapasitas
    if kendaraan.jenis() == "Motor":
        return kendaraan.cc
    return "-"


def status_label(kendaraan):
    return "🟢 Tersedia" if kendaraan.tersedia else "🔴 Disewa"


def tabel_armada(daftar):
    st.dataframe(
        [{"Jenis": k.jenis(), "Merek": k.merk, "Plat": k.plat,
          "Kapasitas/CC": detail(k),
          "Tarif/hari": f"Rp{k.tarif_per_hari:,.0f}",
          "Status": status_label(k)} for k in daftar],
        hide_index=True)


def buat_csv_armada(daftar):
    keluaran = io.StringIO()
    penulis = csv.writer(keluaran)
    penulis.writerow(["Jenis", "Merek", "Plat", "Kapasitas/CC", "Tarif/hari", "Status"])
    for k in daftar:
        penulis.writerow([k.jenis(), k.merk, k.plat, detail(k),
                          f"Rp{k.tarif_per_hari:,.0f}", status_label(k)])
    return keluaran.getvalue()


def _bersihkan_form(prefix):
    for kunci in list(st.session_state.keys()):
        if kunci.startswith(prefix):
            st.session_state.pop(kunci, None)


def _form_tambah(ctrl):
    with st.expander("➕ Tambah kendaraan baru"):
        if st.session_state.pop("_reset_kendaraan_baru", False):
            _bersihkan_form(PREFIX_BARU)
        with st.form("form_kendaraan_baru"):
            kiri, kanan = st.columns(2)
            with kiri:
                jenis = st.radio("Jenis", ["Mobil", "Motor"], horizontal=True,
                                 key=PREFIX_BARU + "jenis")
                plat = st.text_input("Plat nomor *", key=PREFIX_BARU + "plat",
                                     help="Contoh: G 1234 AB.")
                merk = st.text_input("Merek *", key=PREFIX_BARU + "merk",
                                     help="Contoh: Toyota Avanza.")
                foto = st.file_uploader(
                    "Foto kendaraan (opsional)", type=["jpg", "jpeg", "png"],
                    key=PREFIX_BARU + "foto")
            with kanan:
                tarif = st.number_input(
                    "Tarif per hari (Rp) *", min_value=1000, value=100000,
                    step=10000, key=PREFIX_BARU + "tarif",
                    help="Tarif dasar sebelum asuransi/diskon.")
                tambahan = st.number_input(
                    "Kapasitas kursi (Mobil) / CC (Motor) *", min_value=1,
                    value=5, key=PREFIX_BARU + "tambahan")
            kirim = st.form_submit_button("💾 Simpan kendaraan")
        if kirim:
            try:
                path_foto_baru = simpan_foto(foto, plat) if foto else None
                kendaraan = ctrl.tambah_kendaraan(
                    jenis, plat, merk, tarif, int(tambahan), foto=path_foto_baru)
            except (KESALAHAN, OSError) as kesalahan:
                st.error(str(kesalahan))
            else:
                st.session_state["_reset_kendaraan_baru"] = True
                simpan_pesan(
                    "success",
                    f"{kendaraan.jenis()} {kendaraan.merk} berhasil ditambahkan.")
                st.rerun()


def _form_edit(ctrl, kendaraan):
    kunci = f"edit_{kendaraan.plat}_"
    with st.form(f"form_edit_{kendaraan.plat}"):
        kiri, kanan = st.columns(2)
        with kiri:
            jenis = st.selectbox(
                "Jenis", ["Mobil", "Motor"], key=kunci + "jenis",
                index=0 if kendaraan.jenis() == "Mobil" else 1)
            plat = st.text_input("Plat nomor", value=kendaraan.plat,
                                 key=kunci + "plat")
            merk = st.text_input("Merek", value=kendaraan.merk,
                                 key=kunci + "merk")
        with kanan:
            tarif = st.number_input(
                "Tarif per hari (Rp)", min_value=1000,
                value=int(kendaraan.tarif_per_hari), step=10000,
                key=kunci + "tarif")
            nilai_tambahan = (kendaraan.kapasitas if kendaraan.jenis() == "Mobil"
                              else kendaraan.cc)
            tambahan = st.number_input(
                "Kapasitas kursi (Mobil) / CC (Motor)", min_value=1,
                value=int(nilai_tambahan), key=kunci + "tambahan")
            status = st.selectbox(
                "Status kendaraan", ["Tersedia", "Disewa"],
                index=0 if kendaraan.tersedia else 1, key=kunci + "status")
        foto = st.file_uploader(
            "Ganti foto (opsional)", type=["jpg", "jpeg", "png"],
            key=kunci + "foto")
        simpan = st.form_submit_button("💾 Simpan perubahan")

    if simpan:
        try:
            path_baru = simpan_foto(foto, plat) if foto else None
            hasil = ctrl.edit_kendaraan(
                kendaraan.plat, jenis, plat, merk, tarif, int(tambahan),
                tersedia=(status == "Tersedia"), foto=path_baru)
        except (KESALAHAN, OSError) as kesalahan:
            st.error(str(kesalahan))
        else:
            simpan_pesan("success",
                         f"Data {hasil.merk} ({hasil.plat}) berhasil diperbarui.")
            st.rerun()


def _aksi_hapus(ctrl, kendaraan):
    with st.container(border=True):
        st.markdown("**Hapus kendaraan**")
        st.caption("Kendaraan yang sedang disewa atau memiliki riwayat transaksi "
                   "tidak dapat dihapus.")
        konfirmasi = st.checkbox(
            "Saya yakin ingin menghapus kendaraan ini",
            key=f"konfirmasi_hapus_{kendaraan.plat}")
        if st.button("🗑️ Hapus kendaraan", disabled=not konfirmasi,
                     key=f"hapus_{kendaraan.plat}"):
            try:
                hasil = ctrl.hapus_kendaraan(kendaraan.plat)
            except KESALAHAN as kesalahan:
                st.error(str(kesalahan))
            else:
                simpan_pesan(
                    "success",
                    f"{hasil.merk} ({hasil.plat}) berhasil dihapus.")
                st.rerun()


def render(ctrl):
    st.subheader("🚙 Daftar armada")
    filter_kolom, cari_kolom = st.columns([1, 2])
    with filter_kolom:
        filter_jenis = st.radio(
            "Filter jenis", ["Semua", "Mobil", "Motor"], horizontal=True,
            key="filter_jenis_kendaraan")
    with cari_kolom:
        cari = st.text_input(
            "🔎 Cari merek atau plat", key="cari_kendaraan",
            help="Ketik sebagian nama merek atau plat nomor.")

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
        st.download_button(
            "⬇️ Unduh CSV armada", data=buat_csv_armada(daftar),
            file_name="laporan_armada.csv", mime="text/csv")
    else:
        st.info("Tidak ada kendaraan yang cocok. Ubah filter atau kata kunci.")

    _form_tambah(ctrl)

    if daftar:
        st.subheader("✏️ Edit & hapus kendaraan")
        st.caption("Buka salah satu kendaraan untuk mengubah data atau menghapusnya.")
    for kendaraan in daftar:
        label = (f"{kendaraan.jenis()} · {kendaraan.merk} ({kendaraan.plat}) · "
                 f"{status_label(kendaraan)}")
        with st.expander(label):
            info_kiri, info_kanan = st.columns([1, 2])
            with info_kiri:
                foto = path_foto(kendaraan.foto)
                if foto:
                    st.image(str(foto), use_container_width=True)
                else:
                    st.caption("Belum ada foto.")
            with info_kanan:
                st.write(f"**Jenis:** {kendaraan.jenis()}")
                st.write(f"**Merek:** {kendaraan.merk}")
                st.write(f"**Plat:** {kendaraan.plat}")
                st.write(f"**Tarif/hari:** Rp{kendaraan.tarif_per_hari:,.0f}")
                st.write(f"**Kapasitas/CC:** {detail(kendaraan)}")
                st.write(f"**Status:** {status_label(kendaraan)}")
            tab_edit, tab_hapus = st.tabs(["✏️ Edit", "🗑️ Hapus"])
            with tab_edit:
                _form_edit(ctrl, kendaraan)
            with tab_hapus:
                _aksi_hapus(ctrl, kendaraan)
