import streamlit as st
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from models.tamu import TamuError, InvalidEmailError
from views.auth_view import require_login
from views.ui_helper import (
    indikator_status_reservasi,
    konfirmasi_hapus,
    sukses,
    tampilkan_kpi_operasional,
)

st.set_page_config(page_title="Manajemen Tamu", page_icon="👤", layout="wide")
init_db()

user = require_login()

st.title("👤 Manajemen Data Tamu")
st.caption("Tambah, cari, ubah, dan hapus data tamu hotel (Admin & Resepsionis).")

db = SessionLocal()
try:
    tamu_ctrl = TamuController(db)

    tampilkan_kpi_operasional(db)
    st.divider()

    tab_daftar, tab_tambah, tab_kelola = st.tabs(
        ["📋 Daftar & Cari Tamu", "➕ Registrasi Tamu Baru", "✏️ Edit / Hapus Tamu"]
    )

    # Tab 1: Daftar & Pencarian
    with tab_daftar:
        kata_kunci = st.text_input("Cari Tamu berdasarkan Nama:", placeholder="Ketik nama tamu...")
        daftar_tamu = (
            tamu_ctrl.cari_tamu_by_nama(kata_kunci)
            if kata_kunci.strip()
            else tamu_ctrl.get_semua_tamu()
        )

        st.caption(f"Menampilkan **{len(daftar_tamu)}** tamu.")
        if daftar_tamu:
            st.dataframe(
                [
                    {
                        "NIK": t.nik,
                        "Nama Lengkap": t.nama,
                        "Nomor Telepon": t.no_telp,
                        "Email": t.email or "-",
                    }
                    for t in daftar_tamu
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Data tamu tidak ditemukan.")

    # Tab 2: Registrasi Tamu Baru
    with tab_tambah:
        with st.form("form_tambah_tamu", clear_on_submit=True):
            nik_input = st.text_input("NIK (16 Digit Angka)", max_chars=16)
            nama_input = st.text_input("Nama Lengkap Tamu")
            telp_input = st.text_input("Nomor Telepon (Angka)")
            email_input = st.text_input("Email (opsional)", placeholder="nama@email.com")
            submit_tamu = st.form_submit_button("Simpan Data Tamu", type="primary")

            if submit_tamu:
                try:
                    tamu_baru = tamu_ctrl.tambah_tamu(
                        nik_input, nama_input, telp_input, email_input
                    )
                    sukses(
                        f"Tamu **{tamu_baru.nama}** (NIK: {tamu_baru.nik}) "
                        f"berhasil didaftarkan!"
                    )
                except (TamuError, InvalidEmailError) as e:
                    st.error(f"Validasi Gagal: {e}")
                except Exception as e:
                    st.error(f"Terjadi kesalahan: {e}")

    # Tab 3: Edit & Hapus Tamu
    with tab_kelola:
        semua_tamu = tamu_ctrl.get_semua_tamu()
        if not semua_tamu:
            st.info("Belum ada data tamu yang dapat dikelola.")
        else:
            opsi_tamu = {f"{t.nik} - {t.nama}": t for t in semua_tamu}
            pilihan_label = st.selectbox("Pilih Tamu:", list(opsi_tamu.keys()))
            tamu_terpilih = opsi_tamu[pilihan_label]

            reservasi_aktif = tamu_ctrl.get_reservasi_aktif_tamu(tamu_terpilih.nik)

            col_edit, col_hapus = st.columns(2)
            with col_edit:
                st.markdown("#### Perbarui Data Tamu")
                with st.form("form_edit_tamu"):
                    nama_baru = st.text_input("Nama Baru", value=tamu_terpilih.nama)
                    telp_baru = st.text_input("Nomor Telepon Baru", value=tamu_terpilih.no_telp)
                    email_baru = st.text_input(
                        "Email Baru", value=tamu_terpilih.email or ""
                    )
                    btn_update = st.form_submit_button("Simpan Perubahan", type="primary")

                    if btn_update:
                        try:
                            tamu_ctrl.update_tamu(
                                tamu_terpilih.nik, nama_baru, telp_baru, email_baru
                            )
                            sukses(f"Data tamu **{nama_baru}** berhasil diperbarui!", ulang=True)
                        except (TamuError, InvalidEmailError) as e:
                            st.error(f"Validasi Gagal: {e}")

            with col_hapus:
                st.markdown("#### Hapus Data Tamu")
                st.warning("⚠️ Tindakan ini akan menghapus data tamu secara permanen.")

                if reservasi_aktif:
                    st.error(
                        f"🚫 Tamu **{tamu_terpilih.nama}** tidak dapat dihapus karena masih "
                        f"memiliki reservasi aktif **{reservasi_aktif.id_reservasi}** "
                        f"(status: {reservasi_aktif.status})."
                    )
                    if reservasi_aktif.status:
                        st.caption(
                            f"Status reservasi: "
                            f"{indikator_status_reservasi(reservasi_aktif.status)}"
                        )
                else:
                    if konfirmasi_hapus(
                        key=f"hapus_tamu_{tamu_terpilih.nik}",
                        label_tombol="🗑️ Hapus Tamu Ini",
                        pesan=f"Tamu {tamu_terpilih.nama} (NIK: {tamu_terpilih.nik}) "
                              "akan dihapus permanen dari database.",
                    ):
                        try:
                            tamu_ctrl.hapus_tamu(tamu_terpilih.nik)
                            sukses(
                                f"Tamu **{tamu_terpilih.nama}** berhasil dihapus dari database!",
                                ulang=True,
                            )
                        except Exception as e:
                            st.error(f"Gagal menghapus tamu: {e}")
finally:
    db.close()
