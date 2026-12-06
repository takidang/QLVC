from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.modules.danh_muc.bang_gia import service
from app.modules.danh_muc.bang_gia.schemas import BangGiaRa, BangGiaSua, BangGiaVao
from app.phan_trang import DanhSach, PhanTrang, phan_trang

router = APIRouter(prefix="/api/bang-gia", tags=["bang-gia"], dependencies=[Depends(can_vai_tro("QUAN_LY"))])
Db = Annotated[Session, Depends(get_db)]


def _ra(db: Session, ds: list) -> list[BangGiaRa]:
    ap_dung, ten = service.id_dang_ap_dung(db), service.ten_kho(db, ds)
    return [
        BangGiaRa(
            id=bg.id,
            kho_lay_id=bg.kho_lay_id,
            ten_kho_lay=ten[bg.kho_lay_id],
            kho_giao_id=bg.kho_giao_id,
            ten_kho_giao=ten[bg.kho_giao_id],
            don_gia_kg=bg.don_gia_kg,
            cuoc_toi_thieu=bg.cuoc_toi_thieu,
            hieu_luc_tu=bg.hieu_luc_tu,
            dang_ap_dung=bg.id in ap_dung,
        )
        for bg in ds
    ]


@router.get("", response_model=DanhSach[BangGiaRa])
def danh_sach(db: Db, pt: Annotated[PhanTrang, Depends(phan_trang)], tim: str | None = None):
    du_lieu, tong = service.danh_sach(db, pt, tim)
    return {"du_lieu": _ra(db, du_lieu), "tong": tong}


@router.post("", response_model=BangGiaRa, status_code=201)
def tao(vao: BangGiaVao, db: Db):
    return _ra(db, [service.tao(db, vao)])[0]


@router.patch("/{bg_id}", response_model=BangGiaRa)
def sua(bg_id: int, vao: BangGiaSua, db: Db):
    return _ra(db, [service.sua(db, bg_id, vao)])[0]
