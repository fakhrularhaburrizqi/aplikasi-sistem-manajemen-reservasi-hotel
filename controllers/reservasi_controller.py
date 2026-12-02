from datetime import date
from sqlalchemy.orm import Session
from database.models_db import TamuDB, KamarDB, ReservasiDB, DetailReservasiDB
from models.tamu import Tamu
from models.kamar import Kamar
from models.reservasi import (
    Reservasi,
    ReservasiError,
    TamuTidakValidError,
    KamarTidakTersediaError,
    ReservasiKosongError,
)


class ReservasiController:
    def __init__(self, db: Session):
        self.db = db

    def buat_reservasi(
        self,
        id_reservasi: str,
        nik_tamu: str,
        daftar_nomor_kamar: list[str],
        tgl_check_in: date,
        tgl_check_out: date,
    ) -> ReservasiDB:
        """Membuat reservasi baru beserta detail kamarnya dalam satu transaksi atomik."""
        if not daftar_nomor_kamar:
            raise ReservasiKosongError(id_reservasi)

        # 1. Cek duplikasi ID Reservasi
        if self.db.query(ReservasiDB).filter(ReservasiDB.id_reservasi == id_reservasi).first():
            raise ReservasiError(f"ID Reservasi '{id_reservasi}' sudah digunakan!")

        # 2. Ambil data tamu dari database dan konversi ke objek OOP Tamu
        tamu_db = self.db.query(TamuDB).filter(TamuDB.nik == str(nik_tamu).strip()).first()
        if not tamu_db:
            raise TamuTidakValidError(f"Tamu dengan NIK {nik_tamu} tidak ditemukan di database!")
        tamu_obj = Tamu(nik=tamu_db.nik, nama=tamu_db.nama, no_telp=tamu_db.no_telp)

        # 3. Buat objek OOP Reservasi (memvalidasi tanggal check-in & check-out)
        reservasi_obj = Reservasi(
            id_reservasi=id_reservasi,
            tamu=tamu_obj,
            tgl_check_in=tgl_check_in,
            tgl_check_out=tgl_check_out,
        )

        # 4. Validasi setiap kamar yang dipesan & tambahkan ke objek Reservasi
        kamar_db_terpilih = []
        for no_kamar in daftar_nomor_kamar:
            kamar_db = self.db.query(KamarDB).filter(KamarDB.nomor_kamar == str(no_kamar).strip()).first()
            if not kamar_db:
                raise KamarTidakTersediaError(no_kamar)

            kamar_obj = Kamar(
                nomor_kamar=kamar_db.nomor_kamar,
                tipe_kamar=kamar_db.tipe_kamar,
                harga=kamar_db.harga,
                status=kamar_db.status,
            )
            # Memicu KamarTidakTersediaError jika status bukan 'Tersedia' & menghitung subtotal
            reservasi_obj.tambah_kamar(kamar_obj)
            kamar_db_terpilih.append((kamar_db, kamar_obj))

        # 5. Simpan header ReservasiDB ke database
        reservasi_db = ReservasiDB(
            id_reservasi=reservasi_obj.id_reservasi,
            nik_tamu=tamu_db.nik,
            tgl_check_in=reservasi_obj.tgl_check_in,
            tgl_check_out=reservasi_obj.tgl_check_out,
            total_harga=reservasi_obj.hitung_total(),
        )
        self.db.add(reservasi_db)

        # 6. Simpan setiap DetailReservasiDB dan ubah status kamar di DB menjadi 'Terisi'
        for detail_obj, (kamar_db, kamar_obj) in zip(reservasi_obj.daftar_detail, kamar_db_terpilih):
            detail_db = DetailReservasiDB(
                id_reservasi=reservasi_obj.id_reservasi,
                nomor_kamar=kamar_db.nomor_kamar,
                jumlah_malam=detail_obj.jumlah_malam,
                harga_kamar=detail_obj.harga_kamar,
                subtotal=detail_obj.subtotal,
            )
            kamar_db.status = kamar_obj.status  # 'Terisi'
            self.db.add(detail_db)

        self.db.commit()
        self.db.refresh(reservasi_db)
        return reservasi_db

    def get_semua_reservasi(self) -> list[ReservasiDB]:
        """Mengambil seluruh data reservasi."""
        return self.db.query(ReservasiDB).all()

    def cari_reservasi_by_id(self, id_reservasi: str) -> ReservasiDB | None:
        """Mencari satu reservasi beserta detailnya."""
        return self.db.query(ReservasiDB).filter(ReservasiDB.id_reservasi == id_reservasi).first()

    def cetak_struk_reservasi(self, id_reservasi: str) -> str:
        """Membangun ulang objek OOP Reservasi dari DB untuk mencetak struk."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")

        tamu_obj = Tamu(res_db.tamu.nik, res_db.tamu.nama, res_db.tamu.no_telp)
        res_obj = Reservasi(res_db.id_reservasi, tamu_obj, res_db.tgl_check_in, res_db.tgl_check_out)

        for d in res_db.daftar_detail:
            # Set status sementara 'Tersedia' agar bisa dimuat ke objek struk
            kamar_obj = Kamar(d.kamar.nomor_kamar, d.kamar.tipe_kamar, d.harga_kamar, "Tersedia")
            res_obj.tambah_kamar(kamar_obj)

        return res_obj.cetak_struk()

    def check_out_reservasi(self, id_reservasi: str) -> bool:
        """Membebaskan kembali seluruh kamar pada reservasi menjadi 'Tersedia'."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")

        for d in res_db.daftar_detail:
            if d.kamar.status == "Terisi":
                d.kamar.status = "Tersedia"

        self.db.commit()
        return True