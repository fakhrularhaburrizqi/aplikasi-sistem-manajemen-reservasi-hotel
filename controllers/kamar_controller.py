from sqlalchemy.orm import Session
from database.models_db import KamarDB, ReservasiDB, DetailReservasiDB
from models.kamar import Kamar, KamarError, KamarSudahAdaError
from models.reservasi import STATUS_AKTIF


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

    def get_kamar_terisi(self) -> list[KamarDB]:
        """Mengambil seluruh kamar yang berstatus 'Terisi'."""
        return self.db.query(KamarDB).filter(KamarDB.status == "Terisi").all()

    def filter_kamar(self, status: str | None = None, tipe_kamar: str | None = None) -> list[KamarDB]:
        """Memfilter daftar kamar berdasarkan status dan/atau tipe kamar."""
        query = self.db.query(KamarDB)
        if status and status not in ("Semua", ""):
            query = query.filter(KamarDB.status == status)
        if tipe_kamar and tipe_kamar not in ("Semua", ""):
            query = query.filter(KamarDB.tipe_kamar == tipe_kamar)
        return query.all()

    def get_daftar_tipe_kamar(self) -> list[str]:
        """Mengambil daftar tipe kamar unik untuk keperluan filter."""
        hasil = self.db.query(KamarDB.tipe_kamar).distinct().all()
        return sorted([t[0] for t in hasil])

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

    def get_reservasi_aktif_kamar(self, nomor_kamar: str) -> ReservasiDB | None:
        """Mencari reservasi aktif (Booked/Checked-In) yang sedang memakai kamar tersebut."""
        return (
            self.db.query(ReservasiDB)
            .join(DetailReservasiDB, DetailReservasiDB.id_reservasi == ReservasiDB.id_reservasi)
            .filter(
                DetailReservasiDB.nomor_kamar == str(nomor_kamar).strip(),
                ReservasiDB.status.in_(STATUS_AKTIF),
            )
            .first()
        )

    def hapus_kamar(self, nomor_kamar: str) -> bool:
        """Menghapus data kamar (ditolak jika sedang dipakai reservasi aktif)."""
        kamar_db = self.cari_kamar_by_nomor(nomor_kamar)
        if not kamar_db:
            raise ValueError(f"Kamar {nomor_kamar} tidak ditemukan!")

        reservasi_aktif = self.get_reservasi_aktif_kamar(kamar_db.nomor_kamar)
        if reservasi_aktif:
            raise KamarError(
                f"Kamar {kamar_db.nomor_kamar} tidak dapat dihapus karena sedang dipakai "
                f"reservasi aktif '{reservasi_aktif.id_reservasi}' "
                f"(status: {reservasi_aktif.status})!"
            )

        # Hapus mentah agar riwayat detail reservasi lama tetap tersimpan di database
        self.db.execute(
            KamarDB.__table__.delete().where(KamarDB.nomor_kamar == kamar_db.nomor_kamar)
        )
        self.db.commit()
        return True
