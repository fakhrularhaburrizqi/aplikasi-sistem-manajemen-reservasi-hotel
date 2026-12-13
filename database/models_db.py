from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import relationship
from database.db import Base

class TamuDB(Base):
    __tablename__ = 'tamu'
    nik = Column(String(16), primary_key=True, index=True)
    nama = Column(String(100), nullable=False)
    no_telp = Column(String(20), nullable=False)
    email = Column(String(100), nullable=True, default="")
    reservasi_list = relationship('ReservasiDB', back_populates='tamu')

class KamarDB(Base):
    __tablename__ = 'kamar'
    nomor_kamar = Column(String(20), primary_key=True, index=True)
    tipe_kamar = Column(String(50), nullable=False)
    harga = Column(Float, nullable=False)
    status = Column(String(20), nullable=False, default='Tersedia')
    detail_list = relationship('DetailReservasiDB', back_populates='kamar')

class ReservasiDB(Base):
    __tablename__ = 'reservasi'
    id_reservasi = Column(String(30), primary_key=True, index=True)
    nik_tamu = Column(String(16), ForeignKey('tamu.nik'), nullable=False)
    tgl_check_in = Column(Date, nullable=False)
    tgl_check_out = Column(Date, nullable=False)
    total_harga = Column(Float, nullable=False, default=0.0)
    status = Column(String(20), nullable=False, default='Booked')
    tamu = relationship('TamuDB', back_populates='reservasi_list')
    daftar_detail = relationship('DetailReservasiDB', back_populates='reservasi', cascade='all, delete-orphan')

class DetailReservasiDB(Base):
    __tablename__ = 'detail_reservasi'
    id_detail = Column(Integer, primary_key=True, autoincrement=True, index=True)
    id_reservasi = Column(String(30), ForeignKey('reservasi.id_reservasi'), nullable=False)
    nomor_kamar = Column(String(20), ForeignKey('kamar.nomor_kamar'), nullable=False)
    jumlah_malam = Column(Integer, nullable=False)
    harga_kamar = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)
    reservasi = relationship('ReservasiDB', back_populates='daftar_detail')
    kamar = relationship('KamarDB', back_populates='detail_list')

class PengeluaranDB(Base):
    """Tabel catatan pengeluaran operasional hotel (untuk laporan keuangan)."""
    __tablename__ = 'pengeluaran'
    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    tanggal = Column(Date, nullable=False)
    kategori = Column(String(50), nullable=False)
    keterangan = Column(String(200), nullable=False)
    nominal = Column(Float, nullable=False)
