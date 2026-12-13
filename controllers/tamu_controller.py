from sqlalchemy.orm import Session
from database.models_db import TamuDB, ReservasiDB
from models.tamu import Tamu, TamuError
from models.reservasi import STATUS_AKTIF


class TamuController:
    def __init__(self, db: Session):
        self.db = db

    def tambah_tamu(self, nik: str, nama: str, no_telp: str, email: str | None = None) -> TamuDB:
        """Memvalidasi input menggunakan Class Tamu lalu menyimpannya ke database."""
        # 1. Jalankan validasi OOP (memicu InvalidNIKError / InvalidNamaError / InvalidNoTelpError jika salah)
        tamu_obj = Tamu(nik=nik, nama=nama, no_telp=no_telp, email=email)

        # 2. Cek duplikasi NIK di database
        existing = self.db.query(TamuDB).filter(TamuDB.nik == tamu_obj.nik).first()
        if existing:
            raise TamuError(f"Tamu dengan NIK {tamu_obj.nik} sudah terdaftar!")

        # 3. Simpan ke database
        tamu_db = TamuDB(
            nik=tamu_obj.nik,
            nama=tamu_obj.nama,
            no_telp=tamu_obj.no_telp,
            email=tamu_obj.email,
        )
        self.db.add(tamu_db)
        self.db.commit()
        self.db.refresh(tamu_db)
        return tamu_db

    def get_semua_tamu(self) -> list[TamuDB]:
        """Mengambil seluruh data tamu dari database."""
        return self.db.query(TamuDB).all()

    def cari_tamu_by_nik(self, nik: str) -> TamuDB | None:
        """Mencari satu data tamu berdasarkan NIK."""
        return self.db.query(TamuDB).filter(TamuDB.nik == str(nik).strip()).first()

    def cari_tamu_by_nama(self, kata_kunci: str) -> list[TamuDB]:
        """Mencari daftar tamu berdasarkan potongan nama."""
        return (
            self.db.query(TamuDB)
            .filter(TamuDB.nama.ilike(f"%{kata_kunci.strip()}%"))
            .all()
        )

    def get_reservasi_aktif_tamu(self, nik: str) -> ReservasiDB | None:
        """Mencari reservasi aktif (Booked/Checked-In) milik sebuah tamu."""
        return (
            self.db.query(ReservasiDB)
            .filter(
                ReservasiDB.nik_tamu == str(nik).strip(),
                ReservasiDB.status.in_(STATUS_AKTIF),
            )
            .first()
        )

    def get_tamu_aktif(self) -> list[TamuDB]:
        """Mengambil daftar tamu yang sedang memiliki reservasi aktif."""
        nik_aktif = (
            self.db.query(ReservasiDB.nik_tamu)
            .filter(ReservasiDB.status.in_(STATUS_AKTIF))
            .distinct()
            .all()
        )
        daftar_nik = [nik for (nik,) in nik_aktif]
        if not daftar_nik:
            return []
        return self.db.query(TamuDB).filter(TamuDB.nik.in_(daftar_nik)).all()

    def update_tamu(
        self,
        nik: str,
        nama_baru: str,
        no_telp_baru: str,
        email_baru: str | None = None,
    ) -> TamuDB:
        """Memperbarui nama, nomor telepon, dan email tamu setelah divalidasi Class Tamu."""
        tamu_db = self.cari_tamu_by_nik(nik)
        if not tamu_db:
            raise TamuError(f"Tamu dengan NIK {nik} tidak ditemukan!")

        # Validasi perubahan melalui setter Class Tamu
        tamu_obj = Tamu(
            nik=tamu_db.nik,
            nama=tamu_db.nama,
            no_telp=tamu_db.no_telp,
            email=tamu_db.email,
        )
        tamu_obj.nama = nama_baru
        tamu_obj.no_telp = no_telp_baru
        if email_baru is not None:
            tamu_obj.email = email_baru

        tamu_db.nama = tamu_obj.nama
        tamu_db.no_telp = tamu_obj.no_telp
        tamu_db.email = tamu_obj.email
        self.db.commit()
        self.db.refresh(tamu_db)
        return tamu_db

    def hapus_tamu(self, nik: str) -> bool:
        """Menghapus data tamu (ditolak jika tamu memiliki reservasi aktif)."""
        tamu_db = self.cari_tamu_by_nik(nik)
        if not tamu_db:
            raise TamuError(f"Tamu dengan NIK {nik} tidak ditemukan!")

        reservasi_aktif = self.get_reservasi_aktif_tamu(tamu_db.nik)
        if reservasi_aktif:
            raise TamuError(
                f"Tamu {tamu_db.nama} tidak dapat dihapus karena masih memiliki "
                f"reservasi aktif '{reservasi_aktif.id_reservasi}' "
                f"(status: {reservasi_aktif.status})!"
            )

        # Hapus mentah agar riwayat reservasi lama tetap tersimpan di database
        self.db.execute(
            TamuDB.__table__.delete().where(TamuDB.nik == tamu_db.nik)
        )
        self.db.commit()
        return True
