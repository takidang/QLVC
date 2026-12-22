"""Điểm dừng của chuyến đang chạy (story D3): tới / rời kho (BR-98), trễ tính từ giờ tới (BR-73), tải hiện tại
(BR-97), đơn còn chờ ở kho đang đứng (BR-38, 98). Dùng chung cho trang tài xế, quét mã và chi tiết chuyến."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.chuyen import PHUT
from app.domain.lich_trinh import lich_trinh, tren_tuyen
from app.loi import LoiNghiepVu
from app.models import Chuyen, DiemDungKho, DonHang, Ghep, LuotQuet, NguoiDung, Nut, Xe
from app.modules.chuyen import service
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.thoi_gian import GIO_VN, bay_gio

Gps = tuple[Decimal, Decimal] | None


def tao(db: Session, c: Chuyen) -> None:
    """Lúc bắt đầu chuyến: mỗi kho có việc một điểm dừng, giờ tới dự kiến theo lịch trình (BR-63). Chưa commit."""
    nc = service.ngu_canh(db, c)
    dg = tren_tuyen(service.don_dang_ghep(db, c.id), nc.thu_tu)
    gio: dict[int, datetime] = {}
    for p in lich_trinh(c.khoi_hanh_du_kien, nc.thu_tu, nc.phut, dg, nc.ts):
        gio.setdefault(p.nut, p.eta)
    db.add_all(DiemDungKho(chuyen_id=c.id, nut_id=n, thu_tu=nc.thu_tu[n], gio_du_kien=t) for n, t in gio.items())


def cac_diem(db: Session, chuyen_id: int) -> list[DiemDungKho]:
    return list(db.scalars(select(DiemDungKho).where(DiemDungKho.chuyen_id == chuyen_id).order_by(DiemDungKho.thu_tu)))


def dang_dung(db: Session, chuyen_id: int) -> DiemDungKho | None:
    """Kho xe đang đứng: đã bấm "Đã tới kho", chưa bấm "Rời kho"."""
    return db.scalar(
        select(DiemDungKho).where(
            DiemDungKho.chuyen_id == chuyen_id, DiemDungKho.toi_luc.is_not(None), DiemDungKho.roi_luc.is_(None)
        )
    )


def _ten(db: Session, nut_id: int) -> str:
    return db.scalar(select(Nut.ten).where(Nut.id == nut_id)) or "?"


def don_cho(db: Session, chuyen_id: int, nut_id: int) -> dict[str, list[str]]:
    """Đơn của chuyến còn việc ở kho này: GIAO (đã lấy, chưa giao), LAY (đã ghép, chưa lấy). Kho lấy của đơn ghép
    lại là nơi đang giữ hàng (BR-69)."""
    ra: dict[str, list[str]] = {"GIAO": [], "LAY": []}
    for d in db.scalars(
        select(DonHang)
        .join(Ghep, Ghep.don_hang_id == DonHang.id)
        .where(Ghep.chuyen_id == chuyen_id, Ghep.hieu_luc, DonHang.trang_thai.in_(("DA_GHEP", "DA_LAY")))
        .order_by(DonHang.ma_don)
    ):
        if d.trang_thai == "DA_LAY" and d.nut_giao_id == nut_id:
            ra["GIAO"].append(d.ma_don)
        elif d.trang_thai == "DA_GHEP" and (d.nut_giu_id or d.nut_lay_id) == nut_id:
            ra["LAY"].append(d.ma_don)
    return ra


def toi_kho(db: Session, c: Chuyen, nut_id: int, gps: Gps, nguoi: NguoiDung) -> None:
    """BR-98: tới theo đúng thứ tự lộ trình, phải rời kho trước rồi mới tới kho sau. Giờ máy chủ. BR-73: trễ so với
    giờ tới dự kiến. BR-99: bỏ được kho chỉ còn việc nhận đơn thêm (quyết định 16). Gọi khi đã khóa chuyến."""
    from app.modules.chuyen import them_don  # them_don dùng module này

    ds = cac_diem(db, c.id)
    if not ds:  # chuyến đã chạy trước khi nâng CSDL (0.6) chưa có điểm dừng: tạo lúc bấm tới kho đầu tiên
        tao(db, c)
        db.flush()
        ds = cac_diem(db, c.id)
    dang = next((p for p in ds if p.toi_luc and not p.roi_luc), None)
    if dang is not None:
        raise LoiNghiepVu("BR-98", f'Xe chưa rời kho {_ten(db, dang.nut_id)}, bấm "Rời kho" trước', 409)
    ke = next((p for p in ds if p.toi_luc is None), None)
    if ke is None:
        raise LoiNghiepVu("BR-98", "Chuyến không còn kho nào phải tới", 409)
    if ke.nut_id != nut_id:
        chua = [p for p in ds if p.toi_luc is None]
        dich = next((i for i, p in enumerate(chua) if p.nut_id == nut_id), None)
        if dich is None:
            raise LoiNghiepVu("BR-98", f"Kho tiếp theo trong lộ trình là {_ten(db, ke.nut_id)}", 409)
        them_don.bo_kho(db, c, chua[:dich], nguoi)
        ke = next(p for p in cac_diem(db, c.id) if p.nut_id == nut_id)
    ke.toi_luc = bay_gio()
    ke.toi_lat, ke.toi_lng = gps or (None, None)
    ke.tre_phut = int((ke.toi_luc - ke.gio_du_kien).total_seconds() // 60)


def roi_kho(db: Session, c: Chuyen, gps: Gps) -> None:
    """BR-98: không rời được khi còn đơn của kho này chưa quét và chưa báo không lấy / giao được (kèm lý do)."""
    p = dang_dung(db, c.id)
    if p is None:
        raise LoiNghiepVu("BR-98", 'Xe chưa bấm "Đã tới kho" ở kho nào', 409)
    con = don_cho(db, c.id, p.nut_id)
    ma = con["GIAO"] + con["LAY"]
    if ma:
        raise LoiNghiepVu(
            "BR-98",
            f"Còn {len(ma)} đơn ở kho {_ten(db, p.nut_id)} chưa quét: {', '.join(ma)}. "
            "Quét, hoặc báo không lấy / giao được kèm lý do",
            chi_tiet=[{"ma": "BR-98", "thong_diep": f"Đơn {m} chưa quét", "ma_don": m} for m in ma],
        )
    from app.modules.chuyen import them_don  # them_don dùng module này

    if han := them_don.cho_toi(db, c, p):  # BR-80: có đơn phù hợp, chờ Điều phối tối đa CFG-12
        raise LoiNghiepVu(
            "BR-80",
            f"Đang chờ Điều phối xét thêm đơn, rời được lúc {han.astimezone(GIO_VN):%H:%M} "
            'hoặc khi Điều phối bấm "Không thêm"',
            422,
        )
    p.roi_luc = bay_gio()
    p.roi_lat, p.roi_lng = gps or (None, None)


def ra_diem(db: Session, c: Chuyen) -> list[dict]:
    """Điểm dừng kèm giờ tới mới: kho đã tới lấy giờ thật; kho sau lùi theo độ trễ của kho tới gần nhất (BR-73).
    `bo_qua_duoc`: kho chỉ còn việc nhận đơn thêm, tài xế được bỏ (BR-99)."""
    from app.modules.chuyen import them_don  # them_don dùng module này

    ds = cac_diem(db, c.id)
    if not ds:
        return []
    nguong = int(cau_hinh.lay(db, "CFG-09"))
    ten = dict(db.execute(select(Nut.id, Nut.ten).where(Nut.id.in_([p.nut_id for p in ds]))).all())
    lui = 0
    ra = []
    for p in ds:
        if p.toi_luc is not None:
            lui = max(0, p.tre_phut or 0)
        ra.append(
            {
                "nut_id": p.nut_id,
                "nut": ten[p.nut_id],
                "thu_tu": p.thu_tu,
                "gio_du_kien": p.gio_du_kien,
                "gio_toi_moi": p.toi_luc or p.gio_du_kien + lui * PHUT,
                "toi_luc": p.toi_luc,
                "roi_luc": p.roi_luc,
                "tre_phut": p.tre_phut,
                "tre": (p.tre_phut or 0) > nguong,
                "bo_qua_duoc": c.trang_thai == "DANG_CHAY" and them_don.bo_qua_duoc(db, c, p),
            }
        )
    return ra


def tre_gan_nhat(db: Session, chuyen_id: int) -> int | None:
    """Số phút trễ ở kho tới gần nhất (BR-73), None khi chưa tới kho nào."""
    return db.scalar(
        select(DiemDungKho.tre_phut)
        .where(DiemDungKho.chuyen_id == chuyen_id, DiemDungKho.toi_luc.is_not(None))
        .order_by(DiemDungKho.thu_tu.desc())
        .limit(1)
    )


def tai_hien_tai(db: Session, c: Chuyen) -> dict:
    """BR-97: trên xe (đã lấy, chưa giao: giao xong hoặc không được thì trừ ngay), giữ chỗ (đã ghép, chưa lấy), còn
    nhận được = tải xe − trên xe − giữ chỗ; kèm lúc số liệu đổi gần nhất."""
    xe = db.get(Xe, c.xe_id)
    tong = {
        tt: (kg or Decimal(0), m3 or Decimal(0))
        for tt, kg, m3 in db.execute(
            select(DonHang.trang_thai, func.sum(DonHang.kg), func.sum(DonHang.m3))
            .join(Ghep, Ghep.don_hang_id == DonHang.id)
            .where(Ghep.chuyen_id == c.id, Ghep.hieu_luc, DonHang.trang_thai.in_(("DA_GHEP", "DA_LAY")))
            .group_by(DonHang.trang_thai)
        )
    }
    khong = (Decimal("0.00"), Decimal("0.00"))
    tren, giu = tong.get("DA_LAY", khong), tong.get("DA_GHEP", khong)
    quet = db.scalar(
        select(func.max(LuotQuet.thoi_gian)).join(Ghep, Ghep.id == LuotQuet.ghep_id).where(Ghep.chuyen_id == c.id)
    )
    moc = [t for p in cac_diem(db, c.id) for t in (p.toi_luc, p.roi_luc)] + [quet, c.khoi_hanh_thuc_te]
    return {
        "tren_xe_kg": tren[0],
        "tren_xe_m3": tren[1],
        "giu_cho_kg": giu[0],
        "giu_cho_m3": giu[1],
        "con_nhan_kg": xe.tai_trong_kg - tren[0] - giu[0],
        "con_nhan_m3": xe.the_tich_m3 - tren[1] - giu[1],
        "cap_nhat_luc": max((t for t in moc if t is not None), default=None),
    }


def tre_lon_nhat(db: Session, chuyen_id: int) -> int | None:
    """Số phút trễ lớn nhất trong các kho đã tới: kho làm bật cờ trễ (BR-73), None khi chưa tới kho nào."""
    return db.scalar(
        select(func.max(DiemDungKho.tre_phut)).where(
            DiemDungKho.chuyen_id == chuyen_id, DiemDungKho.toi_luc.is_not(None)
        )
    )


def tre_qua_nguong(db: Session, chuyen_id: int, nguong: int) -> bool:
    return bool(
        db.scalar(
            select(func.count())
            .select_from(DiemDungKho)
            .where(DiemDungKho.chuyen_id == chuyen_id, DiemDungKho.tre_phut > nguong)
        )
    )
