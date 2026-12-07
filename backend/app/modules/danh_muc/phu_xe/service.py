"""D5 UC-43 danh mục phụ xe (BR-104) và nhận / nghỉ hộ (BR-105)."""

import re

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.loi import LoiNghiepVu
from app.models import Chuyen, LichSuTrangThai, NguoiDung, PhuXe
from app.modules.danh_muc.phu_xe.schemas import PhuXeSua, PhuXeVao
from app.modules.danh_muc.xe.service import kiem_kho_goc
from app.phan_trang import PhanTrang
from app.thoi_gian import bay_gio

CHUA_XONG = ("LAP", "DA_CHOT", "DANG_CHAY")
TRUNG = {
    "uq_phu_xe_sdt": ("SDT_TRUNG", "Số điện thoại {sdt} đã có phụ xe khác"),
    "uq_phu_xe_ma": ("MA_TRUNG", "Mã phụ xe {ma} đã có"),
    "uq_phu_xe_cccd": ("CCCD_TRUNG", "CCCD {cccd} đã có phụ xe khác"),
}


def _luu(db: Session, px: PhuXe) -> None:
    # Trùng bắt bằng ràng buộc unique ở CSDL (hai người thêm cùng lúc chỉ một người thành công)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        rang_buoc = getattr(getattr(e.orig, "diag", None), "constraint_name", "") or ""
        if rang_buoc not in TRUNG:
            raise
        ma, mau = TRUNG[rang_buoc]
        raise LoiNghiepVu(ma, mau.format(sdt=px.sdt, ma=px.ma, cccd=px.cccd), 409) from None
    db.refresh(px)


def tao(db: Session, vao: PhuXeVao) -> PhuXe:
    kiem_kho_goc(db, vao.kho_goc_id)
    px = PhuXe(**vao.model_dump())
    db.add(px)
    _luu(db, px)
    return px


def lay(db: Session, px_id: int, khoa: bool = False) -> PhuXe:
    px = db.get(PhuXe, px_id, with_for_update=khoa)
    if px is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy phụ xe", 404)
    return px


def danh_sach(db: Session, pt: PhanTrang, trang_thai: str | None, tim: str | None) -> tuple[list[PhuXe], int]:
    loc = select(PhuXe)
    if trang_thai:
        loc = loc.where(PhuXe.trang_thai == trang_thai)
    if tim and (tim := tim.strip()):
        dk = [PhuXe.ho_ten.icontains(tim, autoescape=True), PhuXe.ma.icontains(tim, autoescape=True)]
        if so := re.sub(r"[\s.\-]", "", tim):
            dk.append(PhuXe.sdt.contains(so, autoescape=True))
        loc = loc.where(or_(*dk))
    tong = db.scalar(select(func.count()).select_from(loc.subquery()))
    return list(db.scalars(loc.order_by(PhuXe.ho_ten, PhuXe.id).offset(pt.bo_qua).limit(pt.so_dong))), tong


def sua(db: Session, px_id: int, vao: PhuXeSua) -> PhuXe:
    px = lay(db, px_id, khoa=True)
    thay_doi = vao.model_dump(exclude_unset=True)
    kiem_kho_goc(db, thay_doi.get("kho_goc_id"))
    if thay_doi.get("trang_thai") == "NGUNG" and px.trang_thai != "NGUNG":
        # BR-104: còn chuyến chưa xong thì đổi người trước
        con = db.scalar(
            select(Chuyen.ma_chuyen).where(Chuyen.phu_xe_id == px.id, Chuyen.trang_thai.in_(CHUA_XONG)).limit(1)
        )
        if con:
            raise LoiNghiepVu("BR-104", f"Phụ xe còn chuyến {con} chưa xong: đổi người trước khi ngừng", 422)
    for truong, gia_tri in thay_doi.items():
        setattr(px, truong, gia_tri)
    _luu(db, px)
    return px


def nghi(db: Session, px_id: int, nghi: bool, nd: NguoiDung) -> PhuXe:
    """BR-105: phụ xe không có tài khoản, Điều phối bấm Nghỉ / Sẵn sàng hộ; ghi lịch sử."""
    px = lay(db, px_id, khoa=True)
    luc = bay_gio()
    if nghi:
        px.nghi_tu = luc
    else:
        px.san_sang_luc = luc
    db.add(
        LichSuTrangThai(
            doi_tuong="PHU_XE", doi_tuong_id=px.id, tu=None, sang="NGHI" if nghi else "SAN_SANG", nguoi=nd.id
        )
    )
    _luu(db, px)
    return px
