from datetime import date, timedelta
import streamlit as st
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from controllers.kamar_controller import KamarController
from controllers.reservasi_controller import ReservasiController
from models.tamu import TamuError
from models.kamar import KamarError
from models.reservasi import ReservasiError

st.set_page_config(page_title="Manajemen Reservasi", page_icon="📅", layout="wide")
init_db()

st.title("📅 Transaksi Reservasi & Struk")

db = SessionLocal()
try:
    tamu_ctrl = TamuController(db)
    kamar_ctrl = KamarController(db)
    res_ctrl = ReservasiController(db)

    tab_buat, tab_riwayat = st.tabs(["➕ Buat Reservasi Baru", "🧾 Riwayat Reservasi, Struk & Check-Out"])

    # Tab 1: Buat Reservasi Baru
    with tab_buat:
        semua_tamu = tamu_ctrl.get_semua_tamu()
        kamar_tersedia = kamar_ctrl.cari_kamar_kosong()

        if not semua_tamu:
            st.warning("Belum ada data tamu. Daftarkan tamu terlebih dahulu di menu **Tamu**.")
        elif not kamar_tersedia:
            st.warning("Seluruh kamar sedang terisi atau belum ada kamar terdaftar.")
        else:
            with st.form("form_buat_reservasi"):
                id_res = st.text_input("ID Reservasi", value=f"RSV-{len(res_ctrl.get_semua_reservasi()) + 1:03d}")

                opsi_tamu = {f"{t.nama} (NIK: {t.nik})": t.nik for t in semua_tamu}
                pilihan_tamu = st.selectbox("Pilih Tamu Pemesan:", list(opsi_tamu.keys()))
                nik_terpilih = opsi_tamu[pilihan_tamu]

                opsi_kamar = {
                    f"Kamar {k.nomor_kamar} - {k.tipe_kamar} (Rp{k.harga:,.0f}/malam)": k.nomor_kamar
                    for k in kamar_tersedia
                }
                pilihan_kamar = st.multiselect("Pilih Kamar (bisa lebih dari satu):", list(opsi_kamar.keys()))
                nomor_kamar_terpilih = [opsi_kamar[label] for label in pilihan_kamar]

                col_in, col_out = st.columns(2)
                tgl_in = col_in.date_input("Tanggal Check-In", value=date.today())
                tgl_out = col_out.date_input("Tanggal Check-Out", value=date.today() + timedelta(days=1))

                btn_reservasi = st.form_submit_button("Konfirmasi & Simpan Reservasi", type="primary")

                if btn_reservasi:
                    try:
                        res_baru = res_ctrl.buat_reservasi(
                            id_reservasi=id_res.strip(),
                            nik_tamu=nik_terpilih,
                            daftar_nomor_kamar=nomor_kamar_terpilih,
                            tgl_check_in=tgl_in,
                            tgl_check_out=tgl_out,
                        )
                        st.success(
                            f"Reservasi **{res_baru.id_reservasi}** berhasil dibuat! "
                            f"Total Tagihan: **Rp{res_baru.total_harga:,.0f}**"
                        )
                        st.code(res_ctrl.cetak_struk_reservasi(res_baru.id_reservasi), language="text")
                    except (ReservasiError, KamarError, TamuError) as e:
                        st.error(f"Reservasi Gagal: {e}")

    # Tab 2: Riwayat Reservasi, Struk & Check-Out
    with tab_riwayat:
        semua_res = res_ctrl.get_semua_reservasi()

        if not semua_res:
            st.info("Belum ada transaksi reservasi.")
        else:
            st.dataframe(
                [
                    {
                        "ID Reservasi": r.id_reservasi,
                        "Nama Tamu": r.tamu.nama,
                        "NIK": r.nik_tamu,
                        "Check-In": r.tgl_check_in.strftime("%d-%m-%Y"),
                        "Check-Out": r.tgl_check_out.strftime("%d-%m-%Y"),
                        "Kamar Dipesan": ", ".join(d.nomor_kamar for d in r.daftar_detail),
                        "Total Harga": f"Rp{r.total_harga:,.0f}",
                    }
                    for r in semua_res
                ],
                use_container_width=True,
                hide_index=True,
            )

            st.divider()
            opsi_res = {f"{r.id_reservasi} - {r.tamu.nama}": r.id_reservasi for r in semua_res}
            id_terpilih = opsi_res[st.selectbox("Pilih Reservasi untuk Cetak Struk / Check-Out:", list(opsi_res.keys()))]

            col_struk, col_checkout = st.columns([2, 1])
            with col_struk:
                st.markdown("#### Pratinjau Struk Pembayaran")
                st.code(res_ctrl.cetak_struk_reservasi(id_terpilih), language="text")

            with col_checkout:
                st.markdown("#### Proses Check-Out")
                st.write("Menekan tombol di bawah akan mengembalikan status kamar menjadi **Tersedia**.")
                if st.button("Selesaikan Check-Out Kamar", type="primary"):
                    try:
                        res_ctrl.check_out_reservasi(id_terpilih)
                        st.success(f"Check-out untuk reservasi **{id_terpilih}** selesai! Kamar kini Tersedia.")
                        st.rerun()
                    except ReservasiError as e:
                        st.error(str(e))
finally:
    db.close()