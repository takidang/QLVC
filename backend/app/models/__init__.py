"""Toàn bộ bảng theo ERD 0.5 (docs/so-do.md mục 5–7). Import ở đây để Alembic thấy đủ."""

from app.models.base import Base
from app.models.danh_muc import Bai, BangGia, CauHinh, KhachHang, LyDo, NguoiDung, Nut, TaiXe, Tuyen, TuyenNut, Xe
from app.models.tien import ChiPhi, ChiPhiCoDinhXe, LichSuTrangThai, NhatKyTien, PhaiThu, PhieuThu, QuyetToan, TamUng
from app.models.van_hanh import (
    Chuyen,
    DiemDungKho,
    DieuChinhViTri,
    DonHang,
    Ghep,
    LuotQuet,
    SuCo,
    Tep,
    TuChoiChuyen,
)

__all__ = [
    "Base",
    "Bai",
    "BangGia",
    "CauHinh",
    "KhachHang",
    "LyDo",
    "NguoiDung",
    "Nut",
    "TaiXe",
    "Tuyen",
    "TuyenNut",
    "Xe",
    "ChiPhi",
    "ChiPhiCoDinhXe",
    "LichSuTrangThai",
    "NhatKyTien",
    "PhaiThu",
    "PhieuThu",
    "QuyetToan",
    "TamUng",
    "Chuyen",
    "DieuChinhViTri",
    "DiemDungKho",
    "DonHang",
    "Ghep",
    "LuotQuet",
    "SuCo",
    "Tep",
    "TuChoiChuyen",
]
