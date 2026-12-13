from datetime import date, timedelta

import streamlit as st
from database.db import SessionLocal, init_db
from controllers.laporan_controller import LaporanController, LaporanError
from views.auth_view import require_login
from views.ui_helper import (
    buat_csv,
    konfirmasi_hapus,
    legenda_status_reservasi,
    sukses,
)

st.set_page_config(page_title="Laporan Keuangan & Tamu", page_icon="📊", layout="wide")
init_db()

# Gate autentikasi (menyembunyikan konten utama jika belum login)
user = require_login()

st.title("📊 Laporan Keuangan & Berkas Laporan Tamu")
st.caption("Halaman khusus **Admin** untuk memantau keuangan hotel dan mengunduh berkas laporan tamu.")

# Pemisahan hak akses: hanya Admin yang boleh membuka halaman ini
if not user.is_admin():
    st.warning(
        "🔒 Halaman **Laporan Keuangan** hanya dapat diakses oleh **Admin**. "
        "Silakan kembali ke Dashboard."
    )
    st.stop()

db = SessionLocal()
try:
    laporan_ctrl = LaporanController(db)

    ringkasan = laporan_ctrl.get_ringkasan_keuangan()
    kol = st.columns(3)
    kol[0].metric("Total Pemasukan Reservasi", f"Rp{ringkasan['pemasukan']:,.0f}")
    kol[1].metric("Total Pengeluaran", f"Rp{ringkasan['pengeluaran']:,.0f}")
    kol[2].metric(
        "Laba Bersih",
        f"Rp{ringkasan['laba_bersih']:,.0f}",
        delta=f"{'+' if ringkasan['laba_bersih'] >= 0 else '-'}Rp{abs(ringkasan['laba_bersih']):,.0f}",
        delta_color="normal",
    )

    st.divider()

    tab_keuangan, tab_berkas = st.tabs(
        [
            "💰 Laporan Keuangan (Pemasukan vs Pengeluaran)",
            "🧾 Berkas Laporan Tamu Check-In & Check-Out",
        ]
    )

    # ---------------- TAB 1: LAPORAN KEUANGAN ----------------
    with tab_keuangan:
        st.markdown("### ➕ Catat Pengeluaran Operasional Hotel")
        with st.form("form_pengeluaran", clear_on_submit=True):
            col_tgl, col_kategori = st.columns(2)
            tanggal_pengeluaran = col_tgl.date_input(
                "Tanggal Pengeluaran", value=date.today()
            )
            kategori_pengeluaran = col_kategori.selectbox(
                "Kategori", LaporanController.KATEGORI_PENGELUARAN
            )
            keterangan_pengeluaran = st.text_input(
                "Keterangan", placeholder="Contoh: Pembayaran listrik lantai 1"
            )
            nominal_pengeluaran = st.number_input(
                "Nominal (Rp)", min_value=0, step=50000, value=0
            )
            btn_simpan_pengeluaran = st.form_submit_button(
                "💾 Simpan Pengeluaran", type="primary"
            )

            if btn_simpan_pengeluaran:
                try:
                    baru = laporan_ctrl.tambah_pengeluaran(
                        tanggal=tanggal_pengeluaran,
                        kategori=kategori_pengeluaran,
                        keterangan=keterangan_pengeluaran,
                        nominal=nominal_pengeluaran,
                    )
                    sukses(
                        f"Pengeluaran **{baru.kategori}** sebesar "
                        f"Rp{baru.nominal:,.0f} berhasil dicatat!"
                    )
                except LaporanError as e:
                    st.error(f"Gagal mencatat pengeluaran: {e}")

        st.divider()
        st.markdown("### 📒 Daftar Pengeluaran")

        semua_pengeluaran = laporan_ctrl.get_semua_pengeluaran()
        if semua_pengeluaran:
            kolom_pengeluaran = ["ID", "Tanggal", "Kategori", "Keterangan", "Nominal"]
            baris_pengeluaran = [
                [
                    p.id,
                    p.tanggal.strftime("%d-%m-%Y"),
                    p.kategori,
                    p.keterangan,
                    f"Rp{p.nominal:,.0f}",
                ]
                for p in semua_pengeluaran
            ]

            st.dataframe(
                [
                    dict(zip(kolom_pengeluaran, baris))
                    for baris in baris_pengeluaran
                ],
                use_container_width=True,
                hide_index=True,
            )

            col_tabel, col_hapus = st.columns([3, 1])
            with col_tabel:
                st.markdown(
                    f"**Total Pengeluaran:** Rp{laporan_ctrl.get_total_pengeluaran():,.0f} "
                    f"dari **{len(semua_pengeluaran)}** catatan."
                )
                st.download_button(
                    "⬇️ Download CSV Pengeluaran",
                    data=buat_csv(kolom_pengeluaran, baris_pengeluaran),
                    file_name="laporan_pengeluaran_hotel.csv",
                    mime="text/csv",
                )
            with col_hapus:
                st.markdown("#### 🗑️ Hapus Catatan")
                opsi_pengeluaran = {
                    f"{p.id} - {p.kategori} ({p.tanggal.strftime('%d-%m-%Y')})": p.id
                    for p in semua_pengeluaran
                }
                id_hapus = opsi_pengeluaran[
                    st.selectbox("Pilih catatan:", list(opsi_pengeluaran.keys()))
                ]
                if konfirmasi_hapus(
                    key=f"hapus_pengeluaran_{id_hapus}",
                    label_tombol="Hapus Catatan Pengeluaran",
                    pesan="Catatan pengeluaran ini akan dihapus permanen.",
                ):
                    try:
                        laporan_ctrl.hapus_pengeluaran(id_hapus)
                        sukses(
                            f"Catatan pengeluaran **#{id_hapus}** berhasil dihapus!",
                            ulang=True,
                        )
                    except LaporanError as e:
                        st.error(str(e))
        else:
            st.info("Belum ada catatan pengeluaran. Silakan input melalui form di atas.")

    # ---------------- TAB 2: BERKAS LAPORAN TAMU ----------------
    with tab_berkas:
        st.markdown("### 🔍 Filter Berkas Laporan")
        kol_1, kol_2, kol_3 = st.columns(3)
        tanggal_mulai = kol_1.date_input(
            "Dari Tanggal", value=date.today() - timedelta(days=30)
        )
        tanggal_akhir = kol_2.date_input("Sampai Tanggal", value=date.today())
        status_filter = kol_3.selectbox(
            "Status Reservasi",
            ["Semua", "Checked-In", "Checked-Out", "Booked", "Dibatalkan"],
        )

        if tanggal_akhir < tanggal_mulai:
            st.warning("⚠️ Tanggal akhir tidak boleh sebelum tanggal awal.")
        else:
            try:
                daftar_laporan = laporan_ctrl.get_laporan_reservasi(
                    status=status_filter,
                    tanggal_mulai=tanggal_mulai,
                    tanggal_akhir=tanggal_akhir,
                )
            except LaporanError as e:
                st.error(str(e))
                daftar_laporan = []

            st.divider()
            st.markdown("### 📄 Riwayat Tamu Menginap")
            legenda_status_reservasi()

            kolom_berkas = LaporanController.KOLOM_LAPORAN_TAMU
            baris_berkas = [
                LaporanController.baris_laporan_reservasi(r) for r in daftar_laporan
            ]

            if baris_berkas:
                st.dataframe(
                    [dict(zip(kolom_berkas, baris)) for baris in baris_berkas],
                    use_container_width=True,
                    hide_index=True,
                )
                total_tagihan = sum(r.total_harga for r in daftar_laporan)
                st.caption(
                    f"Menampilkan **{len(baris_berkas)}** data · "
                    f"Rentang **{tanggal_mulai.strftime('%d-%m-%Y')}** s.d. "
                    f"**{tanggal_akhir.strftime('%d-%m-%Y')}** · "
                    f"Status: **{status_filter}** · "
                    f"Total tagihan: **Rp{total_tagihan:,.0f}**"
                )

                st.download_button(
                    "⬇️ Download Berkas Laporan (CSV)",
                    data=buat_csv(kolom_berkas, baris_berkas),
                    file_name=(
                        f"berkas_laporan_tamu_"
                        f"{tanggal_mulai.strftime('%Y%m%d')}_"
                        f"{tanggal_akhir.strftime('%Y%m%d')}.csv"
                    ),
                    mime="text/csv",
                    type="primary",
                )
            else:
                st.info("Tidak ada data laporan yang sesuai dengan filter.")
finally:
    db.close()
