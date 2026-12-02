from sqlalchemy.orm import Session
from database.models_db import TamuDB
from models.tamu import Tamu, TamuError


class TamuController:
    def __init__(self, db: Session):
        self.db = db

    def tambah_tamu(self, nik: str, nama: str, no_telp: str) -> TamuDB:
        """Memvalidasi input menggunakan Class Tamu lalu menyimpannya ke database."""
        # 1. Jalankan validasi OOP (memicu InvalidNIKError / InvalidNamaError / InvalidNoTelpError jika salah)
        tamu_obj = Tamu(nik=nik, nama=nama, no_telp=no_telp)

        # 2. Cek duplikasi NIK di database
        existing = self.db.query(TamuDB).filter(TamuDB.nik == tamu_obj.nik).first()
        if existing:
            raise TamuError(f"Tamu dengan NIK {tamu_obj.nik} sudah terdaftar!")

        # 3. Simpan ke database
        tamu_db = TamuDB(
            nik=tamu_obj.nik,
            nama=tamu_obj.nama,
            no_telp=tamu_obj.no_telp,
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

    def update_tamu(self, nik: str, nama_baru: str, no_telp_baru: str) -> TamuDB:
        """Memperbarui nama dan nomor telepon tamu setelah divalidasi Class Tamu."""
        tamu_db = self.cari_tamu_by_nik(nik)
        if not tamu_db:
            raise TamuError(f"Tamu dengan NIK {nik} tidak ditemukan!")

        # Validasi perubahan melalui setter Class Tamu
        tamu_obj = Tamu(nik=tamu_db.nik, nama=tamu_db.nama, no_telp=tamu_db.no_telp)
        tamu_obj.nama = nama_baru
        tamu_obj.no_telp = no_telp_baru

        tamu_db.nama = tamu_obj.nama
        tamu_db.no_telp = tamu_obj.no_telp
        self.db.commit()
        self.db.refresh(tamu_db)
        return tamu_db

    def hapus_tamu(self, nik: str) -> bool:
        """Menghapus data tamu berdasarkan NIK."""
        tamu_db = self.cari_tamu_by_nik(nik)
        if not tamu_db:
            raise TamuError(f"Tamu dengan NIK {nik} tidak ditemukan!")

        self.db.delete(tamu_db)
        self.db.commit()
        return True