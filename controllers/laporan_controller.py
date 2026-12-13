from datetime import date, datetime

from sqlalchemy.orm import Session
from database.models_db import PengeluaranDB, ReservasiDB
from models.reservasi import STATUS_DIBATALKAN, SEMUA_STATUS_RESERVASI


class LaporanError(Exception):
    """Base exception untuk seluruh error pada LaporanController."""


class LaporanController:
    """Mengelola laporan keuangan (pengeluaran) dan berkas laporan tamu."""

    KATEGORI_PENGELUARAN = [
        "Gaji Karyawan",
        "Listrik & Air",
        "Perlengkapan Kamar",
        "Perawatan & Reparasi",
        "Pemasaran",
        "Lainnya",
    ]

    def __init__(self, db: Session):
        self.db = db

    # ---------------------- PENGELOUARAN ----------------------
    def tambah_pengeluaran(
        self,
        tanggal: date,
        kategori: str,
        keterangan: str,
        nominal: float,
    ) -> PengeluaranDB:
        """Mencatat satu pengeluaran operasional hotel (dengan validasi)."""
        if not isinstance(tanggal, date) or isinstance(tanggal, datetime):
            raise LaporanError("Tanggal pengeluaran tidak valid!")
        if not str(kategori or "").strip():
            raise LaporanError("Kategori pengeluaran wajib diisi!")
        if not str(keterangan or "").strip():
            raise LaporanError("Keterangan pengeluaran wajib diisi!")
        try:
            nominal_bersih = float(nominal)
        except (TypeError, ValueError):
            raise LaporanError("Nominal pengeluaran harus berupa angka!")
        if nominal_bersih <= 0:
            raise LaporanError("Nominal pengeluaran harus lebih besar dari Rp 0!")

        pengeluaran = PengeluaranDB(
            tanggal=tanggal,
            kategori=str(kategori).strip(),
            keterangan=str(keterangan).strip(),
            nominal=nominal_bersih,
        )
        self.db.add(pengeluaran)
        self.db.commit()
        self.db.refresh(pengeluaran)
        return pengeluaran

    def get_semua_pengeluaran(self) -> list[PengeluaranDB]:
        """Mengambil seluruh catatan pengeluaran (terbaru di atas)."""
        return (
            self.db.query(PengeluaranDB)
            .order_by(PengeluaranDB.tanggal.desc(), PengeluaranDB.id.desc())
            .all()
        )

    def cari_pengeluaran_by_id(self, id_pengeluaran: int) -> PengeluaranDB | None:
        """Mencari satu catatan pengeluaran berdasarkan id."""
        return self.db.query(PengeluaranDB).filter(PengeluaranDB.id == id_pengeluaran).first()

    def hapus_pengeluaran(self, id_pengeluaran: int) -> bool:
        """Menghapus satu catatan pengeluaran."""
        pengeluaran = self.cari_pengeluaran_by_id(id_pengeluaran)
        if not pengeluaran:
            raise LaporanError(f"Pengeluaran dengan id {id_pengeluaran} tidak ditemukan!")
        self.db.delete(pengeluaran)
        self.db.commit()
        return True

    def get_total_pengeluaran(self) -> float:
        """Total seluruh nominal pengeluaran yang tercatat."""
        total = self.db.query(PengeluaranDB.nominal).all()
        return float(sum(t[0] or 0 for t in total))

    def get_total_pemasukan(self) -> float:
        """Total pemasukan dari reservasi yang tidak dibatalkan."""
        total = (
            self.db.query(ReservasiDB.total_harga)
            .filter(ReservasiDB.status != STATUS_DIBATALKAN)
            .all()
        )
        return float(sum(t[0] or 0 for t in total))

    def get_laba_bersih(self) -> float:
        """Laba bersih = total pemasukan - total pengeluaran."""
        return self.get_total_pemasukan() - self.get_total_pengeluaran()

    def get_ringkasan_keuangan(self) -> dict:
        """Ringkasan metrik keuangan dalam satu dict."""
        pemasukan = self.get_total_pemasukan()
        pengeluaran = self.get_total_pengeluaran()
        return {
            "pemasukan": pemasukan,
            "pengeluaran": pengeluaran,
            "laba_bersih": pemasukan - pengeluaran,
        }

    # ------------------ BERKAS LAPORAN TAMU ------------------
    def get_laporan_reservasi(
        self,
        status: str | None = None,
        tanggal_mulai: date | None = None,
        tanggal_akhir: date | None = None,
    ) -> list[ReservasiDB]:
        """
        Mengambil riwayat reservasi/tamu menginap untuk keperluan berkas laporan.
        - status: None/'Semua' = seluruh status.
        - rentang tanggal: reservasi yang masa menginapnya tumpang tindih dengan rentang.
        """
        query = self.db.query(ReservasiDB)

        if status and str(status).strip() not in ("", "Semua", "Semua Status"):
            if status not in SEMUA_STATUS_RESERVASI:
                raise LaporanError(f"Status '{status}' tidak dikenal!")
            query = query.filter(ReservasiDB.status == status)

        if tanggal_mulai is not None and tanggal_akhir is not None:
            if not isinstance(tanggal_mulai, date) or not isinstance(tanggal_akhir, date):
                raise LaporanError("Rentang tanggal laporan tidak valid!")
            if tanggal_akhir < tanggal_mulai:
                raise LaporanError(
                    "Tanggal akhir laporan tidak boleh sebelum tanggal awal!"
                )
            query = query.filter(
                ReservasiDB.tgl_check_in <= tanggal_akhir,
                ReservasiDB.tgl_check_out >= tanggal_mulai,
            )

        return query.order_by(ReservasiDB.tgl_check_in.desc()).all()

    @staticmethod
    def baris_laporan_reservasi(res_db: ReservasiDB) -> list:
        """Membangun satu baris data (urut kolom) untuk berkas laporan tamu."""
        kamar = ", ".join(d.nomor_kamar for d in res_db.daftar_detail) or "-"
        nama = res_db.tamu.nama if res_db.tamu is not None else f"Tamu {res_db.nik_tamu}"
        jumlah_malam = (res_db.tgl_check_out - res_db.tgl_check_in).days
        return [
            res_db.id_reservasi,
            res_db.nik_tamu,
            nama,
            res_db.tamu.email if res_db.tamu is not None else "",
            kamar,
            res_db.tgl_check_in.strftime("%d-%m-%Y"),
            res_db.tgl_check_out.strftime("%d-%m-%Y"),
            jumlah_malam,
            res_db.status,
            f"Rp{res_db.total_harga:,.0f}",
        ]

    KOLOM_LAPORAN_TAMU = [
        "ID Reservasi",
        "NIK",
        "Nama Tamu",
        "Email",
        "Nomor Kamar",
        "Check-In",
        "Check-Out",
        "Jumlah Malam",
        "Status",
        "Total Tagihan",
    ]
