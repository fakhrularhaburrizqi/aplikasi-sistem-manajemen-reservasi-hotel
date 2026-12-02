import streamlit as st
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from models.tamu import TamuError

st.set_page_config(page_title="Manajemen Tamu", page_icon="👤", layout="wide")
init_db()

st.title("👤 Manajemen Data Tamu")

db = SessionLocal()
try:
    tamu_ctrl = TamuController(db)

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

        if daftar_tamu:
            st.dataframe(
                [
                    {
                        "NIK": t.nik,
                        "Nama Lengkap": t.nama,
                        "Nomor Telepon": t.no_telp,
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
            submit_tamu = st.form_submit_button("Simpan Data Tamu", type="primary")

            if submit_tamu:
                try:
                    tamu_baru = tamu_ctrl.tambah_tamu(nik_input, nama_input, telp_input)
                    st.success(f"Tamu **{tamu_baru.nama}** (NIK: {tamu_baru.nik}) berhasil didaftarkan!")
                except TamuError as e:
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

            col_edit, col_hapus = st.columns(2)
            with col_edit:
                st.markdown("#### Perbarui Data Tamu")
                with st.form("form_edit_tamu"):
                    nama_baru = st.text_input("Nama Baru", value=tamu_terpilih.nama)
                    telp_baru = st.text_input("Nomor Telepon Baru", value=tamu_terpilih.no_telp)
                    btn_update = st.form_submit_button("Simpan Perubahan")

                    if btn_update:
                        try:
                            tamu_ctrl.update_tamu(tamu_terpilih.nik, nama_baru, telp_baru)
                            st.success("Data tamu berhasil diperbarui!")
                            st.rerun()
                        except TamuError as e:
                            st.error(f"Validasi Gagal: {e}")

            with col_hapus:
                st.markdown("#### Hapus Data Tamu")
                st.warning("Tindakan ini akan menghapus data tamu secara permanen.")
                if st.button("Hapus Tamu Ini", type="secondary"):
                    try:
                        tamu_ctrl.hapus_tamu(tamu_terpilih.nik)
                        st.success("Data tamu berhasil dihapus!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menghapus tamu (pastikan tidak terikat reservasi): {e}")
finally:
    db.close()