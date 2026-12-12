"""Vị trí xe, tài xế từ CSDL và kiểm nối chuyến (nghiep-vu.md 0.6: BR-74…78). Quy tắc thuần ở app/domain/vi_tri.py."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.vi_tri import BAI, KHO, TREN_DUONG, ChinhTay, ChuyenDaLap, ViTri, vi_tri_luc
from app.models import Bai, Chuyen, DieuChinhViTri, Nut, PhuXe, TaiXe, TuyenNut, Xe
from app.thoi_gian import GIO_VN

XONG = ("HOAN_THANH", "DA_QUYET_TOAN")


def bai(db: Session) -> Bai | None:
    """Một bãi (A11)."""
    return db.scalar(select(Bai).order_by(Bai.id).limit(1))


def cong_duong_bai(c: Chuyen) -> bool:
    """Chuyến theo tuyến đi từ bãi: khởi hành là lúc rời kho, cộng thêm đường bãi → kho. Chuyến điều xe thì giờ và phút
    nhập tay đã tính từ bãi."""
    return c.tu_bai and c.tuyen_id is not None


def kho_gan_bai(db: Session) -> int | None:
    b = bai(db)
    return b.nut_id if b else None


def bat_dau(c: Chuyen, phut_bai: int) -> datetime:
    """Lúc xe, người bắt đầu bị chiếm: giờ khởi hành thật, hoặc dự kiến (trừ đường từ bãi)."""
    if c.khoi_hanh_thuc_te is not None:
        return c.khoi_hanh_thuc_te
    return c.khoi_hanh_du_kien - timedelta(minutes=phut_bai if cong_duong_bai(c) else 0)


def hoan_thanh(c: Chuyen) -> datetime:
    """Giờ hoàn thành thật nếu đã xong, không thì dự kiến (dữ liệu 0.5 không có thì lấy kết thúc dự kiến)."""
    return c.ket_thuc_thuc_te or c.hoan_thanh_du_kien or c.ket_thuc_du_kien


def kho_cuoi_tuyen(db: Session, tuyen_id: int | None) -> int | None:
    if tuyen_id is None:
        return None
    return db.scalar(
        select(TuyenNut.nut_id).where(TuyenNut.tuyen_id == tuyen_id).order_by(TuyenNut.thu_tu.desc()).limit(1)
    )


MO_HINH = {"XE": Xe, "TAI_XE": TaiXe, "PHU_XE": PhuXe}


def cot(doi_tuong: str):
    return {"XE": Chuyen.xe_id, "TAI_XE": Chuyen.tai_xe_id, "PHU_XE": Chuyen.phu_xe_id}[doi_tuong]


def con_tren_chuyen():
    """Phụ xe rời giữa đường (D5 BR-107) thì chuyến đó không còn giữ người: vị trí theo lần chỉnh tay ở kho rời."""
    return Chuyen.phu_xe_roi_luc.is_(None)


def chuyen_cua(db: Session, doi_tuong: str, id_: int, bo: int | None = None) -> list[Chuyen]:
    loc = select(Chuyen).where(cot(doi_tuong) == id_, Chuyen.trang_thai != "HUY", Chuyen.id != (bo or 0))
    if doi_tuong == "PHU_XE":
        loc = loc.where(con_tren_chuyen())
    return list(db.scalars(loc))


def vi_tri(db: Session, doi_tuong: str, id_: int, t: datetime, bo: int | None = None) -> ViTri:
    """BR-74, 75, 77: nơi xe (XE), tài xế (TAI_XE) hoặc phụ xe (PHU_XE, D5) đứng lúc t, bỏ qua chuyến `bo` (chuyến
    đang xét)."""
    b = bai(db)
    phut_bai = b.phut_den_kho if b else 0
    chuyen = []
    for c in chuyen_cua(db, doi_tuong, id_, bo):
        # Dữ liệu 0.5 chưa có kho cuối, nơi dừng: lấy kho cuối tuyến
        cuoi = c.nut_cuoi_id if (c.nut_cuoi_id is not None or c.den_bai) else kho_cuoi_tuyen(db, c.tuyen_id)
        dung = c.nut_dung_id if c.nut_dung_id is not None else cuoi
        chuyen.append(
            ChuyenDaLap(
                bat_dau(c, phut_bai), hoan_thanh(c), c.trang_thai in XONG, cuoi, c.den_bai, c.ket_thuc_bat_thuong, dung
            )
        )
    chinh = [
        ChinhTay(luc, nut)
        for luc, nut in db.execute(
            select(DieuChinhViTri.luc, DieuChinhViTri.nut_id).where(
                DieuChinhViTri.doi_tuong == doi_tuong, DieuChinhViTri.doi_tuong_id == id_
            )
        )
    ]
    goc = db.get(MO_HINH[doi_tuong], id_).kho_goc_id
    return vi_tri_luc(t, chuyen, chinh, goc)


def ten_noi(db: Session, v: ViTri) -> str:
    if v.loai == TREN_DUONG:
        return "trên đường (chuyến khác)"  # câu ghép luôn có "đang ở …" phía trước
    if v.loai == BAI:
        return "bãi xe"
    n = db.get(Nut, v.nut_id)
    return f"kho {n.ten}" if n else "chưa rõ"


@dataclass(frozen=True)
class Diem:
    """Một đầu của chuyến: kho, hoặc bãi."""

    nut_id: int | None
    o_bai: bool = False
    # Người đứng ở kho gắn bãi vẫn ra bãi lấy xe được (không so khi đối chiếu hai đầu chuyến)
    kho_gan_bai: int | None = field(default=None, compare=False)

    def khop(self, v: ViTri) -> bool:
        if self.o_bai:
            return v.loai == BAI or (v.loai == KHO and v.nut_id is not None and v.nut_id == self.kho_gan_bai)
        return v.loai == KHO and v.nut_id == self.nut_id

    @property
    def vi_tri(self) -> ViTri:
        return ViTri(BAI) if self.o_bai else ViTri(KHO, self.nut_id)


def _gio(t: datetime) -> str:
    return t.astimezone(GIO_VN).strftime("%H:%M %d/%m")


def xet_noi_chuyen(
    db: Session,
    ma: str,
    doi_tuong: str,
    id_: int,
    ai: str,
    luc: datetime,
    dau: Diem,
    cuoi: Diem,
    bo: int | None = None,
    kiem_sau: bool = True,
) -> list[dict]:
    """BR-74 (xe), 75 (tài xế): lúc `luc` phải đứng ở đầu chuyến; chuyến kế tiếp (nếu có) phải bắt đầu ở cuối chuyến
    này (kiểm cả hai phía, ghi chú BR-74). Trả danh sách vi phạm như các hàm xet_* khác."""
    vp = []
    hien = vi_tri(db, doi_tuong, id_, luc, bo)
    if not dau.khop(hien):
        vp.append(
            {
                "ma": ma,
                "thong_diep": f"{ai} lúc {_gio(luc)} đang ở {ten_noi(db, hien)}, "
                f"chuyến phải bắt đầu ở {ten_noi(db, dau.vi_tri)}",
            }
        )
    if not kiem_sau:
        return vp
    b = bai(db)
    phut_bai = b.phut_den_kho if b else 0
    sau = [c for c in chuyen_cua(db, doi_tuong, id_, bo) if bat_dau(c, phut_bai) > luc]
    ke = min(sau, key=lambda c: bat_dau(c, phut_bai), default=None)
    if ke is not None:
        dau_ke = Diem(None, True) if ke.tu_bai else Diem(ke.nut_dau_id)
        if dau_ke != cuoi:
            vp.append(
                {
                    "ma": ma,
                    "thong_diep": f"{ai} có chuyến {ke.ma_chuyen} lúc {_gio(bat_dau(ke, phut_bai))} bắt đầu ở "
                    f"{ten_noi(db, dau_ke.vi_tri)}, chuyến này lại kết thúc ở {ten_noi(db, cuoi.vi_tri)}",
                }
            )
    return vp
