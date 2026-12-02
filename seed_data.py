from datetime import date, timedelta
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from controllers.kamar_controller import KamarController
from controllers.reservasi_controller import ReservasiController

init_db()
db = SessionLocal()

try:
    tamu_ctrl = TamuController(db)
    kamar_ctrl = KamarController(db)
    res_ctrl = ReservasiController(db)

    daftar_tamu = [
        ("3326010101010001", "Budi Santoso", "081234567890"),
        ("3326010202020002", "Siti Aminah", "082345678901"),
        ("3326010303030003", "Andi Wijaya", "085678901234"),
    ]
    for nik, nama, telp in daftar_tamu:
        if not tamu_ctrl.cari_tamu_by_nik(nik):
            tamu_ctrl.tambah_tamu(nik, nama, telp)

    daftar_kamar = [
        ("101", "Standard", 350000),
        ("102", "Standard", 350000),
        ("201", "Deluxe", 550000),
        ("202", "Deluxe", 550000),
        ("301", "Suite", 1200000),
    ]
    for no, tipe, harga in daftar_kamar:
        if not kamar_ctrl.cari_kamar_by_nomor(no):
            kamar_ctrl.tambah_kamar(no, tipe, harga)

    if not res_ctrl.cari_reservasi_by_id("RSV-001"):
        res_ctrl.buat_reservasi(
            id_reservasi="RSV-001",
            nik_tamu="3326010101010001",
            daftar_nomor_kamar=["201"],
            tgl_check_in=date.today(),
            tgl_check_out=date.today() + timedelta(days=2),
        )

    print("Berhasil mengisi seluruh data awal!")
finally:
    db.close()
