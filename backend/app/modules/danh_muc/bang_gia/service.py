from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.loi import LoiNghiepVu
from app.models import BangGia, Nut
from app.modules.danh_muc.bang_gia.schemas import BangGiaSua, BangGiaVao
from app.phan_trang import PhanTrang
from app.thoi_gian import hom_nay_vn

CAP = (BangGia.kho_lay_id, BangGia.kho_giao_id)
KhoLay, KhoGiao = aliased(Nut), aliased(Nut)


def tra_gia(db: Session, kho_lay_id: int, kho_giao_id: int, ngay: date) -> BangGia | None:
    """BR-48: mức giá của cặp kho đang có hiệu lực tại ngày đó (hiệu lực mới nhất ≤ ngày). Không có → None."""
    return db.scalar(
        select(BangGia)
        .where(BangGia.kho_lay_id == kho_lay_id, BangGia.kho_giao_id == kho_giao_id, BangGia.hieu_luc_tu <= ngay)
        .order_by(BangGia.hieu_luc_tu.desc())
        .limit(1)
    )


def _kho(db: Session, kho_id: int) -> Nut:
    kho = db.get(Nut, kho_id)
    if kho is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", f"Không tìm thấy kho {kho_id}", 404)
    return kho


def _luu(db: Session, bg: BangGia) -> BangGia:
    with db.no_autoflush:  # kiểm kho trước khi ghi: kho sai báo 404, không để khóa ngoại báo 500
        lay_, giao = _kho(db, bg.kho_lay_id), _kho(db, bg.kho_giao_id)
    if lay_.id == giao.id:
        raise LoiNghiepVu("BR-48", "Kho lấy và kho giao phải khác nhau")
    # Trùng cặp kho + ngày hiệu lực bắt bằng unique ở CSDL: hai người thêm cùng lúc chỉ một người thành công
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise LoiNghiepVu(
            "BANG_GIA_TRUNG",
            f"Đã có giá kho {lay_.ten} → kho {giao.ten} hiệu lực từ {bg.hieu_luc_tu:%d/%m/%Y}",
            409,
        ) from None
    return bg


def tao(db: Session, vao: BangGiaVao) -> BangGia:
    bg = BangGia(**vao.model_dump())
    db.add(bg)
    return _luu(db, bg)


def lay(db: Session, bg_id: int, khoa: bool = False) -> BangGia:
    bg = db.get(BangGia, bg_id, with_for_update=khoa)
    if bg is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy mức giá", 404)
    return bg


def sua(db: Session, bg_id: int, vao: BangGiaSua) -> BangGia:
    bg = lay(db, bg_id, khoa=True)
    for truong, gia_tri in vao.model_dump(exclude_unset=True).items():
        setattr(bg, truong, gia_tri)
    return _luu(db, bg)


def id_dang_ap_dung(db: Session) -> set[int]:
    """Mỗi cặp kho một mức đang áp dụng hôm nay (giờ Việt Nam)."""
    q = (
        select(BangGia.id)
        .where(BangGia.hieu_luc_tu <= hom_nay_vn())
        .ext(distinct_on(*CAP))
        .order_by(*CAP, BangGia.hieu_luc_tu.desc())
    )
    return set(db.scalars(q))


def ten_kho(db: Session, ds: list[BangGia]) -> dict[int, str]:
    ids = {x for bg in ds for x in (bg.kho_lay_id, bg.kho_giao_id)}
    return dict(db.execute(select(Nut.id, Nut.ten).where(Nut.id.in_(ids))).all()) if ids else {}


def danh_sach(db: Session, pt: PhanTrang, tim: str | None) -> tuple[list[BangGia], int]:
    loc = select(BangGia).join(KhoLay, KhoLay.id == BangGia.kho_lay_id).join(KhoGiao, KhoGiao.id == BangGia.kho_giao_id)
    if tim and (tim := tim.strip()):
        loc = loc.where(or_(KhoLay.ten.icontains(tim, autoescape=True), KhoGiao.ten.icontains(tim, autoescape=True)))
    tong = db.scalar(select(func.count()).select_from(loc.subquery()))
    bg = db.scalars(
        loc.order_by(KhoLay.ten, KhoGiao.ten, BangGia.hieu_luc_tu.desc()).offset(pt.bo_qua).limit(pt.so_dong)
    ).all()
    return list(bg), tong
