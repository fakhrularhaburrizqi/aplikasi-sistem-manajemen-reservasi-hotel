import streamlit as st
from database.db import SessionLocal, init_db
from controllers.kamar_controller import KamarController
from models.kamar import KamarError

st.set_page_config(page_title="Manajemen Kamar", page_icon="🛏️", layout="wide")
init_db()

st.title("🛏️ Manajemen Kamar Hotel")

db = SessionLocal()
try:
    kamar_ctrl = KamarController(db)

    tab_list_kamar, tab_tambah_kamar, tab_kelola_kamar = st.tabs(
        ["📋 Daftar Kamar", "➕ Tambah Kamar Baru", "⚙️ Ubah Harga / Status"]
    )

    with tab_list_kamar:
        filter_kosong = st.checkbox("Tampilkan hanya kamar yang Tersedia")
        list_kamar = kamar_ctrl.cari_kamar_kosong() if filter_kosong else kamar_ctrl.get_semua_kamar()

        if list_kamar:
            st.dataframe(
                [
                    {
                        "Nomor Kamar": k.nomor_kamar,
                        "Tipe Kamar": k.tipe_kamar,
                        "Harga per Malam": f"Rp{k.harga:,.0f}",
                        "Status": k.status,
                    }
                    for k in list_kamar
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Tidak ada data kamar yang sesuai.")

    with tab_tambah_kamar:
        with st.form("form_tambah_kamar", clear_on_submit=True):
            no_kamar = st.text_input("Nomor Kamar (contoh: 101, 202A)")
            tipe_kamar = st.selectbox("Tipe Kamar", ["Standard", "Deluxe", "Suite", "Executive"])
            harga_kamar = st.number_input("Harga per Malam (Rp)", min_value=50000, step=50000, value=350000)
            btn_kamar = st.form_submit_button("Tambah Kamar", type="primary")

            if btn_kamar:
                try:
                    k_baru = kamar_ctrl.tambah_kamar(no_kamar, tipe_kamar, harga_kamar)
                    st.success(f"Kamar **{k_baru.nomor_kamar}** ({k_baru.tipe_kamar}) berhasil ditambahkan!")
                except (KamarError, ValueError) as e:
                    st.error(f"Gagal menambah kamar: {e}")

    with tab_kelola_kamar:
        semua_kamar = kamar_ctrl.get_semua_kamar()
        if not semua_kamar:
            st.info("Belum ada kamar terdaftar.")
        else:
            opsi_kamar = {f"Kamar {k.nomor_kamar} ({k.tipe_kamar}) - {k.status}": k for k in semua_kamar}
            kamar_pilihan = opsi_kamar[st.selectbox("Pilih Kamar:", list(opsi_kamar.keys()))]

            col_h, col_s = st.columns(2)
            with col_h:
                st.markdown("#### Ubah Harga Kamar")
                harga_baru = st.number_input(
                    "Harga Baru (Rp)",
                    min_value=50000,
                    step=50000,
                    value=int(kamar_pilihan.harga),
                )
                if st.button("Update Harga"):
                    try:
                        kamar_ctrl.update_harga_kamar(kamar_pilihan.nomor_kamar, harga_baru)
                        st.success("Harga kamar berhasil diperbarui!")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

            with col_s:
                st.markdown("#### Ubah Status Manual")
                status_target = "Terisi" if kamar_pilihan.status == "Tersedia" else "Tersedia"
                if st.button(f"Ubah Status ke '{status_target}'"):
                    try:
                        kamar_ctrl.ubah_status_kamar(kamar_pilihan.nomor_kamar, status_target)
                        st.success(f"Status kamar diubah menjadi {status_target}!")
                        st.rerun()
                    except (KamarError, ValueError) as e:
                        st.error(str(e))
finally:
    db.close()