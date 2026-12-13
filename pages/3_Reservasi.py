from datetime import date, timedelta

import streamlit as st
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from controllers.kamar_controller import KamarController
from controllers.reservasi_controller import ReservasiController
from models.tamu import TamuError
from models.kamar import KamarError
from models.reservasi import (
    ReservasiError,
    STATUS_BOOKED,
    STATUS_CHECKED_IN,
    STATUS_CHECKED_OUT,
    STATUS_DIBATALKAN,
    SEMUA_STATUS_RESERVASI,
)
from views.auth_view import require_login
from views.ui_helper import (
    indikator_status_reservasi,
    legenda_status_reservasi,
    badge_status_reservasi,
    konfirmasi_aksi,
    konfirmasi_hapus,
    nama_tamu,
    sukses,
    tampilkan_kpi_operasional,
)

st.set_page_config(page_title="Manajemen Reservasi", page_icon="📅", layout="wide")
init_db()

# Gate autentikasi (menyembunyikan konten utama jika belum login)
user = require_login()

st.title("📅 Transaksi Reservasi & Struk")
st.caption(
    "Buat reservasi, proses Check-In / Check-Out, dan kelola status reservasi. "
    + ("Admin juga dapat menghapus data reservasi." if user.is_admin()
       else "Penghapusan data reservasi hanya untuk Admin.")
)

db = SessionLocal()
try:
    tamu_ctrl = TamuController(db)
    kamar_ctrl = KamarController(db)
    res_ctrl = ReservasiController(db)

    tampilkan_kpi_operasional(db)
    st.divider()

    tab_buat, tab_riwayat = st.tabs(
        ["➕ Buat Reservasi Baru", "🧾 Riwayat Reservasi, Struk & Status"]
    )

    # Tab 1: Buat Reservasi Baru
    with tab_buat:
        semua_tamu = tamu_ctrl.get_semua_tamu()
        kamar_tersedia = kamar_ctrl.cari_kamar_kosong()

        if not semua_tamu:
            st.warning("Belum ada data tamu. Daftarkan tamu terlebih dahulu di menu **Tamu**.")
        elif not kamar_tersedia:
            st.warning("Seluruh kamar sedang terisi atau belum ada kamar terdaftar.")
        else:
            # --- Tanggal Check-In / Check-Out (otomatis tervalidasi) ---
            st.markdown("#### 📅 Pilih Tanggal Menginap")
            col_in, col_out = st.columns(2)

            # Default tanggal check-in = hari ini
            tgl_in = col_in.date_input(
                "Tanggal Check-In",
                value=date.today(),
                min_value=date.today(),
            )

            # Check-Out otomatis minimal tanggal check-in + 1 hari
            batas_checkout = tgl_in + timedelta(days=1)
            kunci_checkout = "res_tgl_checkout"
            if kunci_checkout not in st.session_state:
                st.session_state[kunci_checkout] = batas_checkout
            elif st.session_state[kunci_checkout] <= tgl_in:
                st.session_state[kunci_checkout] = batas_checkout

            tgl_out = col_out.date_input(
                "Tanggal Check-Out",
                min_value=batas_checkout,
                key=kunci_checkout,
            )

            jumlah_malam = (tgl_out - tgl_in).days
            st.caption(
                f"⏳ Durasi menginap: **{jumlah_malam} malam** — "
                "Check-Out otomatis dibatasi minimal **1 hari setelah Check-In** "
                "sehingga tidak bisa memilih tanggal check-out di belakang atau sama dengan check-in."
            )

            with st.form("form_buat_reservasi"):
                id_res = st.text_input(
                    "ID Reservasi",
                    value=f"RSV-{len(res_ctrl.get_semua_reservasi()) + 1:03d}",
                )

                opsi_tamu = {f"{t.nama} (NIK: {t.nik})": t.nik for t in semua_tamu}
                pilihan_tamu = st.selectbox("Pilih Tamu Pemesan:", list(opsi_tamu.keys()))
                nik_terpilih = opsi_tamu[pilihan_tamu]

                opsi_kamar = {
                    f"Kamar {k.nomor_kamar} - {k.tipe_kamar} (Rp{k.harga:,.0f}/malam)": k.nomor_kamar
                    for k in kamar_tersedia
                }
                pilihan_kamar = st.multiselect(
                    "Pilih Kamar (bisa lebih dari satu):", list(opsi_kamar.keys())
                )
                nomor_kamar_terpilih = [opsi_kamar[label] for label in pilihan_kamar]

                st.caption(
                    f"Tanggal Check-In: **{tgl_in.strftime('%d-%m-%Y')}** · "
                    f"Tanggal Check-Out: **{tgl_out.strftime('%d-%m-%Y')}** · "
                    f"Durasi: **{jumlah_malam} malam**"
                )

                btn_reservasi = st.form_submit_button(
                    "Konfirmasi & Simpan Reservasi", type="primary"
                )

                if btn_reservasi:
                    try:
                        res_baru = res_ctrl.buat_reservasi(
                            id_reservasi=id_res.strip(),
                            nik_tamu=nik_terpilih,
                            daftar_nomor_kamar=nomor_kamar_terpilih,
                            tgl_check_in=tgl_in,
                            tgl_check_out=tgl_out,
                        )
                        sukses(
                            f"Reservasi **{res_baru.id_reservasi}** berhasil dibuat! "
                            f"Durasi **{jumlah_malam} malam** · "
                            f"Total Tagihan: **Rp{res_baru.total_harga:,.0f}**"
                        )
                        st.code(
                            res_ctrl.cetak_struk_reservasi(res_baru.id_reservasi),
                            language="text",
                        )
                    except (ReservasiError, KamarError, TamuError) as e:
                        st.error(f"Reservasi Gagal: {e}")

    # Tab 2: Riwayat Reservasi, Struk & Status
    with tab_riwayat:
        semua_res = res_ctrl.get_semua_reservasi()

        # Filter status reservasi
        filter_status = st.selectbox(
            "Filter Status Reservasi:",
            ["Semua"] + list(SEMUA_STATUS_RESERVASI),
            key="filter_status_reservasi",
        )
        daftar_res = res_ctrl.get_reservasi_by_status(
            filter_status if filter_status != "Semua" else None
        )

        legenda_status_reservasi()

        if not semua_res:
            st.info("Belum ada transaksi reservasi.")
        elif not daftar_res:
            st.info(f"Tidak ada reservasi dengan status **{filter_status}**.")
        else:
            st.dataframe(
                [
                    {
                        "ID Reservasi": r.id_reservasi,
                        "Nama Tamu": nama_tamu(r),
                        "NIK": r.nik_tamu,
                        "Check-In": r.tgl_check_in.strftime("%d-%m-%Y"),
                        "Check-Out": r.tgl_check_out.strftime("%d-%m-%Y"),
                        "Kamar Dipesan": ", ".join(d.nomor_kamar for d in r.daftar_detail),
                        "Status": indikator_status_reservasi(r.status),
                        "Total Harga": f"Rp{r.total_harga:,.0f}",
                    }
                    for r in daftar_res
                ],
                use_container_width=True,
                hide_index=True,
            )

            st.divider()
            opsi_res = {
                f"{r.id_reservasi} - {nama_tamu(r)} ({r.status})": r.id_reservasi
                for r in daftar_res
            }
            id_terpilih = opsi_res[
                st.selectbox(
                    "Pilih Reservasi untuk Cetak Struk / Proses Status:",
                    list(opsi_res.keys()),
                )
            ]
            res_terpilih = res_ctrl.cari_reservasi_by_id(id_terpilih)

            col_struk, col_aksi = st.columns([3, 2])

            with col_struk:
                st.markdown("#### 🧾 Pratinjau Struk Pembayaran")
                st.code(res_ctrl.cetak_struk_reservasi(id_terpilih), language="text")

            with col_aksi:
                st.markdown("#### ⚙️ Status & Aksi Reservasi")
                st.write("Status saat ini:")
                badge_status_reservasi(res_terpilih.status)
                st.caption(
                    f"Check-in: {res_terpilih.tgl_check_in.strftime('%d-%m-%Y')} · "
                    f"Check-out: {res_terpilih.tgl_check_out.strftime('%d-%m-%Y')} · "
                    f"Total: Rp{res_terpilih.total_harga:,.0f}"
                )

                # --- Check-In ---
                if res_terpilih.status == STATUS_BOOKED:
                    if st.button("✅ Proses Check-In Tamu", use_container_width=True):
                        try:
                            res_ctrl.check_in_reservasi(id_terpilih)
                            sukses(
                                f"Check-in untuk reservasi **{id_terpilih}** berhasil! "
                                "Status kini **Checked-In**.",
                                ulang=True,
                            )
                        except ReservasiError as e:
                            st.error(str(e))
                elif res_terpilih.status == STATUS_CHECKED_IN:
                    st.info("Tamu sedang menginap (Checked-In).")

                # --- Check-Out (dengan konfirmasi) ---
                if res_terpilih.status in (STATUS_BOOKED, STATUS_CHECKED_IN):
                    if konfirmasi_aksi(
                        label_tombol="🛏️ Selesaikan Check-Out",
                        key=f"checkout_{id_terpilih}",
                        pesan="Kamar akan dikembalikan statusnya menjadi Tersedia.",
                        teks_checkbox="Saya yakin ingin menyelesaikan check-out ini",
                        label_konfirmasi="Ya, Check-Out Sekarang",
                        icon=":material/login:",
                    ):
                        try:
                            res_ctrl.check_out_reservasi(id_terpilih)
                            sukses(
                                f"Check-out untuk reservasi **{id_terpilih}** selesai! "
                                "Kamar kini **Tersedia**.",
                                ulang=True,
                            )
                        except ReservasiError as e:
                            st.error(str(e))

                # --- Batalkan (dengan konfirmasi) ---
                if res_terpilih.status in (STATUS_BOOKED, STATUS_CHECKED_IN):
                    if konfirmasi_aksi(
                        label_tombol="⛔ Batalkan Reservasi",
                        key=f"batal_{id_terpilih}",
                        pesan="Reservasi akan berstatus Dibatalkan dan kamar dibebaskan.",
                        teks_checkbox="Saya yakin ingin membatalkan reservasi ini",
                        label_konfirmasi="Ya, Batalkan Reservasi",
                        icon=":material/cancel:",
                    ):
                        try:
                            res_ctrl.batalkan_reservasi(id_terpilih)
                            sukses(
                                f"Reservasi **{id_terpilih}** berhasil dibatalkan. "
                                "Kamar kembali **Tersedia**.",
                                ulang=True,
                            )
                        except ReservasiError as e:
                            st.error(str(e))

                if res_terpilih.status in (STATUS_CHECKED_OUT, STATUS_DIBATALKAN):
                    st.caption(f"Reservasi ini sudah berakhir dengan status **{res_terpilih.status}**.")

                # --- Hapus Data Reservasi (khusus Admin, dengan konfirmasi) ---
                if user.is_admin():
                    st.divider()
                    st.markdown("#### 🗑️ Hapus Data Reservasi")
                    if konfirmasi_hapus(
                        key=f"hapus_res_{id_terpilih}",
                        label_tombol="Hapus Reservasi Ini",
                        pesan=(
                            f"Reservasi {id_terpilih} beserta seluruh detail kamarnya "
                            "akan dihapus permanen dari database."
                        ),
                    ):
                        try:
                            res_ctrl.hapus_reservasi(id_terpilih)
                            sukses(
                                f"Reservasi **{id_terpilih}** berhasil dihapus dari database!",
                                ulang=True,
                            )
                        except ReservasiError as e:
                            st.error(str(e))
finally:
    db.close()
