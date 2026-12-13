from models.user import User, ROLE_ADMIN, ROLE_RESEPSIONIS


class AuthError(Exception):
    """Base exception untuk seluruh error autentikasi login."""


class InputKosongError(AuthError):
    """Dilempar jika username atau password tidak diisi."""


class UsernameTidakDitemukanError(AuthError):
    """Dilempar jika username tidak terdaftar pada sistem."""


class PasswordSalahError(AuthError):
    """Dilempar jika password tidak cocok dengan username."""


class AuthController:
    """Mengelola sesi login user memakai st.session_state['current_user']."""

    SESSION_KEY = "current_user"

    # Dua akun default untuk keperluan demo / uji coba
    AKUN_DEMO = {
        "admin": {
            "password": "123",
            "nama_lengkap": "Administrator Hotel",
            "role": ROLE_ADMIN,
        },
        "resepsionis": {
            "password": "123",
            "nama_lengkap": "Resepsionis Hotel",
            "role": ROLE_RESEPSIONIS,
        },
    }

    def __init__(self, session_state=None):
        """session_state bisa berupa dict (untuk unit test) atau st.session_state."""
        self._session_state = session_state

    @property
    def session_state(self):
        if self._session_state is not None:
            return self._session_state
        import streamlit as st
        return st.session_state

    def login(self, username, password) -> User:
        """Memvalidasi kredensial lalu menyimpan User ke sesi Streamlit."""
        username_bersih = str(username or "").strip()
        password_bersih = str(password or "")

        if not username_bersih or not password_bersih:
            raise InputKosongError("Username dan password wajib diisi!")

        akun = self.AKUN_DEMO.get(username_bersih.lower())
        if not akun:
            raise UsernameTidakDitemukanError(
                f"Username '{username_bersih}' tidak ditemukan di sistem!"
            )
        if password_bersih != akun["password"]:
            raise PasswordSalahError("Password salah. Periksa kembali password Anda!")

        user = User(
            username=username_bersih.lower(),
            nama_lengkap=akun["nama_lengkap"],
            role=akun["role"],
        )
        self.session_state[self.SESSION_KEY] = user
        return user

    def logout(self):
        """Menghapus sesi login user yang sedang aktif."""
        self.session_state.pop(self.SESSION_KEY, None)

    def get_current_user(self) -> User | None:
        """Mengambil objek User yang sedang login (None jika belum login)."""
        data = self.session_state.get(self.SESSION_KEY)
        if isinstance(data, User):
            return data
        if isinstance(data, dict):
            try:
                return User(
                    username=data.get("username", ""),
                    nama_lengkap=data.get("nama_lengkap", ""),
                    role=data.get("role", ""),
                )
            except Exception:
                return None
        return None

    def is_logged_in(self) -> bool:
        return self.get_current_user() is not None

    def is_admin(self) -> bool:
        user = self.get_current_user()
        return bool(user and user.is_admin())

    def get_daftar_akun_demo(self) -> list[dict]:
        """Mengembalikan daftar akun demo (tanpa password) untuk ditampilkan."""
        return [
            {
                "username": username,
                "password": akun["password"],
                "nama_lengkap": akun["nama_lengkap"],
                "role": akun["role"],
            }
            for username, akun in self.AKUN_DEMO.items()
        ]
