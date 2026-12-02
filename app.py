import streamlit as st
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from controllers.kamar_controller import KamarController
from controllers.reservasi_controller import ReservasiController

st.set_page_config(
    page_title="Dashboard - Sistem Reservasi Hotel",
    page_icon="🏨",
    layout="wide",
)

# Inisialisasi tabel database
init_db()

st.title("🏨 Sistem Manajemen Reservasi Hotel")
st.caption("Aplikasi Manajemen Data Tamu, Kamar, dan Transaksi Reservasi Berbasis OOP & SQLite")

db = SessionLocal()
try:
    tamu_ctrl = TamuController(db)
    kamar_ctrl = KamarController(db)
    res_ctrl = ReservasiController(db)

    st.subheader("Ringkasan Operasional Hotel")

    semua_tamu = tamu_ctrl.get_semua_tamu()
    semua_kamar = kamar_ctrl.get_semua_kamar()
    kamar_kosong = kamar_ctrl.cari_kamar_kosong()
    semua_reservasi = res_ctrl.get_semua_reservasi()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Tamu Terdaftar", f"{len(semua_tamu)} Orang")
    col2.metric("Total Kamar", f"{len(semua_kamar)} Unit")
    col3.metric("Kamar Tersedia", f"{len(kamar_kosong)} Unit")
    col4.metric("Total Reservasi", f"{len(semua_reservasi)} Transaksi")

    st.divider()
    st.markdown("### Status Ketersediaan Kamar Saat Ini")
    if semua_kamar:
        st.dataframe(
            [
                {
                    "Nomor Kamar": k.nomor_kamar,
                    "Tipe Kamar": k.tipe_kamar,
                    "Harga / Malam": f"Rp{k.harga:,.0f}",
                    "Status": k.status,
                }
                for k in semua_kamar
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Belum ada data kamar. Silakan tambahkan kamar melalui menu **Kamar** di sidebar.")
finally:
    db.close()