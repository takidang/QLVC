from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.models import NguoiDung
from app.modules.danh_muc.phu_xe import service
from app.modules.danh_muc.phu_xe.schemas import PhuXeRa, PhuXeSua, PhuXeVao
from app.phan_trang import DanhSach, PhanTrang, phan_trang

router = APIRouter(prefix="/api/phu-xe", tags=["phu-xe"])
Db = Annotated[Session, Depends(get_db)]
# UC-43: Quản lý, Điều phối (Quản lý kế thừa Điều phối)
DIEU_PHOI = can_vai_tro("DIEU_PHOI")
DieuPhoi = Annotated[NguoiDung, Depends(DIEU_PHOI)]


@router.get("", response_model=DanhSach[PhuXeRa], dependencies=[Depends(DIEU_PHOI)])
def danh_sach(
    db: Db,
    pt: Annotated[PhanTrang, Depends(phan_trang)],
    trang_thai: Literal["HOAT_DONG", "NGUNG"] | None = None,
    tim: str | None = None,
):
    du_lieu, tong = service.danh_sach(db, pt, trang_thai, tim)
    return {"du_lieu": du_lieu, "tong": tong}


@router.post("", response_model=PhuXeRa, status_code=201, dependencies=[Depends(DIEU_PHOI)])
def tao(vao: PhuXeVao, db: Db):
    return service.tao(db, vao)


@router.get("/{px_id}", response_model=PhuXeRa, dependencies=[Depends(DIEU_PHOI)])
def chi_tiet(px_id: int, db: Db):
    return service.lay(db, px_id)


@router.patch("/{px_id}", response_model=PhuXeRa, dependencies=[Depends(DIEU_PHOI)])
def sua(px_id: int, vao: PhuXeSua, db: Db):
    return service.sua(db, px_id, vao)


@router.post("/{px_id}/nghi", response_model=PhuXeRa)
def nghi(px_id: int, db: Db, nd: DieuPhoi):
    return service.nghi(db, px_id, True, nd)


@router.post("/{px_id}/san-sang", response_model=PhuXeRa)
def san_sang(px_id: int, db: Db, nd: DieuPhoi):
    return service.nghi(db, px_id, False, nd)
