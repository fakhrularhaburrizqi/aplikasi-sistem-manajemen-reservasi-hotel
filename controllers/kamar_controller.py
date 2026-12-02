from sqlalchemy.orm import Session
from database.models_db import KamarDB
from models.kamar import Kamar, KamarSudahAdaError


class KamarController:
    def __init__(self, db: Session):
        self.db = db

    def tambah_kamar(self, nomor_kamar: str, tipe_kamar: str, harga: float, status: str = "Tersedia") -> KamarDB:
        """Memvalidasi input lewat Class Kamar lalu menyimpannya ke database."""
        # 1. Validasi OOP (memicu ValueError jika harga <= 0)
        kamar_obj = Kamar(nomor_kamar=nomor_kamar, tipe_kamar=tipe_kamar, harga=harga, status=status)

        # 2. Cek duplikasi nomor kamar di database
        existing = self.db.query(KamarDB).filter(KamarDB.nomor_kamar == kamar_obj.nomor_kamar).first()
        if existing:
            raise KamarSudahAdaError(f"Kamar dengan nomor '{kamar_obj.nomor_kamar}' sudah terdaftar di sistem!")

        # 3. Simpan ke database
        kamar_db = KamarDB(
            nomor_kamar=kamar_obj.nomor_kamar,
            tipe_kamar=kamar_obj.tipe_kamar,
            harga=kamar_obj.harga,
            status=kamar_obj.status,
        )
        self.db.add(kamar_db)
        self.db.commit()
        self.db.refresh(kamar_db)
        return kamar_db

    def get_semua_kamar(self) -> list[KamarDB]:
        """Mengambil seluruh daftar kamar."""
        return self.db.query(KamarDB).all()

    def cari_kamar_kosong(self) -> list[KamarDB]:
        """Mengambil seluruh kamar yang berstatus 'Tersedia'."""
        return self.db.query(KamarDB).filter(KamarDB.status == "Tersedia").all()

    def cari_kamar_by_nomor(self, nomor_kamar: str) -> KamarDB | None:
        """Mencari satu kamar berdasarkan nomor kamar."""
        return self.db.query(KamarDB).filter(KamarDB.nomor_kamar == str(nomor_kamar).strip()).first()

    def update_harga_kamar(self, nomor_kamar: str, harga_baru: float) -> KamarDB:
        """Memperbarui harga kamar setelah divalidasi oleh setter Class Kamar."""
        kamar_db = self.cari_kamar_by_nomor(nomor_kamar)
        if not kamar_db:
            raise ValueError(f"Kamar {nomor_kamar} tidak ditemukan!")

        kamar_obj = Kamar(kamar_db.nomor_kamar, kamar_db.tipe_kamar, kamar_db.harga, kamar_db.status)
        kamar_obj.harga = harga_baru

        kamar_db.harga = kamar_obj.harga
        self.db.commit()
        self.db.refresh(kamar_db)
        return kamar_db

    def ubah_status_kamar(self, nomor_kamar: str, status_baru: str) -> KamarDB:
        """Mengubah status kamar ('Tersedia'/'Terisi') dengan validasi KamarPenuhError/KamarKosongError."""
        kamar_db = self.cari_kamar_by_nomor(nomor_kamar)
        if not kamar_db:
            raise ValueError(f"Kamar {nomor_kamar} tidak ditemukan!")

        kamar_obj = Kamar(kamar_db.nomor_kamar, kamar_db.tipe_kamar, kamar_db.harga, kamar_db.status)
        kamar_obj.ubah_status(status_baru)

        kamar_db.status = kamar_obj.status
        self.db.commit()
        self.db.refresh(kamar_db)
        return kamar_db

    def hapus_kamar(self, nomor_kamar: str) -> bool:
        """Menghapus data kamar berdasarkan nomor kamar."""
        kamar_db = self.cari_kamar_by_nomor(nomor_kamar)
        if not kamar_db:
            raise ValueError(f"Kamar {nomor_kamar} tidak ditemukan!")

        self.db.delete(kamar_db)
        self.db.commit()
        return True