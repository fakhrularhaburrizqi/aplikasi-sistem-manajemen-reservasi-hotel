import streamlit as st

from controllers.auth_controller import AuthController, AuthError
from models.user import User
from views.ui_helper import tampilkan_flash_sukses


def require_login() -> User:
    """
    Gate autentikasi untuk app.py dan seluruh file di pages/.
    - Jika belum login: menyembunyikan konten utama dan menampilkan form Login + info akun demo,
      lalu menghentikan eksekusi halaman (st.stop()).
    - Jika sudah login: menampilkan info user + tombol Logout di sidebar lalu mengembalikan User.
    """
    auth = AuthController()
    user = auth.get_current_user()

    if user is None:
        tampilkan_form_login(auth)
        st.stop()

    tampilkan_sidebar(user, auth)
    tampilkan_flash_sukses()
    return user


def tampilkan_form_login(auth: AuthController):
    """Menampilkan form login yang bersih beserta info akun demo."""
    st.title("🔐 Login Sistem Manajemen Reservasi Hotel")
    st.caption("Silakan login terlebih dahulu untuk mengakses aplikasi.")

    kolom_kiri, kolom_tengah, kolom_kanan = st.columns([1, 1.4, 1])
    with kolom_tengah:
        with st.form("form_login"):
            st.subheader("Form Login")
            username = st.text_input("Username", placeholder="admin")
            password = st.text_input("Password", type="password", placeholder="••••••")
            tombol_login = st.form_submit_button(
                "Login", type="primary", use_container_width=True
            )

            if tombol_login:
                try:
                    user = auth.login(username, password)
                    st.session_state["flash_sukses"] = (
                        f"Login berhasil! Selamat datang, {user.nama_lengkap}."
                    )
                    st.rerun()
                except AuthError as e:
                    st.error(f"Login gagal: {e}")

        with st.expander("ℹ️ Akun Demo (klik untuk melihat)", expanded=True):
            st.caption("Gunakan salah satu akun berikut untuk menguji aplikasi:")
            st.dataframe(
                [
                    {
                        "Username": akun["username"],
                        "Password": akun["password"],
                        "Role": akun["role"].capitalize(),
                    }
                    for akun in auth.get_daftar_akun_demo()
                ],
                use_container_width=True,
                hide_index=True,
            )
            st.caption("🔑 Role **admin** = akses penuh · Role **resepsionis** = akses terbatas.")


def tampilkan_sidebar(user: User, auth: AuthController):
    """Menampilkan info user yang sedang login beserta tombol Logout di sidebar."""
    with st.sidebar:
        st.markdown("### 👤 Akun Aktif")
        st.markdown(f"**{user.nama_lengkap}**")
        st.caption(f"Username: `{user.username}`")
        if user.is_admin():
            st.badge("Admin - Akses Penuh", color="green", icon=":material/shield:")
        else:
            st.badge("Resepsionis - Akses Terbatas", color="blue", icon=":material/person:")

        if st.button("🚪 Logout", use_container_width=True, type="secondary"):
            auth.logout()
            st.session_state.pop("flash_sukses", None)
            st.toast("Anda berhasil logout.", icon="👋")
            st.rerun()
