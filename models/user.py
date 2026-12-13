ROLE_ADMIN = "admin"
ROLE_RESEPSIONIS = "resepsionis"

SEMUA_ROLE = (ROLE_ADMIN, ROLE_RESEPSIONIS)


class User:
    """Model pengguna sistem login (Admin atau Resepsionis)."""

    def __init__(self, username, nama_lengkap, role):
        self.username = str(username).strip()
        self.nama_lengkap = str(nama_lengkap).strip()
        self.role = str(role).strip().lower()

    def is_admin(self) -> bool:
        """Mengembalikan True jika role user adalah 'admin'."""
        return self.role == ROLE_ADMIN

    def get_info_user(self) -> str:
        return f"{self.nama_lengkap} (@{self.username}) | Role: {self.role}"

    def __str__(self) -> str:
        return self.get_info_user()

    def __repr__(self) -> str:
        return (
            f"User(username={self.username!r}, "
            f"nama_lengkap={self.nama_lengkap!r}, role={self.role!r})"
        )
