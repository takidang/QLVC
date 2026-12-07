from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.loi import LoiNghiepVu
from app.models import NguoiDung
from app.modules.danh_muc.tuyen import service
from app.modules.danh_muc.tuyen.schemas import TuyenRa, TuyenSua, TuyenVao, TuyenVeVao
from app.phan_trang import DanhSach, PhanTrang, phan_trang

router = APIRouter(prefix="/api/tuyen", tags=["tuyen"], dependencies=[Depends(can_vai_tro("DIEU_PHOI"))])
Db = Annotated[Session, Depends(get_db)]
DieuPhoi = Annotated[NguoiDung, Depends(can_vai_tro("DIEU_PHOI"))]


def _luong_phu_xe_chi_quan_ly(vao, nd: NguoiDung) -> None:
    """D5 BR-106: lương phụ xe do công ty (Quản lý) quy định; Điều phối gửi trường này → 403."""
    if "dm_luong_phu_xe" in vao.model_fields_set and nd.vai_tro != "QUAN_LY":
        raise LoiNghiepVu("KHONG_DU_QUYEN", "Chỉ Quản lý nhập lương phụ xe", 403)


@router.get("", response_model=DanhSach[TuyenRa])
def danh_sach(
    db: Db,
    pt: Annotated[PhanTrang, Depends(phan_trang)],
    trang_thai: Literal["HOAT_DONG", "NGUNG"] | None = None,
    tim: str | None = None,
):
    du_lieu, tong = service.danh_sach(db, pt, trang_thai, tim)
    return {"du_lieu": du_lieu, "tong": tong}


@router.post("", response_model=TuyenRa, status_code=201)
def tao(vao: TuyenVao, db: Db, nd: DieuPhoi):
    _luong_phu_xe_chi_quan_ly(vao, nd)
    return service.lay(db, service.tao(db, vao))


@router.get("/{tuyen_id}", response_model=TuyenRa)
def chi_tiet(tuyen_id: int, db: Db):
    return service.lay(db, tuyen_id)


@router.post("/{tuyen_id}/tuyen-ve", response_model=TuyenRa, status_code=201)
def tao_tuyen_ve(tuyen_id: int, vao: TuyenVeVao, db: Db, nd: DieuPhoi):
    """D1-AC4: tạo tuyến về từ tuyến đi."""
    _luong_phu_xe_chi_quan_ly(vao, nd)
    return service.lay(db, service.tao_tuyen_ve(db, tuyen_id, vao))


@router.patch("/{tuyen_id}", response_model=TuyenRa)
def sua(tuyen_id: int, vao: TuyenSua, db: Db, nd: DieuPhoi):
    _luong_phu_xe_chi_quan_ly(vao, nd)
    service.sua(db, tuyen_id, vao)
    return service.lay(db, tuyen_id)
