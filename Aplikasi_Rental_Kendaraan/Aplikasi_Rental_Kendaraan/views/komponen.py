"""Komponen bersama untuk semua halaman Streamlit."""

from pathlib import Path

import streamlit as st

from controllers.rental_controller import RentalController
from views.tema import hero, terapkan_tema

DATA_PATH = Path(__file__).resolve().parent.parent / "database" / "data.json"


@st.cache_resource
def ambil_controller():
    """Satu controller dipakai bersama oleh semua halaman."""
    return RentalController(path=str(DATA_PATH))


def simpan_pesan(jenis, teks):
    """Menyimpan pesan agar tampil setelah halaman dimuat ulang."""
    st.session_state["pesan"] = (jenis, teks)


def tampilkan_pesan():
    pesan = st.session_state.pop("pesan", None)
    if pesan:
        (st.success if pesan[0] == "success" else st.error)(pesan[1])


def siapkan_halaman(judul, ikon, subjudul=""):
    """Menyiapkan halaman: layout lebar, tema, banner, dan pesan."""
    st.set_page_config(
        page_title=f"{judul} - Rental Kendaraan", page_icon=ikon, layout="wide")
    terapkan_tema()
    hero(judul, ikon, subjudul)
    tampilkan_pesan()
    return ambil_controller()
