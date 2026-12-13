from datetime import date, datetime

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
    TanggalTidakValidError,
    STATUS_BOOKED,
    STATUS_CHECKED_IN,
    STATUS_CHECKED_OUT,
    STATUS_DIBATALKAN,
    STATUS_AKTIF,
    SEMUA_STATUS_RESERVASI,
)


class ReservasiController:
    def __init__(self, db: Session):
        self.db = db

    def validasi_tanggal(self, tgl_check_in: date, tgl_check_out: date) -> None:
        """Validasi ketat tanggal check-in & check-out di level controller."""
        for nama, tgl in (("check-in", tgl_check_in), ("check-out", tgl_check_out)):
            if not isinstance(tgl, date) or isinstance(tgl, datetime):
                raise TanggalTidakValidError(
                    f"Tanggal {nama} tidak valid! Harus berupa objek date, bukan {type(tgl).__name__}.",
                    tgl_check_in,
                    tgl_check_out,
                )
        if tgl_check_out <= tgl_check_in:
            raise TanggalTidakValidError(
                f"Tanggal check-out ({tgl_check_out.strftime('%d-%m-%Y')}) harus setelah "
                f"tanggal check-in ({tgl_check_in.strftime('%d-%m-%Y')})! "
                "Minimal durasi menginap adalah 1 malam.",
                tgl_check_in,
                tgl_check_out,
            )

    def buat_reservasi(
        self,
        id_reservasi: str,
        nik_tamu: str,
        daftar_nomor_kamar: list[str],
        tgl_check_in: date,
        tgl_check_out: date,
    ) -> ReservasiDB:
        """Membuat reservasi baru beserta detail kamarnya dalam satu transaksi atomik."""
        # 0. Validasi tanggal ketat (check-out harus setelah check-in)
        self.validasi_tanggal(tgl_check_in, tgl_check_out)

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
            status=STATUS_BOOKED,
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

    def get_reservasi_by_status(self, status: str | None) -> list[ReservasiDB]:
        """Mengambil reservasi berdasarkan status ('Semua'/None = seluruh data)."""
        if not status or status in ("Semua", "Semua Status"):
            return self.get_semua_reservasi()
        return (
            self.db.query(ReservasiDB)
            .filter(ReservasiDB.status == status)
            .all()
        )

    def get_reservasi_aktif(self) -> list[ReservasiDB]:
        """Mengambil reservasi berstatus Booked atau Checked-In."""
        return (
            self.db.query(ReservasiDB)
            .filter(ReservasiDB.status.in_(STATUS_AKTIF))
            .all()
        )

    def get_total_pemasukan(self) -> float:
        """Total pemasukan dari seluruh reservasi yang tidak dibatalkan."""
        total = (
            self.db.query(ReservasiDB.total_harga)
            .filter(ReservasiDB.status != STATUS_DIBATALKAN)
            .all()
        )
        return float(sum(t[0] or 0 for t in total))

    def cari_reservasi_by_id(self, id_reservasi: str) -> ReservasiDB | None:
        """Mencari satu reservasi beserta detailnya."""
        return self.db.query(ReservasiDB).filter(ReservasiDB.id_reservasi == id_reservasi).first()

    def cetak_struk_reservasi(self, id_reservasi: str) -> str:
        """Membangun ulang objek OOP Reservasi dari DB untuk mencetak struk."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")

        if res_db.tamu is not None:
            tamu_obj = Tamu(res_db.tamu.nik, res_db.tamu.nama, res_db.tamu.no_telp)
        else:
            tamu_obj = Tamu(res_db.nik_tamu, "Tamu Dihapus", "0")
        res_obj = Reservasi(res_db.id_reservasi, tamu_obj, res_db.tgl_check_in, res_db.tgl_check_out)

        for d in res_db.daftar_detail:
            # Set status sementara 'Tersedia' agar bisa dimuat ke objek struk
            tipe_kamar = d.kamar.tipe_kamar if d.kamar is not None else "Kamar"
            kamar_obj = Kamar(d.nomor_kamar, tipe_kamar, d.harga_kamar, "Tersedia")
            res_obj.tambah_kamar(kamar_obj)

        return res_obj.cetak_struk()

    def check_in_reservasi(self, id_reservasi: str) -> bool:
        """Mengubah status reservasi menjadi 'Checked-In' (tamu tiba di hotel)."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")
        if res_db.status == STATUS_CHECKED_IN:
            raise ReservasiError(f"Reservasi '{id_reservasi}' sudah pernah Check-In!")
        if res_db.status != STATUS_BOOKED:
            raise ReservasiError(
                f"Reservasi '{id_reservasi}' berstatus {res_db.status} dan tidak dapat Check-In!"
            )

        res_db.status = STATUS_CHECKED_IN
        self.db.commit()
        return True

    def check_out_reservasi(self, id_reservasi: str) -> bool:
        """Membebaskan kembali seluruh kamar pada reservasi menjadi 'Tersedia'."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")
        if res_db.status == STATUS_CHECKED_OUT:
            raise ReservasiError(f"Reservasi '{id_reservasi}' sudah pernah Check-Out!")
        if res_db.status == STATUS_DIBATALKAN:
            raise ReservasiError(
                f"Reservasi '{id_reservasi}' berstatus Dibatalkan dan tidak dapat Check-Out!"
            )

        for d in res_db.daftar_detail:
            if d.kamar is not None and d.kamar.status == "Terisi":
                d.kamar.status = "Tersedia"

        res_db.status = STATUS_CHECKED_OUT
        self.db.commit()
        return True

    def batalkan_reservasi(self, id_reservasi: str) -> bool:
        """Membatalkan reservasi dan membebaskan kamar yang dipakainya."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")
        if res_db.status == STATUS_DIBATALKAN:
            raise ReservasiError(f"Reservasi '{id_reservasi}' sudah dibatalkan sebelumnya!")
        if res_db.status == STATUS_CHECKED_OUT:
            raise ReservasiError(
                f"Reservasi '{id_reservasi}' sudah Check-Out dan tidak dapat dibatalkan!"
            )

        for d in res_db.daftar_detail:
            if d.kamar is not None and d.kamar.status == "Terisi":
                d.kamar.status = "Tersedia"

        res_db.status = STATUS_DIBATALKAN
        self.db.commit()
        return True

    def ubah_status_reservasi(self, id_reservasi: str, status_baru: str) -> bool:
        """Mengubah status reservasi: Check-In, Check-Out, atau Dibatalkan."""
        pemetaan = {
            STATUS_CHECKED_IN: self.check_in_reservasi,
            "Check-In": self.check_in_reservasi,
            STATUS_CHECKED_OUT: self.check_out_reservasi,
            "Check-Out": self.check_out_reservasi,
            STATUS_DIBATALKAN: self.batalkan_reservasi,
            "Batalkan": self.batalkan_reservasi,
        }
        aksi = pemetaan.get(str(status_baru).strip())
        if not aksi:
            raise ReservasiError(
                f"Status '{status_baru}' tidak dikenal! Pilihan: "
                f"{', '.join(SEMUA_STATUS_RESERVASI)}."
            )
        return aksi(id_reservasi)

    def hapus_reservasi(self, id_reservasi: str) -> bool:
        """Menghapus data reservasi beserta detailnya (khusus Admin)."""
        res_db = self.cari_reservasi_by_id(id_reservasi)
        if not res_db:
            raise ReservasiError(f"Reservasi '{id_reservasi}' tidak ditemukan!")

        # Bebaskan kamar lebih dulu jika reservasi masih aktif
        if res_db.status in STATUS_AKTIF:
            for d in res_db.daftar_detail:
                if d.kamar is not None and d.kamar.status == "Terisi":
                    d.kamar.status = "Tersedia"

        for d in list(res_db.daftar_detail):
            self.db.delete(d)
        self.db.delete(res_db)
        self.db.commit()
        return True
