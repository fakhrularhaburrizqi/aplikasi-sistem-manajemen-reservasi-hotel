import streamlit as st
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from controllers.kamar_controller import KamarController
from controllers.reservasi_controller import ReservasiController
from views.auth_view import require_login
from views.ui_helper import (
    indikator_status_kamar,
    indikator_status_reservasi,
    legenda_status_kamar,
    legenda_status_reservasi,
    nama_tamu,
    badge_status_reservasi,
)

st.set_page_config(
    page_title="Dashboard - Sistem Reservasi Hotel",
    page_icon="🏨",
    layout="wide",
)

# Inisialisasi tabel database
init_db()

# Gate autentikasi: sembunyikan konten utama jika belum login
user = require_login()

st.title("🏨 Sistem Manajemen Reservasi Hotel")
st.caption("Aplikasi Manajemen Data Tamu, Kamar, dan Transaksi Reservasi Berbasis OOP & SQLite")
st.caption(
    f"Masuk sebagai **{user.nama_lengkap}** (`{user.username}`) — "
    f"Role: {'🔑 Admin (akses penuh)' if user.is_admin() else '🛎️ Resepsionis (akses terbatas)'}"
)

db = SessionLocal()
try:
    tamu_ctrl = TamuController(db)
    kamar_ctrl = KamarController(db)
    res_ctrl = ReservasiController(db)

    st.subheader("📊 Ringkasan Operasional Hotel")

    semua_tamu = tamu_ctrl.get_semua_tamu()
    semua_kamar = kamar_ctrl.get_semua_kamar()
    kamar_kosong = kamar_ctrl.cari_kamar_kosong()
    semua_reservasi = res_ctrl.get_semua_reservasi()
    reservasi_aktif = res_ctrl.get_reservasi_aktif()
    total_pemasukan = res_ctrl.get_total_pemasukan()

    baris_1 = st.columns(3)
    baris_1[0].metric("Total Kamar", f"{len(semua_kamar)} Unit")
    baris_1[1].metric("Kamar Tersedia", f"{len(kamar_kosong)} Unit")
    baris_1[2].metric("Kamar Terisi", f"{len(semua_kamar) - len(kamar_kosong)} Unit")

    baris_2 = st.columns(3)
    baris_2[0].metric("Tamu Terdaftar", f"{len(semua_tamu)} Orang")
    baris_2[1].metric("Reservasi Aktif", f"{len(reservasi_aktif)} Transaksi")
    baris_2[2].metric("Total Pendapatan", f"Rp{total_pemasukan:,.0f}")

    st.divider()

    kolom_kamar, kolom_reservasi = st.columns(2)

    with kolom_kamar:
        st.markdown("### 🛏️ Status Ketersediaan Kamar")
        legenda_status_kamar()
        if semua_kamar:
            st.dataframe(
                [
                    {
                        "Nomor Kamar": k.nomor_kamar,
                        "Tipe Kamar": k.tipe_kamar,
                        "Harga / Malam": f"Rp{k.harga:,.0f}",
                        "Status": indikator_status_kamar(k.status),
                    }
                    for k in semua_kamar
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Belum ada data kamar. Silakan tambahkan kamar melalui menu **Kamar** di sidebar.")

    with kolom_reservasi:
        st.markdown("### 📅 Reservasi Aktif Saat Ini")
        if reservasi_aktif:
            for res in reservasi_aktif:
                with st.container(border=True):
                    kol_a, kol_b = st.columns([3, 1])
                    with kol_a:
                        st.markdown(f"**{res.id_reservasi}** — {nama_tamu(res)}")
                        st.caption(
                            f"Check-in: {res.tgl_check_in.strftime('%d-%m-%Y')} · "
                            f"Check-out: {res.tgl_check_out.strftime('%d-%m-%Y')} · "
                            f"Kamar: {', '.join(d.nomor_kamar for d in res.daftar_detail)} · "
                            f"Total: Rp{res.total_harga:,.0f}"
                        )
                    with kol_b:
                        badge_status_reservasi(res.status)
        else:
            st.info("Belum ada reservasi aktif (Booked / Checked-In).")

    st.divider()
    st.markdown("### 🧾 Transaksi Reservasi Terakhir")
    if semua_reservasi:
        st.dataframe(
            [
                {
                    "ID Reservasi": r.id_reservasi,
                    "Nama Tamu": nama_tamu(r),
                    "Check-In": r.tgl_check_in.strftime("%d-%m-%Y"),
                    "Check-Out": r.tgl_check_out.strftime("%d-%m-%Y"),
                    "Kamar": ", ".join(d.nomor_kamar for d in r.daftar_detail),
                    "Status": indikator_status_reservasi(r.status),
                    "Total Harga": f"Rp{r.total_harga:,.0f}",
                }
                for r in sorted(semua_reservasi, key=lambda x: x.tgl_check_in, reverse=True)
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Belum ada transaksi reservasi.")
finally:
    db.close()
