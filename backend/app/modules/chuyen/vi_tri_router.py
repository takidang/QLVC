"""API vị trí xe, tài xế (story D1): xem vị trí, chỉnh tay (BR-77), dỡ hàng sau sự cố (BR-68, 69)."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.kieu import ChuBatBuoc
from app.loi import LoiNghiepVu
from app.models import Chuyen, DieuChinhViTri, DonHang, NguoiDung, Nut, TaiXe, Xe
from app.modules.chuyen import vi_tri
from app.thoi_gian import bay_gio

DIEU_PHOI = can_vai_tro("DIEU_PHOI")  # Quản lý kế thừa
router = APIRouter(prefix="/api/vi-tri", tags=["vi-tri"])
Db = Annotated[Session, Depends(get_db)]
DoiTuong = Literal["XE", "TAI_XE"]


class ViTriRa(BaseModel):
    doi_tuong: str
    doi_tuong_id: int
    loai: str  # KHO | BAI | TREN_DUONG
    nut_id: int | None
    noi: str
    luc: datetime


class ChinhViTriVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doi_tuong: DoiTuong
    doi_tuong_id: int
    nut_id: int | None = None  # trống = bãi
    ly_do: ChuBatBuoc = Field(max_length=300)


class DoHangVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    xe_id: int
    nut_id: int  # kho nơi dỡ, kho ký giữ


def _co_that(db: Session, doi_tuong: str, id_: int) -> None:
    if db.get(Xe if doi_tuong == "XE" else TaiXe, id_) is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy xe" if doi_tuong == "XE" else "Không tìm thấy tài xế", 404)


def _ra(db: Session, doi_tuong: str, id_: int, luc: datetime) -> dict:
    v = vi_tri.vi_tri(db, doi_tuong, id_, luc)
    return {
        "doi_tuong": doi_tuong,
        "doi_tuong_id": id_,
        "loai": v.loai,
        "nut_id": v.nut_id,
        "noi": vi_tri.ten_noi(db, v),
        "luc": luc,
    }


@router.get("", response_model=ViTriRa, dependencies=[Depends(DIEU_PHOI)])
def xem(db: Db, doi_tuong: DoiTuong, doi_tuong_id: int, luc: AwareDatetime | None = None):
    """Vị trí lúc `luc` (mặc định bây giờ), suy từ chuyến và lần chỉnh tay (BR-74, 75, 77)."""
    _co_that(db, doi_tuong, doi_tuong_id)
    return _ra(db, doi_tuong, doi_tuong_id, luc or bay_gio())


@router.post("/chinh", response_model=ViTriRa, status_code=201)
def chinh(vao: ChinhViTriVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """BR-77: Điều phối ghi xe hoặc người đang ở kho nào (trống = bãi), lý do bắt buộc; giữ lịch sử.
    Không cho khi đang có chuyến DANG_CHAY."""
    _co_that(db, vao.doi_tuong, vao.doi_tuong_id)
    if vao.nut_id is not None and db.get(Nut, vao.nut_id) is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy kho", 404)
    cot = Chuyen.xe_id if vao.doi_tuong == "XE" else Chuyen.tai_xe_id
    dang_chay = db.scalar(
        select(Chuyen.ma_chuyen).where(cot == vao.doi_tuong_id, Chuyen.trang_thai == "DANG_CHAY").limit(1)
    )
    if dang_chay:
        raise LoiNghiepVu("BR-77", f"Đang chạy chuyến {dang_chay}, không chỉnh vị trí được")
    luc = bay_gio()
    cu = vi_tri.vi_tri(db, vao.doi_tuong, vao.doi_tuong_id, luc)
    db.add(
        DieuChinhViTri(
            doi_tuong=vao.doi_tuong,
            doi_tuong_id=vao.doi_tuong_id,
            nut_cu_id=cu.nut_id,
            nut_id=vao.nut_id,
            ly_do=vao.ly_do,
            nguoi_id=nd.id,
        )
    )
    db.commit()
    return _ra(db, vao.doi_tuong, vao.doi_tuong_id, bay_gio())


@router.post("/do-hang", dependencies=[Depends(DIEU_PHOI)])
def do_hang(vao: DoHangVao, db: Db):
    """BR-68, 69: xe sự cố đã về kho → dỡ hàng còn trên xe, kho ký giữ; nơi giữ hàng chuyển sang kho đó.
    Xe phải đang đứng ở kho này."""
    xe = db.get(Xe, vao.xe_id, with_for_update=True)
    if xe is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy xe", 404)
    if db.get(Nut, vao.nut_id) is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy kho", 404)
    v = vi_tri.vi_tri(db, "XE", xe.id, bay_gio())
    if (v.loai, v.nut_id) != (vi_tri.KHO, vao.nut_id):
        raise LoiNghiepVu("BR-69", f"Xe {xe.bien_so} đang ở {vi_tri.ten_noi(db, v)}, không dỡ ở kho này được")
    don = list(db.scalars(select(DonHang).where(DonHang.xe_giu_id == xe.id).with_for_update()))
    for d in don:
        d.xe_giu_id, d.nut_giu_id = None, vao.nut_id
    db.commit()
    return {"so_don": len(don)}
