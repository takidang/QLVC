from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Form, UploadFile
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.loi import LoiNghiepVu
from app.luu_tru import KICH_THUOC_TOI_DA
from app.models import NguoiDung
from app.modules.chuyen import nhan_nghi
from app.modules.toi import service
from app.modules.toi.schemas import (
    ChuyenCuaToi,
    ChuyenCuaToiChiTiet,
    TiepTucVao,
    ToiRoiKhoVao,
    TrangThaiNhan,
    TuChoiToiVao,
)
from app.phan_trang import DanhSach, PhanTrang, phan_trang

router = APIRouter(prefix="/api/toi", tags=["toi"])
Db = Annotated[Session, Depends(get_db)]
TaiXeDangNhap = Annotated[NguoiDung, Depends(can_vai_tro("TAI_XE"))]  # chỉ tài xế (BR-57)


@router.get("/chuyen", response_model=DanhSach[ChuyenCuaToi])
def danh_sach(
    db: Db,
    nd: TaiXeDangNhap,
    pt: Annotated[PhanTrang, Depends(phan_trang)],
    nhom: Literal["can_lam", "da_xong"] = "can_lam",
):
    du_lieu, tong = service.danh_sach(db, nd, nhom, pt)
    return {"du_lieu": du_lieu, "tong": tong}


# ---------- D4 PR B: nhận / nghỉ (BR-85), từ chối (BR-87) ----------


@router.get("/nhan-chuyen", response_model=TrangThaiNhan)
def nhan_chuyen(db: Db, nd: TaiXeDangNhap):
    return nhan_nghi.trang_thai_toi(db, nd)


@router.post("/san-sang", response_model=TrangThaiNhan)
def san_sang(db: Db, nd: TaiXeDangNhap):
    return nhan_nghi.san_sang_toi(db, nd)


@router.post("/chuyen/{chuyen_id}/tiep-tuc", response_model=TrangThaiNhan)
def tiep_tuc(chuyen_id: int, vao: TiepTucVao, db: Db, nd: TaiXeDangNhap):
    return nhan_nghi.tra_loi(db, nd, chuyen_id, vao.chay_tiep)


@router.post("/chuyen/{chuyen_id}/tu-choi", status_code=204)
def tu_choi(chuyen_id: int, vao: TuChoiToiVao, db: Db, nd: TaiXeDangNhap):
    service.tu_choi(db, nd, chuyen_id, vao.ly_do)


@router.get("/chuyen/{chuyen_id}", response_model=ChuyenCuaToiChiTiet)
def chi_tiet(chuyen_id: int, db: Db, nd: TaiXeDangNhap):
    return service.chi_tiet(db, nd, chuyen_id)


Km = Annotated[int, Form(ge=0, le=9_999_999)]


def _doc(anh: UploadFile) -> bytes:
    # Đọc tối đa giới hạn + 1 byte: đủ để biết ảnh quá lớn mà không nạp cả file lớn vào bộ nhớ
    return anh.file.read(KICH_THUOC_TOI_DA + 1)


@router.post("/chuyen/{chuyen_id}/bat-dau", response_model=ChuyenCuaToiChiTiet)
def bat_dau(chuyen_id: int, km_bat_dau: Km, anh_dong_ho: UploadFile, db: Db, nd: TaiXeDangNhap):
    service.bat_dau(db, nd, chuyen_id, km_bat_dau, _doc(anh_dong_ho))
    return service.chi_tiet(db, nd, chuyen_id)


@router.post("/chuyen/{chuyen_id}/ket-thuc", response_model=ChuyenCuaToiChiTiet)
def ket_thuc(chuyen_id: int, km_ket_thuc: Km, anh_dong_ho: UploadFile, db: Db, nd: TaiXeDangNhap):
    service.ket_thuc(db, nd, chuyen_id, km_ket_thuc, _doc(anh_dong_ho))
    return service.chi_tiet(db, nd, chuyen_id)


def _gps(vao: ToiRoiKhoVao):
    if (vao.lat is None) != (vao.lng is None):
        raise LoiNghiepVu("DU_LIEU_KHONG_HOP_LE", "Cần gửi đủ cả vĩ độ và kinh độ", 400)
    return (vao.lat, vao.lng) if vao.lat is not None else None


@router.post("/chuyen/{chuyen_id}/toi-kho", response_model=ChuyenCuaToiChiTiet)
def toi_kho(chuyen_id: int, vao: ToiRoiKhoVao, db: Db, nd: TaiXeDangNhap):
    """D3 (BR-98): tài xế bấm "Đã tới kho"; giờ máy chủ."""
    service.toi_kho(db, nd, chuyen_id, vao.nut_id, _gps(vao))
    return service.chi_tiet(db, nd, chuyen_id)


@router.post("/chuyen/{chuyen_id}/roi-kho", response_model=ChuyenCuaToiChiTiet)
def roi_kho(chuyen_id: int, vao: ToiRoiKhoVao, db: Db, nd: TaiXeDangNhap):
    """D3 (BR-98): tài xế bấm "Rời kho"; còn đơn của kho chưa quét → 422."""
    if vao.nut_id is not None:
        raise LoiNghiepVu("DU_LIEU_KHONG_HOP_LE", "Rời kho không cần chọn kho", 400)
    service.roi_kho(db, nd, chuyen_id, _gps(vao))
    return service.chi_tiet(db, nd, chuyen_id)
