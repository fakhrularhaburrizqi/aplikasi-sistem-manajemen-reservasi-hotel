import csv
import io

import streamlit as st

from models.reservasi import (
    STATUS_BOOKED,
    STATUS_CHECKED_IN,
    STATUS_CHECKED_OUT,
    STATUS_DIBATALKAN,
)

EMOJI_STATUS_KAMAR = {"Tersedia": "🟢", "Terisi": "🔴"}
WARNA_STATUS_KAMAR = {"Tersedia": "green", "Terisi": "orange"}

EMOJI_STATUS_RESERVASI = {
    STATUS_BOOKED: "🔵",
    STATUS_CHECKED_IN: "🟠",
    STATUS_CHECKED_OUT: "⚪",
    STATUS_DIBATALKAN: "⛔",
}
WARNA_STATUS_RESERVASI = {
    STATUS_BOOKED: "blue",
    STATUS_CHECKED_IN: "orange",
    STATUS_CHECKED_OUT: "gray",
    STATUS_DIBATALKAN: "red",
}


def indikator_status_kamar(status: str) -> str:
    """Mengubah status kamar menjadi teks ber-emoji untuk tabel."""
    return f"{EMOJI_STATUS_KAMAR.get(status, '⚪')} {status}"


def indikator_status_reservasi(status: str) -> str:
    """Mengubah status reservasi menjadi teks ber-emoji untuk tabel."""
    return f"{EMOJI_STATUS_RESERVASI.get(status, '⚪')} {status}"


def legenda_status_kamar():
    """Menampilkan legenda badge status kamar (Tersedia / Terisi)."""
    c1, c2 = st.columns(2)
    with c1:
        st.badge("🟢 Tersedia", color="green")
    with c2:
        st.badge("🔴 Terisi", color="orange")


def legenda_status_reservasi():
    """Menampilkan legenda badge status reservasi."""
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.badge("🔵 Booked", color="blue")
    with c2:
        st.badge("🟠 Checked-In", color="orange")
    with c3:
        st.badge("⚪ Checked-Out", color="gray")
    with c4:
        st.badge("⛔ Dibatalkan", color="red")


def badge_status_reservasi(status: str):
    """Menampilkan satu badge status reservasi (dipakai pada panel aksi."""
    st.badge(
        f"{EMOJI_STATUS_RESERVASI.get(status, '⚪')} {status}",
        color=WARNA_STATUS_RESERVASI.get(status, "gray"),
    )


def badge_status_kamar(status: str):
    """Menampilkan satu badge status kamar."""
    st.badge(
        f"{EMOJI_STATUS_KAMAR.get(status, '⚪')} {status}",
        color=WARNA_STATUS_KAMAR.get(status, "gray"),
    )


def set_flash_sukses(pesan: str):
    """Menyimpan pesan sukses agar tampil setelah halaman di-rerun."""
    st.session_state["flash_sukses"] = pesan


def tampilkan_flash_sukses():
    """Menampilkan notifikasi st.toast + banner st.success yang tersimpan."""
    pesan = st.session_state.pop("flash_sukses", None)
    if pesan:
        st.toast(pesan, icon="✅")
        st.success(pesan)


def sukses(pesan: str, ulang: bool = False):
    """
    Notifikasi berhasil: st.toast + st.success.
    Jika ulang=True, pesan disimpan dulu lalu halaman di-rerun
    sehingga notifikasi tetap tampil setelah perubahan data.
    """
    if ulang:
        set_flash_sukses(pesan)
        st.rerun()
    st.toast(pesan, icon="✅")
    st.success(pesan)


def konfirmasi_aksi(
    label_tombol: str,
    key: str,
    pesan: str,
    teks_checkbox: str = "Saya yakin ingin melakukan aksi ini",
    label_konfirmasi: str = "Ya, Lanjutkan",
    icon: str | None = None,
) -> bool:
    """
    Menghasilkan tombol aksi berisikan popover konfirmasi.
    Mengembalikan True hanya jika user menekan tombol konfirmasi di dalam popover.
    """
    with st.popover(label_tombol, icon=icon):
        st.caption(pesan)
        yakin = st.checkbox(teks_checkbox, key=f"cb_{key}")
        if st.button(
            label_konfirmasi,
            key=f"btn_{key}",
            type="primary",
            disabled=not yakin,
            use_container_width=True,
        ):
            return True
    return False


def konfirmasi_hapus(
    key: str,
    label_tombol: str = "🗑️ Hapus Data",
    pesan: str = "Data akan dihapus permanen dari database.",
    label_konfirmasi: str = "Ya, Hapus Sekarang",
) -> bool:
    """Konfirmasi wajib untuk seluruh tombol Hapus (checkbox 'Saya yakin...')."""
    return konfirmasi_aksi(
        label_tombol=label_tombol,
        key=key,
        pesan=pesan,
        teks_checkbox="Saya yakin ingin menghapus data ini",
        label_konfirmasi=label_konfirmasi,
        icon=":material/delete:",
    )


def tampilkan_kpi_operasional(db):
    """Kartu KPI (st.metric) ringkas untuk setiap halaman."""
    from controllers.kamar_controller import KamarController
    from controllers.tamu_controller import TamuController
    from controllers.reservasi_controller import ReservasiController

    kamar_ctrl = KamarController(db)
    tamu_ctrl = TamuController(db)
    res_ctrl = ReservasiController(db)

    semua_kamar = kamar_ctrl.get_semua_kamar()
    kamar_tersedia = kamar_ctrl.cari_kamar_kosong()
    jumlah_tamu = len(tamu_ctrl.get_semua_tamu())
    jumlah_aktif = len(res_ctrl.get_reservasi_aktif())
    pemasukan = res_ctrl.get_total_pemasukan()

    kol = st.columns(5)
    kol[0].metric("Kamar Tersedia", f"{len(kamar_tersedia)} Unit")
    kol[1].metric("Kamar Terisi", f"{len(semua_kamar) - len(kamar_tersedia)} Unit")
    kol[2].metric("Tamu Terdaftar", f"{jumlah_tamu} Orang")
    kol[3].metric("Reservasi Aktif", f"{jumlah_aktif} Transaksi")
    kol[4].metric("Total Pendapatan", f"Rp{pemasukan:,.0f}")


def nama_tamu(res_db) -> str:
    """Nama aman dari sebuah reservasi (jika tamu sudah dihapus dari database)."""
    if res_db.tamu is not None:
        return res_db.tamu.nama
    return f"Tamu {res_db.nik_tamu}"


def buat_csv(kolom: list[str], baris: list[list]) -> str:
    """Membangun konten CSV dari daftar kolom dan baris."""
    buffer = io.StringIO()
    penulis = csv.writer(buffer)
    penulis.writerow(kolom)
    penulis.writerows(baris)
    return buffer.getvalue()
