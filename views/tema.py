"""Tema dan banner judul untuk tampilan Streamlit.

CSS sengaja singkat: cukup untuk sidebar gelap, kartu metrik, tombol,
tabel, dan form. Tidak mengubah logika aplikasi.
"""

import streamlit as st


def terapkan_tema():
    """Memakai CSS bawaan Streamlit agar tampilan lebih rapi."""
    st.markdown("""
    <style>
        [data-testid="stSidebar"] { background-color: #0f172a; }
        [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
        [data-testid="stSidebar"] .stButton button {
            background-color: #0d9488; color: white; border-radius: 8px;
        }
        .block-container { padding-top: 1.2rem; }
        div[data-testid="stMetric"] {
            background: linear-gradient(135deg, #f0fdfa, #ffffff);
            border: 1px solid #99f6e4; border-radius: 12px; padding: 12px;
        }
        div[data-testid="stDataFrame"] {
            border: 1px solid #e2e8f0; border-radius: 12px;
        }
        div[data-testid="stForm"] {
            border: 1px solid #ccfbf1; border-radius: 12px; padding: 14px;
        }
        .hero {
            background: linear-gradient(120deg, #0d9488, #115e59);
            color: white; padding: 20px; border-radius: 14px; margin-bottom: 16px;
        }
        [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
            border-radius: 8px; padding: 4px 8px;
        }
        [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {
            background-color: #134e4a;
        }
        div[data-testid="stExpander"] {
            border: 1px solid #ccfbf1; border-radius: 10px;
        }
        .stButton button[kind="primary"] {
            background-color: #0d9488; border-color: #0d9488;
        }
        h1, h2, h3 { color: #115e59; }
    </style>
    """, unsafe_allow_html=True)


def hero(judul, ikon, subjudul=""):
    """Menampilkan banner judul bergradasi."""
    st.markdown(f"""
    <div class="hero">
        <div style="font-size: 1.8rem; font-weight: 700;">{ikon} {judul}</div>
        <div style="opacity: 0.9;">{subjudul}</div>
    </div>
    """, unsafe_allow_html=True)
