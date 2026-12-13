import streamlit as st
from database.db import SessionLocal, init_db
from controllers.kamar_controller import KamarController
from models.kamar import KamarError
from views.auth_view import require_login
from views.ui_helper import (
    indikator_status_kamar,
    legenda_status_kamar,
    konfirmasi_hapus,
    sukses,
    tampilkan_kpi_operasional,
)

st.set_page_config(page_title="Manajemen Kamar", page_icon="🛏️", layout="wide")
init_db()

# Gate autentikasi (menyembunyikan konten utama jika belum login)
user = require_login()

st.title("🛏️ Manajemen Kamar Hotel")
st.caption(
    "Role **Admin**: tambah, ubah, dan hapus kamar · "
    "Role **Resepsionis**: hanya dapat melihat daftar kamar."
)

db = SessionLocal()
try:
    kamar_ctrl = KamarController(db)

    tampilkan_kpi_operasional(db)
    st.divider()

    if user.is_admin():
        tab_list_kamar, tab_tambah_kamar, tab_kelola_kamar, tab_hapus_kamar = st.tabs(
            ["📋 Daftar Kamar", "➕ Tambah Kamar Baru", "⚙️ Ubah Harga / Status", "🗑️ Hapus Kamar"]
        )
    else:
        (tab_list_kamar,) = st.tabs(["📋 Daftar Kamar"])
        tab_tambah_kamar = tab_kelola_kamar = tab_hapus_kamar = None
        st.info(
            "ℹ️ Anda login sebagai **Resepsionis**. "
            "Penambahan, perubahan, dan penghapusan kamar hanya dapat dilakukan oleh **Admin**."
        )

    # Tab 1: Daftar Kamar (Admin & Resepsionis)
    with tab_list_kamar:
        kol_filter_1, kol_filter_2 = st.columns(2)
        with kol_filter_1:
            filter_status = st.selectbox(
                "Filter Status", ["Semua", "Tersedia", "Terisi"], key="filter_status_kamar"
            )
        with kol_filter_2:
            daftar_tipe = ["Semua"] + kamar_ctrl.get_daftar_tipe_kamar()
            filter_tipe = st.selectbox("Filter Tipe", daftar_tipe, key="filter_tipe_kamar")

        list_kamar = kamar_ctrl.filter_kamar(
            status=filter_status if filter_status != "Semua" else None,
            tipe_kamar=filter_tipe if filter_tipe != "Semua" else None,
        )

        legenda_status_kamar()
        if list_kamar:
            st.dataframe(
                [
                    {
                        "Nomor Kamar": k.nomor_kamar,
                        "Tipe Kamar": k.tipe_kamar,
                        "Harga per Malam": f"Rp{k.harga:,.0f}",
                        "Status": indikator_status_kamar(k.status),
                    }
                    for k in list_kamar
                ],
                use_container_width=True,
                hide_index=True,
            )
            st.caption(f"Menampilkan **{len(list_kamar)}** kamar.")
        else:
            st.info("Tidak ada data kamar yang sesuai dengan filter.")

    # Tab 2: Tambah Kamar (khusus Admin)
    if user.is_admin():
        with tab_tambah_kamar:
            with st.form("form_tambah_kamar", clear_on_submit=True):
                no_kamar = st.text_input("Nomor Kamar (contoh: 101, 202A)")
                tipe_kamar = st.selectbox("Tipe Kamar", ["Standard", "Deluxe", "Suite", "Executive"])
                harga_kamar = st.number_input(
                    "Harga per Malam (Rp)", min_value=50000, step=50000, value=350000
                )
                btn_kamar = st.form_submit_button("Tambah Kamar", type="primary")

                if btn_kamar:
                    try:
                        k_baru = kamar_ctrl.tambah_kamar(no_kamar, tipe_kamar, harga_kamar)
                        sukses(
                            f"Kamar **{k_baru.nomor_kamar}** ({k_baru.tipe_kamar}) "
                            f"berhasil ditambahkan ke database!"
                        )
                    except (KamarError, ValueError) as e:
                        st.error(f"Gagal menambah kamar: {e}")

        # Tab 3: Ubah Harga / Status (khusus Admin)
        with tab_kelola_kamar:
            semua_kamar = kamar_ctrl.get_semua_kamar()
            if not semua_kamar:
                st.info("Belum ada kamar terdaftar.")
            else:
                opsi_kamar = {
                    f"Kamar {k.nomor_kamar} ({k.tipe_kamar}) - {k.status}": k
                    for k in semua_kamar
                }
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
                    if st.button("💾 Update Harga", use_container_width=True):
                        try:
                            kamar_ctrl.update_harga_kamar(kamar_pilihan.nomor_kamar, harga_baru)
                            sukses(
                                f"Harga kamar **{kamar_pilihan.nomor_kamar}** "
                                f"berhasil diperbarui menjadi Rp{harga_baru:,.0f}!",
                                ulang=True,
                            )
                        except ValueError as e:
                            st.error(str(e))

                with col_s:
                    st.markdown("#### Ubah Status Manual")
                    status_target = "Terisi" if kamar_pilihan.status == "Tersedia" else "Tersedia"
                    if st.button(f"🔁 Ubah Status ke '{status_target}'", use_container_width=True):
                        try:
                            kamar_ctrl.ubah_status_kamar(kamar_pilihan.nomor_kamar, status_target)
                            sukses(
                                f"Status kamar **{kamar_pilihan.nomor_kamar}** "
                                f"berhasil diubah menjadi {status_target}!",
                                ulang=True,
                            )
                        except (KamarError, ValueError) as e:
                            st.error(str(e))

        # Tab 4: Hapus Kamar (khusus Admin, dengan konfirmasi)
        with tab_hapus_kamar:
            st.warning("⚠️ Penghapusan kamar bersifat permanen dan tidak dapat dibatalkan.")
            semua_kamar = kamar_ctrl.get_semua_kamar()
            if not semua_kamar:
                st.info("Belum ada kamar terdaftar.")
            else:
                opsi_hapus = {
                    f"Kamar {k.nomor_kamar} ({k.tipe_kamar}) - {k.status}": k.nomor_kamar
                    for k in semua_kamar
                }
                nomor_terpilih = opsi_hapus[
                    st.selectbox("Pilih kamar yang akan dihapus:", list(opsi_hapus.keys()))
                ]

                reservasi_aktif = kamar_ctrl.get_reservasi_aktif_kamar(nomor_terpilih)
                if reservasi_aktif:
                    st.error(
                        f"🚫 Kamar **{nomor_terpilih}** tidak dapat dihapus karena sedang dipakai "
                        f"reservasi aktif **{reservasi_aktif.id_reservasi}** "
                        f"(status: {reservasi_aktif.status})."
                    )
                else:
                    if konfirmasi_hapus(
                        key=f"hapus_kamar_{nomor_terpilih}",
                        label_tombol="🗑️ Hapus Kamar Ini",
                        pesan=f"Kamar {nomor_terpilih} akan dihapus permanen dari database.",
                    ):
                        try:
                            kamar_ctrl.hapus_kamar(nomor_terpilih)
                            sukses(
                                f"Kamar **{nomor_terpilih}** berhasil dihapus dari database!",
                                ulang=True,
                            )
                        except (KamarError, ValueError) as e:
                            st.error(f"Gagal menghapus kamar: {e}")
finally:
    db.close()
