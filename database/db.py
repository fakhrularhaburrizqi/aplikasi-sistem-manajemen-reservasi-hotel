import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'reservasi_hotel.db')
DATABASE_URL = f'sqlite:///{DB_PATH}'

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from database import models_db
    Base.metadata.create_all(bind=engine)
    _jalankan_migrasi_kolom()


def _jalankan_migrasi_kolom():
    """Menambahkan kolom baru pada tabel lama (reservasi.status & tamu.email)."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    daftar_tabel = set(inspector.get_table_names())
    perintah = []

    if "reservasi" in daftar_tabel:
        kolom = {k["name"] for k in inspector.get_columns("reservasi")}
        if "status" not in kolom:
            perintah.append(
                "ALTER TABLE reservasi ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'Booked'"
            )

    if "tamu" in daftar_tabel:
        kolom = {k["name"] for k in inspector.get_columns("tamu")}
        if "email" not in kolom:
            perintah.append("ALTER TABLE tamu ADD COLUMN email VARCHAR(100)")

    if perintah:
        with engine.begin() as conn:
            for sql in perintah:
                conn.execute(text(sql))
