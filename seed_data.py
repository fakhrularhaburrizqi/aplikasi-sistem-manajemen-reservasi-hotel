from datetime import date, timedelta
from database.db import SessionLocal, init_db
from controllers.tamu_controller import TamuController
from controllers.kamar_controller import KamarController
from controllers.reservasi_controller import ReservasiController
from controllers.laporan_controller import LaporanController

init_db()
db = SessionLocal()

try:
    tamu_ctrl = TamuController(db)
    kamar_ctrl = KamarController(db)
    res_ctrl = ReservasiController(db)
    laporan_ctrl = LaporanController(db)

    daftar_tamu = [
        ("3326010101010001", "Budi Santoso", "081234567890", "budi.santoso@email.com"),
        ("3326010202020002", "Siti Aminah", "082345678901", "siti.aminah@email.com"),
        ("3326010303030003", "Andi Wijaya", "085678901234", "andi.wijaya@email.com"),
    ]
    for nik, nama, telp, email in daftar_tamu:
        tamu_lama = tamu_ctrl.cari_tamu_by_nik(nik)
        if not tamu_lama:
            tamu_ctrl.tambah_tamu(nik, nama, telp, email)
        elif not tamu_lama.email:
            tamu_ctrl.update_tamu(nik, nama, telp, email)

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

    # Reservasi aktif (Booked)
    if not res_ctrl.cari_reservasi_by_id("RSV-001"):
        res_ctrl.buat_reservasi(
            id_reservasi="RSV-001",
            nik_tamu="3326010101010001",
            daftar_nomor_kamar=["201"],
            tgl_check_in=date.today(),
            tgl_check_out=date.today() + timedelta(days=2),
        )

    # Reservasi riwayat yang sudah Check-Out (untuk berkas laporan tamu)
    if not res_ctrl.cari_reservasi_by_id("RSV-002"):
        res_ctrl.buat_reservasi(
            id_reservasi="RSV-002",
            nik_tamu="3326010202020002",
            daftar_nomor_kamar=["101"],
            tgl_check_in=date.today() - timedelta(days=6),
            tgl_check_out=date.today() - timedelta(days=4),
        )
        res_ctrl.check_out_reservasi("RSV-002")

    # Contoh data pengeluaran operasional hotel
    daftar_pengeluaran = [
        (date.today() - timedelta(days=7), "Listrik & Air", "Pembayaran listrik & air bulan berjalan", 2_450_000),
        (date.today() - timedelta(days=5), "Gaji Karyawan", "Gaji harian staff resepsionis & housekeeping", 1_750_000),
        (date.today() - timedelta(days=3), "Perlengkapan Kamar", "Penggantian handuk & perlengkapan mandi", 680_000),
        (date.today() - timedelta(days=1), "Perawatan & Reparasi", "Servis AC lantai 2", 450_000),
    ]
    keterangan_tercatat = {p.keterangan for p in laporan_ctrl.get_semua_pengeluaran()}
    for tanggal, kategori, keterangan, nominal in daftar_pengeluaran:
        if keterangan not in keterangan_tercatat:
            laporan_ctrl.tambah_pengeluaran(tanggal, kategori, keterangan, nominal)

    print("Berhasil mengisi seluruh data awal!")
finally:
    db.close()
