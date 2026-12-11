import unicodedata
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from fractions import Fraction

from sqlalchemy import func, or_, select, true, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.chuyen import (
    GioNguoi,
    LichChuyen,
    TaiXeXet,
    XeXet,
    ket_thuc_chay_rong,
    xet_gio_lai,
    xet_tai_xe,
    xet_trung_lich,
    xet_xe,
)
from app.domain.cuoc import cuoc_doanh_thu
from app.domain.gio_lai import NGAY, Ca, Doan, doan_lai_ke_hoach, doan_lai_thuc, phut_dung
from app.domain.lich_trinh import (
    DonGhep,
    ThamSoDung,
    ket_thuc_du_kien,
    lai_du_kien,
    lich_trinh,
    tai_lon_nhat,
    tren_tuyen,
    ty_le_lap_day,
    xet_ghep,
    xet_tai,
)
from app.domain.nhan_nghi import CHAY_TIEP, NGHI, SAN_SANG, trang_thai_sau_chuyen
from app.domain.vi_tri import DinhMuc, dinh_muc_chuyen, kho_cuoi_chuyen
from app.loi import LoiNghiepVu
from app.models import (
    Chuyen,
    DonHang,
    Ghep,
    LichSuTrangThai,
    NguoiDung,
    Nut,
    PhuXe,
    TaiXe,
    TamUng,
    TuChoiChuyen,
    Tuyen,
    TuyenNut,
    Xe,
)
from app.modules.chuyen import vi_tri
from app.modules.chuyen.schemas import ChuyenVao
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.modules.don.service import ra_don, truy_van_don
from app.phan_trang import PhanTrang
from app.thoi_gian import GIO_VN, bay_gio


@dataclass
class KhungChuyen:
    """Chuyến định lập: tuyến, đoạn chạy (kho đầu → kho cuối), giờ, kết thúc dự kiến khi chưa có đơn, CFG.

    `ket_thuc` là lúc **người** được chạy tiếp (hoàn thành + CFG-05); xe được chạy tiếp sớm hơn (CFG-27, BR-76)."""

    tuyen: Tuyen
    phut_lai: int
    khoi_hanh: datetime
    ket_thuc: datetime
    gio: GioNguoi
    cfg05: int = 0
    cfg27: int = 0
    nut_dau: int | None = None
    nut_cuoi: int | None = None
    tu_bai: bool = False
    phut_bai: int = 0
    doan: tuple[Doan, ...] | None = None  # đoạn lái theo lịch trình khi chuyến đã có đơn (mục 2.1, BR-18)

    @property
    def ngay_ket_thuc(self) -> date:
        # Ngày so hạn giấy tờ (BR-12, 13, 15) theo giờ Việt Nam (quyết định UC-11 số 1); 0.6: ngày hoàn thành
        return self.hoan_thanh.astimezone(GIO_VN).date()

    @property
    def bat_dau(self) -> datetime:
        """Xe, người bị chiếm từ lúc rời bãi nếu đi từ bãi (BR-26, 74)."""
        return self.khoi_hanh - timedelta(minutes=self.phut_bai if self.tu_bai else 0)

    @property
    def hoan_thanh(self) -> datetime:
        return self.ket_thuc - timedelta(minutes=self.cfg05)

    @property
    def ket_thuc_xe(self) -> datetime:
        return self.hoan_thanh + timedelta(minutes=self.cfg27)

    def cac_doan(self) -> list[Doan]:
        if self.doan is not None:
            return list(self.doan)
        return LichChuyen("", self.bat_dau, self.ket_thuc, self.phut_lai).cac_doan()

    @property
    def ca(self) -> Ca:
        return Ca("", self.bat_dau, self.hoan_thanh)


def _gio_nguoi(db: Session) -> GioNguoi:
    """CFG-07 (số đầu), 19, 31, 28, 29, 32 cho BR-18, 84, 19, 111."""
    so = [int(cau_hinh.lay(db, m)) for m in ("CFG-19", "CFG-31", "CFG-28", "CFG-29", "CFG-32")]
    return GioNguoi(int(cau_hinh.lay(db, "CFG-07").split("/")[0]), *so)


def _phut_kho(db: Session, tuyen_id: int) -> dict[int, int]:
    """Phút từ điểm đầu tuyến của từng kho trên tuyến."""
    # Không dùng dict(result): Result có .keys() nên dict() coi nó là mapping
    dong = db.execute(select(TuyenNut.nut_id, TuyenNut.phut_tu_diem_dau).where(TuyenNut.tuyen_id == tuyen_id))
    return {n: p for n, p in dong}


def _khung(
    db: Session,
    tuyen_id: int,
    khoi_hanh: datetime,
    nut_dau: int | None = None,
    nut_cuoi: int | None = None,
    tu_bai: bool = False,
) -> KhungChuyen:
    tuyen = db.get(Tuyen, tuyen_id)
    if tuyen is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tuyến", 404)
    phut_kho = _phut_kho(db, tuyen_id)
    # Đoạn chạy: kho đầu → kho cuối của chuyến (0.6); chưa biết (dữ liệu 0.5) thì cả tuyến
    if phut_kho:
        nut_dau = nut_dau if nut_dau in phut_kho else min(phut_kho, key=phut_kho.get)
        nut_cuoi = nut_cuoi if nut_cuoi in phut_kho else max(phut_kho, key=phut_kho.get)
    phut = phut_kho.get(nut_cuoi, 0) - phut_kho.get(nut_dau, 0)
    b = vi_tri.bai(db) if tu_bai else None
    phut_bai = b.phut_den_kho if b else 0
    dem, xe = int(cau_hinh.lay(db, "CFG-05")), int(cau_hinh.lay(db, "CFG-27"))
    ket_thuc = ket_thuc_chay_rong(khoi_hanh, phut, dem)
    return KhungChuyen(
        tuyen, phut + phut_bai, khoi_hanh, ket_thuc, _gio_nguoi(db), dem, xe, nut_dau, nut_cuoi, tu_bai, phut_bai
    )


def _khung_chuyen(db: Session, c: Chuyen) -> KhungChuyen:
    """Khung của chuyến đã lập, đúng đoạn chạy và bãi của nó."""
    if c.tuyen_id is None:
        return _khung_dieu_xe(db, c.khoi_hanh_du_kien, c.phut_du_kien or 0, c.nut_dau_id, c.nut_cuoi_id, c.tu_bai)
    return _khung(db, c.tuyen_id, c.khoi_hanh_du_kien, c.nut_dau_id, c.nut_cuoi_id, c.tu_bai)


def _khung_dieu_xe(
    db: Session, khoi_hanh: datetime, phut: int, nut_dau: int | None, nut_cuoi: int | None, tu_bai: bool
) -> KhungChuyen:
    """Chuyến điều xe (BR-77): không tuyến; thời gian chạy nhập tay, đã gồm đường từ bãi nên không cộng phút bãi."""
    phut_bai = 0
    dem, xe = int(cau_hinh.lay(db, "CFG-05")), int(cau_hinh.lay(db, "CFG-27"))
    ket_thuc = ket_thuc_chay_rong(khoi_hanh, phut, dem)
    return KhungChuyen(
        None, phut + phut_bai, khoi_hanh, ket_thuc, _gio_nguoi(db), dem, xe, nut_dau, nut_cuoi, tu_bai, phut_bai
    )


def _lich(
    db: Session, cot, ids: list[int], k: KhungChuyen, bo: int | None, cho_xe: bool = False
) -> dict[int, list[LichChuyen]]:
    """Chuyến khác HUY của các xe / tài xế này, chạm tới các tuần mà chuyến mới chạm, thêm 2 ngày hai bên (đủ cho
    BR-16…19, 24 giờ của BR-18, 111 và đợt BR-84 nối qua đầu tuần).

    `bo`: id chuyến đang xét lại (ghép đơn), không so với chính nó. Khoảng chiếm (BR-64, 76): bắt đầu từ lúc rời bãi;
    hết ở hoàn thành + CFG-27 với xe, + CFG-05 với người; đã chạy xong (kể cả kết thúc do sự cố) thì theo giờ thật."""
    dau = k.khoi_hanh.astimezone(GIO_VN).date()
    tu = min(datetime.combine(dau - timedelta(days=dau.weekday()), time(), GIO_VN), k.bat_dau - timedelta(days=2))
    cuoi = max(k.ket_thuc, k.khoi_hanh + timedelta(minutes=k.phut_lai)).astimezone(GIO_VN).date()
    den = datetime.combine(cuoi + timedelta(days=7 - cuoi.weekday()), time(), GIO_VN) + timedelta(days=2)
    ds = db.scalars(
        select(Chuyen).where(
            cot.in_(ids),
            Chuyen.trang_thai != "HUY",
            Chuyen.khoi_hanh_du_kien < den,
            func.greatest(Chuyen.ket_thuc_du_kien, func.coalesce(Chuyen.ket_thuc_thuc_te, Chuyen.ket_thuc_du_kien))
            > tu,
            Chuyen.id != (bo or 0),
            vi_tri.con_tren_chuyen() if cot.key == "phu_xe_id" else true(),
        )
    ).all()
    b = vi_tri.bai(db)
    phut_bai = b.phut_den_kho if b else 0
    phut_kho: dict[int, dict[int, int]] = {}
    ket_qua: dict[int, list[LichChuyen]] = {i: [] for i in ids}
    for c in ds:
        if c.tuyen_id is None:  # chuyến điều xe (BR-77)
            phut = c.phut_du_kien or 0
        else:
            pk = phut_kho.setdefault(c.tuyen_id, _phut_kho(db, c.tuyen_id))
            phut = pk.get(c.nut_cuoi_id, max(pk.values(), default=0)) - pk.get(c.nut_dau_id, 0)
        phut += phut_bai if vi_tri.cong_duong_bai(c) else 0
        xong = vi_tri.hoan_thanh(c)
        if c.ket_thuc_thuc_te is not None:
            het = c.ket_thuc_thuc_te + timedelta(minutes=k.cfg27 if cho_xe else k.cfg05)
        else:
            het = xong + timedelta(minutes=k.cfg27) if cho_xe else c.ket_thuc_du_kien
        doan = () if cho_xe else tuple(_doan_lai(db, c, phut, phut_bai))
        ket_qua[getattr(c, cot.key)].append(LichChuyen(c.ma_chuyen, vi_tri.bat_dau(c, phut_bai), het, phut, xong, doan))
    return ket_qua


def _diem_ke_hoach(db: Session, c: Chuyen) -> list:
    """Lịch trình kế hoạch theo đơn đang ghép (chuyến điều xe, chưa có đơn: rỗng)."""
    if c.tuyen_id is None:
        return []
    dg = don_dang_ghep(db, c.id)
    if not dg:
        return []
    nc = ngu_canh(db, c)
    # Đơn đã dỡ ở kho ngoài tuyến (BR-68, 69) không còn điểm dừng trên tuyến
    return lich_trinh(c.khoi_hanh_du_kien, nc.thu_tu, nc.phut, tren_tuyen(dg, nc.thu_tu), nc.ts)


def _doan_lai(db: Session, c: Chuyen, phut: int, phut_bai: int) -> list[Doan]:
    """Mục 2.1, BR-18, 83: đoạn lái theo lịch trình; đã chạy thì dời theo giờ bắt đầu thật, đã xong thì rải phần dư."""
    diem = _diem_ke_hoach(db, c)
    bd = c.khoi_hanh_du_kien - timedelta(minutes=phut_bai if vi_tri.cong_duong_bai(c) else 0)
    ke_hoach = doan_lai_ke_hoach(bd, c.khoi_hanh_du_kien, diem, phut)
    sua = Fraction(c.phut_lai_sua) if c.phut_lai_sua is not None else None  # BR-83: Điều phối đã sửa
    return doan_lai_thuc(ke_hoach, bd, c.khoi_hanh_thuc_te, c.ket_thuc_thuc_te, phut, phut_dung(diem), sua)


def phut_lai_cua(db: Session, c: Chuyen) -> tuple[int, Fraction]:
    """(giờ lái dự kiến, giờ lái dùng để xét – thật / đã sửa nếu đã xong) của một chuyến, phút (BR-83)."""
    k = _khung_chuyen(db, c)
    doan = _doan_lai(db, c, k.phut_lai, k.phut_bai)
    return k.phut_lai, sum((d.phut for d in doan), Fraction(0))


# ---------- D4 PR B: nhận / nghỉ sau chuyến (BR-85), gợi ý tài xế cũ (BR-86) ----------


def chuyen_xong_cuoi(db: Session, tai_xe_id: int, truoc: datetime) -> Chuyen | None:
    """Chuyến đã xong gần nhất của tài xế (kết thúc thật trước `truoc`)."""
    return db.scalar(
        select(Chuyen)
        .where(
            Chuyen.tai_xe_id == tai_xe_id,
            Chuyen.trang_thai.in_(("HOAN_THANH", "DA_QUYET_TOAN")),
            Chuyen.ket_thuc_thuc_te <= truoc,
        )
        .order_by(Chuyen.ket_thuc_thuc_te.desc(), Chuyen.id.desc())
        .limit(1)
    )


def het_gio_lai(db: Session, c: Chuyen) -> bool:
    """BR-85 "hết giờ lái thì không hỏi": 24 giờ tính tới lúc xong chuyến đã lái đủ CFG-07 giờ (BR-18)."""
    xong = c.ket_thuc_thuc_te
    b = vi_tri.bai(db)
    phut_bai = b.phut_den_kho if b else 0
    tong = Fraction(0)
    for t in db.scalars(
        select(Chuyen).where(
            Chuyen.tai_xe_id == c.tai_xe_id,
            Chuyen.trang_thai != "HUY",
            Chuyen.khoi_hanh_du_kien < xong,
            Chuyen.khoi_hanh_du_kien > xong - 2 * NGAY,
        )
    ):
        k = _khung_chuyen(db, t)
        tong += sum((d.trong(xong - NGAY, xong) for d in _doan_lai(db, t, k.phut_lai, phut_bai)), Fraction(0))
    return tong >= _gio_nguoi(db).lai_24 * 60


def trang_thai_nhan(db: Session, tai_xe_id: int, luc_xet: datetime | None = None) -> tuple[str, Chuyen | None]:
    """BR-85: trạng thái tài xế lúc `luc_xet` (mặc định bây giờ): đang chạy, sẵn sàng, nghỉ, chờ trả lời."""
    now = bay_gio()
    luc_xet = luc_xet or now
    if luc_xet <= now and db.scalar(
        select(Chuyen.id).where(Chuyen.tai_xe_id == tai_xe_id, Chuyen.trang_thai == "DANG_CHAY").limit(1)
    ):
        return "DANG_CHAY", None
    c = chuyen_xong_cuoi(db, tai_xe_id, now)
    if c is None:
        return SAN_SANG, None
    tx = db.get(TaiXe, tai_xe_id)
    han, nghi = int(cau_hinh.lay(db, "CFG-20")), int(cau_hinh.lay(db, "CFG-32"))
    st = trang_thai_sau_chuyen(
        c.ket_thuc_thuc_te, c.tiep_tuc, tx.san_sang_luc, het_gio_lai(db, c), now, luc_xet, han, nghi
    )
    return st, c


def _ly_do_nghi(db: Session, ten: str, tai_xe_id: int, luc: datetime) -> list[dict]:
    """BR-87 "không nghỉ": người đang nghỉ lúc chuyến bắt đầu không xếp được (kể cả xếp bắt buộc)."""
    st, c = trang_thai_nhan(db, tai_xe_id, luc)
    if st != NGHI:
        return []
    het = c.ket_thuc_thuc_te + timedelta(hours=int(cau_hinh.lay(db, "CFG-32")))
    return [
        {
            "ma": "BR-87",
            "thong_diep": f"Tài xế {ten} đang nghỉ sau chuyến {c.ma_chuyen}; hết nghỉ lúc "
            f"{het.astimezone(GIO_VN).strftime('%H:%M %d/%m')} hoặc khi bấm Sẵn sàng",
        }
    ]


def _xet_xe(db: Session, k: KhungChuyen, ds: list[Xe], bo: int | None = None) -> dict[int, list[dict]]:
    lich = _lich(db, Chuyen.xe_id, [x.id for x in ds], k, bo, cho_xe=True)
    return {
        x.id: xet_xe(XeXet(x.bien_so, x.trang_thai, x.han_dang_kiem, x.han_bao_hiem), k.ngay_ket_thuc)
        + xet_trung_lich("BR-16", f"Xe {x.bien_so}", k.bat_dau, k.ket_thuc_xe, lich[x.id])
        for x in ds
    }


def _xet_tai_xe(
    db: Session,
    k: KhungChuyen,
    ds: list[tuple[TaiXe, str]],
    ktt_xe: int | None,
    bo: int | None = None,
    gio: dict[int, tuple[list[dict], int]] | None = None,
) -> dict[int, list[dict]]:
    """Trả vi phạm từng tài xế. `gio`: nếu đưa vào thì nhận thêm (cảnh báo giờ làm việc BR-19, 111, phút lái còn)."""
    lich = _lich(db, Chuyen.tai_xe_id, [tx.id for tx, _ in ds], k, bo)
    doan, ca = k.cac_doan(), k.ca
    vp = {}
    for tx, ten in ds:
        loi, canh_bao, con = xet_gio_lai(f"Tài xế {ten}", doan, ca, lich[tx.id], k.gio)
        vp[tx.id] = (
            xet_tai_xe(TaiXeXet(ten, tx.trang_thai, tx.hang_gplx, tx.han_gplx), k.ngay_ket_thuc, ktt_xe)
            + xet_trung_lich("BR-17", f"Tài xế {ten}", k.bat_dau, k.ket_thuc, lich[tx.id])
            + loi
            + _ly_do_nghi(db, ten, tx.id, k.bat_dau)
        )
        if gio is not None:
            gio[tx.id] = (canh_bao, con)
    return vp


def xe_kha_dung(db: Session, tuyen_id: int, khoi_hanh: datetime) -> list[dict]:
    return _ds_xe(db, _khung(db, tuyen_id, khoi_hanh))


def _ds_xe(
    db: Session, k: KhungChuyen, bo: int | None = None, don: list[DonGhep] = (), thu_tu: dict[int, int] | None = None
) -> list[dict]:
    ds = list(db.scalars(select(Xe).order_by(Xe.bien_so)))
    vp = _xet_xe(db, k, ds, bo)
    for x in ds:  # chuyến đã có đơn: xe mới phải chở đủ hàng (BR-01, 02 theo BR-67)
        vp[x.id] += xet_tai(list(don), thu_tu or {}, x.tai_trong_kg, x.the_tich_m3)
        # BR-74: chuyến mới lấy kho đầu theo nơi xe đứng; chuyến đã lập giữ kho đầu của nó
        kx, loi = _khung_theo_vi_tri(db, k, x) if _chua_co_dau(k) else (k, [])
        vp[x.id] += loi or _xet_noi(db, kx, x, None, bo=bo)
    ket_qua = [
        {
            **{c: getattr(x, c) for c in ("id", "bien_so", "tai_trong_kg", "the_tich_m3", "ktt_toan_bo_kg")},
            "vi_tri": _noi_luc(db, "XE", x.id, k, bo),
            "kha_dung": not vp[x.id],
            "ly_do": vp[x.id],
        }
        for x in ds
    ]
    return sorted(ket_qua, key=lambda x: not x["kha_dung"])  # khả dụng trước, giữ thứ tự biển số


def tai_xe_kha_dung(db: Session, tuyen_id: int, khoi_hanh: datetime, xe_id: int | None) -> list[dict]:
    return _ds_tai_xe(db, _khung(db, tuyen_id, khoi_hanh), xe_id)


def _ds_tai_xe(db: Session, k: KhungChuyen, xe_id: int | None, bo: int | None = None) -> list[dict]:
    ktt, kx = None, k
    if xe_id is not None:  # có xe thì lọc thêm BR-14 (quyết định UC-11 số 6)
        xe = db.get(Xe, xe_id)
        if xe is None:
            raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy xe", 404)
        ktt = xe.ktt_toan_bo_kg
        if _chua_co_dau(k):  # kho đầu theo nơi xe đứng (BR-74) rồi xét người có ở đó không (BR-75)
            kx, _ = _khung_theo_vi_tri(db, k, xe)
    ds = list(db.execute(select(TaiXe, NguoiDung.ho_ten).join(NguoiDung).order_by(NguoiDung.ho_ten)).all())
    gio: dict[int, tuple[list[dict], int]] = {}
    vp = _xet_tai_xe(db, k, ds, ktt, bo, gio)
    quen = _quen_tuyen(db, k, [tx.id for tx, _ in ds])
    for tx, ten in ds:
        vp[tx.id] += _xet_noi(db, kx, None, tx, ten, bo)
    ket_qua = []
    for tx, ten in ds:
        canh_bao = list(gio[tx.id][0])
        if not quen[tx.id]:
            canh_bao.insert(0, {"ma": "BR-110", "thong_diep": f"Tài xế {ten} chưa quen tuyến {k.tuyen.ma}"})
        # BR-86: tài xế cũ vừa xong ở đúng kho đầu, trả lời "chạy tiếp" và đạt điều kiện → gợi ý sẵn
        st, cuoi = trang_thai_nhan(db, tx.id, kx.bat_dau)
        goi_y = (
            not vp[tx.id]
            and st == SAN_SANG
            and cuoi is not None
            and cuoi.tiep_tuc == CHAY_TIEP
            and cuoi.nut_cuoi_id == kx.nut_dau
        )
        ket_qua.append(
            {
                "id": tx.id,
                "ho_ten": ten,
                "trang_thai_nhan": st,
                "goi_y": goi_y,
                "som_nhat": cuoi.ket_thuc_thuc_te + timedelta(minutes=k.cfg05) if goi_y else None,
                "hang_gplx": tx.hang_gplx,
                "han_gplx": tx.han_gplx,
                "vi_tri": _noi_luc(db, "TAI_XE", tx.id, k, bo),
                "kha_dung": not vp[tx.id],
                "ly_do": vp[tx.id],
                "canh_bao": canh_bao,
                "quen_tuyen": quen[tx.id],
                "phut_lai_con": gio[tx.id][1],
            }
        )
    # BR-110: khả dụng → (BR-86 gợi ý tài xế cũ) → quen tuyến → còn nhiều giờ lái → tên (ds đã theo tên)
    return sorted(ket_qua, key=lambda x: (not x["kha_dung"], not x["goi_y"], not x["quen_tuyen"], -x["phut_lai_con"]))


def _quen_tuyen(db: Session, k: KhungChuyen, ids: list[int]) -> dict[int, bool]:
    """Mục 2 "quen tuyến": đã hoàn thành ≥ 1 chuyến trên tuyến này hoặc tuyến về của nó, ngày hoàn thành (ngày lịch giờ
    Việt Nam) cách ngày khởi hành chuyến mới ≤ CFG-30 ngày. Chuyến điều xe (không tuyến): không xét."""
    if k.tuyen is None:
        return {i: True for i in ids}
    ngay = k.khoi_hanh.astimezone(GIO_VN).date() - timedelta(days=int(cau_hinh.lay(db, "CFG-30")))
    tu = datetime.combine(ngay, time(), GIO_VN)
    tuyen = [t for t in (k.tuyen.id, k.tuyen.tuyen_ve_id) if t is not None]
    co = set(
        db.scalars(
            select(Chuyen.tai_xe_id).where(
                Chuyen.tai_xe_id.in_(ids),
                Chuyen.tuyen_id.in_(tuyen),
                Chuyen.trang_thai.in_(("HOAN_THANH", "DA_QUYET_TOAN")),
                Chuyen.ket_thuc_thuc_te >= tu,
                Chuyen.ket_thuc_thuc_te < k.khoi_hanh,
            )
        )
    )
    return {i: i in co for i in ids}


def xet_hang_tren_xe(db: Session, xe: Xe) -> list[dict]:
    """BR-68, 69: xe còn hàng "trên xe (sự cố)" thì phải dỡ ở kho trước, chỉ chạy chuyến điều xe về kho."""
    ma = db.scalar(select(DonHang.ma_don).where(DonHang.xe_giu_id == xe.id).limit(1))
    if ma is None:
        return []
    return [{"ma": "BR-68", "thong_diep": f"Xe {xe.bien_so} còn hàng đơn {ma} sau sự cố, dỡ ở kho trước"}]


def _khung_theo_vi_tri(db: Session, k: KhungChuyen, xe: Xe) -> tuple[KhungChuyen, list[dict]]:
    """BR-74: kho đầu = nơi xe đứng lúc khởi hành (không bắt buộc là kho đầu tuyến); ở bãi thì đi từ bãi tới kho
    gắn bãi. Kho cuối tạm là kho cuối tuyến tới khi ghép đơn hoặc chốt (BR-23). Trả khung mới và vi phạm."""
    phut_kho = _phut_kho(db, k.tuyen.id)
    cuoi = max(phut_kho, key=phut_kho.get)
    v = vi_tri.vi_tri(db, "XE", xe.id, k.khoi_hanh)
    tu_bai, dau = False, v.nut_id
    if v.loai == vi_tri.BAI:
        b = vi_tri.bai(db)
        tu_bai, dau = True, (b.nut_id if b else None)
    if dau not in phut_kho or dau == cuoi:
        noi = vi_tri.ten_noi(db, v)
        return k, [{"ma": "BR-74", "thong_diep": f"Xe {xe.bien_so} đang ở {noi}, tuyến {k.tuyen.ma} không đi từ đó"}]
    return _khung(db, k.tuyen.id, k.khoi_hanh, dau, cuoi, tu_bai), []


def _dau_cuoi(k: KhungChuyen, c: Chuyen | None = None) -> tuple[vi_tri.Diem, vi_tri.Diem]:
    dau = vi_tri.Diem(None, True) if k.tu_bai else vi_tri.Diem(k.nut_dau)
    cuoi = vi_tri.Diem(None, True) if (c is not None and c.den_bai) else vi_tri.Diem(k.nut_cuoi)
    return dau, cuoi


def _chua_co_dau(k: KhungChuyen) -> bool:
    return k.nut_dau is None and not k.tu_bai


def _noi_luc(db: Session, doi_tuong: str, id_: int, k: KhungChuyen, bo: int | None) -> str:
    """Nơi xe / người đứng lúc chuyến rời đi, hiện cạnh tên trong ô chọn (D1-AC14)."""
    return vi_tri.ten_noi(db, vi_tri.vi_tri(db, doi_tuong, id_, k.bat_dau, bo))


def _xet_noi(db: Session, k: KhungChuyen, xe: Xe | None, tx: TaiXe | None, ten: str = "", bo: int | None = None):
    """BR-74 (xe), BR-75 (tài xế): đứng đúng kho đầu lúc rời đi, và khớp chuyến kế tiếp (kiểm hai phía)."""
    if k.nut_dau is None and not k.tu_bai:
        return []
    dau, cuoi = _dau_cuoi(k)
    vp = []
    if xe is not None:
        vp += vi_tri.xet_noi_chuyen(db, "BR-74", "XE", xe.id, f"Xe {xe.bien_so}", k.bat_dau, dau, cuoi, bo)
    if tx is not None:
        dau_nguoi = replace(dau, kho_gan_bai=vi_tri.kho_gan_bai(db)) if k.tu_bai else dau
        vp += vi_tri.xet_noi_chuyen(db, "BR-75", "TAI_XE", tx.id, f"Tài xế {ten}", k.bat_dau, dau_nguoi, cuoi, bo)
    return vp


def xet_bat_dau(db: Session, c: Chuyen, xe: Xe, tx: TaiXe, ten: str, luc: datetime) -> list[dict]:
    """Lúc tài xế bấm bắt đầu (BR-26): xe và người đang đứng ở kho đầu (BR-74, 75), và đã qua khoảng cách sau chuyến
    trước tính theo giờ hoàn thành **thật** – xe CFG-27, người CFG-05 (BR-76), kể cả chuyến kết thúc do sự cố."""
    k = _khung_chuyen(db, c)
    dau, cuoi = _dau_cuoi(k, c)
    vp = vi_tri.xet_noi_chuyen(db, "BR-74", "XE", xe.id, f"Xe {xe.bien_so}", luc, dau, cuoi, c.id, kiem_sau=False)
    vp += vi_tri.xet_noi_chuyen(db, "BR-75", "TAI_XE", tx.id, f"Tài xế {ten}", luc, dau, cuoi, c.id, kiem_sau=False)
    b = vi_tri.bai(db)
    phut_bai = b.phut_den_kho if b else 0
    for ma, doi_tuong, id_, ai, phut in (
        ("BR-16", "XE", xe.id, f"Xe {xe.bien_so}", k.cfg27),
        ("BR-17", "TAI_XE", tx.id, f"Tài xế {ten}", k.cfg05),
    ):
        for t in vi_tri.chuyen_cua(db, doi_tuong, id_, c.id):
            if vi_tri.bat_dau(t, phut_bai) >= luc or t.trang_thai == "DANG_CHAY":
                continue  # chuyến sau, hoặc đang chạy (đã chặn riêng ở BR-26)
            duoc = vi_tri.hoan_thanh(t) + timedelta(minutes=phut)
            if luc < duoc:
                gio = duoc.astimezone(GIO_VN).strftime("%H:%M %d/%m")
                vp.append({"ma": ma, "thong_diep": f"{ai} xong chuyến {t.ma_chuyen}, chạy tiếp được từ {gio}"})
    # BR-84: đợt làm việc tính với giờ bắt đầu thật (chuyến trước trễ có thể làm đợt quá dài, khi đó đổi người)
    kc = _khung_cua(db, c)
    lech = luc - kc.bat_dau
    kb = replace(
        kc,
        khoi_hanh=kc.khoi_hanh + lech,
        ket_thuc=kc.ket_thuc + lech,
        doan=tuple(Doan(d.dau + lech, d.cuoi + lech, d.phut) for d in kc.cac_doan()),
    )
    vp += [v for v in _xet_tai_xe(db, kb, [(tx, ten)], None, c.id)[tx.id] if v["ma"] == "BR-84"]
    return vp


def dut_chuoi(db: Session, c: Chuyen) -> list[dict]:
    """BR-78: chuyến chưa chạy mà xe hoặc tài xế không còn ở đúng kho đầu, hoặc lệch chuyến kế tiếp."""
    tx = db.get(TaiXe, c.tai_xe_id)
    return _xet_noi(db, _khung_chuyen(db, c), db.get(Xe, c.xe_id), tx, db.get(NguoiDung, tx.nguoi_dung_id).ho_ten, c.id)


def tao(db: Session, vao: ChuyenVao, nguoi: NguoiDung) -> int:
    k = _khung(db, vao.tuyen_id, vao.khoi_hanh_du_kien)
    if k.tuyen.trang_thai != "HOAT_DONG":
        raise LoiNghiepVu("TUYEN_NGUNG", f"Tuyến {k.tuyen.ma} đã ngừng, không lập chuyến được")
    if k.khoi_hanh <= bay_gio():
        raise LoiNghiepVu("KHOI_HANH_DA_QUA", "Giờ khởi hành đã qua, không lập chuyến được")
    # Khóa dòng xe rồi tài xế (thứ tự cố định): người lập sau phải đợi, rồi thấy chuyến vừa lập (BR-16, 17)
    xe = db.get(Xe, vao.xe_id, with_for_update=True)
    if xe is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy xe", 404)
    tx = db.get(TaiXe, vao.tai_xe_id, with_for_update=True)
    if tx is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tài xế", 404)
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten

    k, vp_vi_tri = _khung_theo_vi_tri(db, k, xe)
    vp = _xet_xe(db, k, [xe])[xe.id] + _xet_tai_xe(db, k, [(tx, ten)], xe.ktt_toan_bo_kg)[tx.id]
    vp += vp_vi_tri or _xet_noi(db, k, xe, tx, ten)  # vị trí báo sau nhóm B (mã lỗi đầu giữ như 0.5)
    vp += xet_hang_tren_xe(db, xe)
    if vp:
        # Báo mọi vi phạm một lần, mã là BR đầu tiên (quyết định UC-11 số 4)
        raise LoiNghiepVu(vp[0]["ma"], "Không lập được chuyến", chi_tiet=vp)

    # Mã CH-yyMMdd-NN theo ngày khởi hành; khóa theo ngày để hai người lập cùng lúc không trùng số
    ngay = k.khoi_hanh.astimezone(GIO_VN).strftime("%y%m%d")
    db.execute(select(func.pg_advisory_xact_lock(int(ngay))))
    so = db.scalar(select(func.count()).where(Chuyen.ma_chuyen.startswith(f"CH-{ngay}-")))
    chuyen = Chuyen(
        ma_chuyen=f"CH-{ngay}-{so + 1:02d}",
        tuyen_id=k.tuyen.id,
        xe_id=xe.id,
        tai_xe_id=tx.id,
        khoi_hanh_du_kien=k.khoi_hanh,
        ket_thuc_du_kien=k.ket_thuc,
        hoan_thanh_du_kien=k.hoan_thanh,
        nut_dau_id=k.nut_dau,
        nut_cuoi_id=k.nut_cuoi,
        tu_bai=k.tu_bai,
        dieu_phoi_id=nguoi.id,
    )
    db.add(chuyen)
    db.flush()
    db.add(LichSuTrangThai(doi_tuong="CHUYEN", doi_tuong_id=chuyen.id, tu=None, sang="LAP", nguoi=nguoi.id))
    db.commit()
    return chuyen.id


_CHON = (Chuyen, Tuyen.ma, Tuyen.ten, Xe.bien_so, NguoiDung.ho_ten)
MA_DIEU_XE = "ĐIỀU XE"


def truy_van_chuyen():
    # outerjoin: chuyến điều xe không có tuyến (BR-77)
    return (
        select(*_CHON)
        .outerjoin(Tuyen, Tuyen.id == Chuyen.tuyen_id)
        .join(Xe, Xe.id == Chuyen.xe_id)
        .join(TaiXe, TaiXe.id == Chuyen.tai_xe_id)
        .join(NguoiDung, NguoiDung.id == TaiXe.nguoi_dung_id)
    )


def ra_chuyen(dong) -> dict:
    c, ma_tuyen, ten_tuyen, bien_so, ten_tai_xe = dong
    if c.tuyen_id is None:
        ma_tuyen, ten_tuyen = MA_DIEU_XE, "Chuyến điều xe (rỗng)"
    return {
        **{
            k: getattr(c, k)
            for k in (
                "id",
                "ma_chuyen",
                "tuyen_id",
                "xe_id",
                "tai_xe_id",
                "khoi_hanh_du_kien",
                "ket_thuc_du_kien",
                "trang_thai",
            )
        },
        "ma_tuyen": ma_tuyen,
        "ten_tuyen": ten_tuyen,
        "bien_so": bien_so,
        "ten_tai_xe": ten_tai_xe,
    }


def lay(db: Session, chuyen_id: int) -> dict:
    dong = db.execute(truy_van_chuyen().where(Chuyen.id == chuyen_id)).first()
    if dong is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    return ra_chuyen(dong)


def danh_sach(
    db: Session,
    pt: PhanTrang,
    trang_thai: str | None,
    ngay: date | None,
    tuyen_id: int | None,
    tu_khoa: str | None = None,
) -> tuple[list[dict], int]:
    loc = truy_van_chuyen()
    if trang_thai:
        loc = loc.where(Chuyen.trang_thai == trang_thai)
    if ngay:  # ngày khởi hành theo giờ Việt Nam
        dau = datetime.combine(ngay, time(), GIO_VN)
        loc = loc.where(Chuyen.khoi_hanh_du_kien >= dau, Chuyen.khoi_hanh_du_kien < dau + timedelta(days=1))
    if tuyen_id:
        loc = loc.where(Chuyen.tuyen_id == tuyen_id)
    # UC-32-AC15: mã chuyến, biển số, tên tài xế; NFC để "Bình" gõ kiểu tổ hợp (Unikey, macOS) vẫn khớp
    if tu_khoa and (tu_khoa := unicodedata.normalize("NFC", tu_khoa).strip()):
        loc = loc.where(
            or_(
                Chuyen.ma_chuyen.icontains(tu_khoa, autoescape=True),
                Xe.bien_so.icontains(tu_khoa, autoescape=True),
                NguoiDung.ho_ten.icontains(tu_khoa, autoescape=True),
            )
        )
    tong = db.scalar(select(func.count()).select_from(loc.subquery()))
    dong = db.execute(
        loc.order_by(Chuyen.khoi_hanh_du_kien.desc(), Chuyen.id.desc()).offset(pt.bo_qua).limit(pt.so_dong)
    )
    return [ra_chuyen(d) for d in dong], tong


# ---------- UC-13: ghép / gỡ đơn, chi tiết chuyến ----------


@dataclass
class NguCanh:
    """Những gì cần để tính lịch trình một chuyến: nút tuyến, xe, CFG."""

    chuyen: Chuyen
    tuyen: Tuyen
    xe: Xe
    thu_tu: dict[int, int]
    phut: dict[int, int]
    ten_nut: dict[int, str]
    ts: ThamSoDung
    cfg05: int

    @property
    def phut_tuyen(self) -> int:
        return max(self.phut.values(), default=0)

    @property
    def ten_kho(self) -> dict[int, str]:
        return {n: f"kho {t}" for n, t in self.ten_nut.items()}


def tham_so_dung(db: Session) -> ThamSoDung:
    """CFG-08, 11, 18 và mốc lái liên tục (phần cuối CFG-07, giờ) cho lịch trình (mục 2.1, BR-20, 63)."""
    lien_tuc = int(cau_hinh.lay(db, "CFG-07").split("/")[-1]) * 60
    so = [int(cau_hinh.lay(db, m)) for m in ("CFG-08", "CFG-11", "CFG-18")]
    return ThamSoDung(*so, lien_tuc=lien_tuc)


def ngu_canh(db: Session, chuyen: Chuyen, xe: Xe | None = None) -> NguCanh:
    nut = db.execute(
        select(TuyenNut.nut_id, TuyenNut.thu_tu, TuyenNut.phut_tu_diem_dau, Nut.ten)
        .join(Nut, Nut.id == TuyenNut.nut_id)
        .where(TuyenNut.tuyen_id == chuyen.tuyen_id)
    ).all()
    if chuyen.tuyen_id is None:  # chuyến điều xe: không lịch trình, không đơn (BR-77)
        ten = {n.id: n.ten for n in db.scalars(select(Nut).where(Nut.id.in_([chuyen.nut_dau_id, chuyen.nut_cuoi_id])))}
        return NguCanh(chuyen, None, xe or db.get(Xe, chuyen.xe_id), {}, {}, ten, tham_so_dung(db), 0)
    # 0.6: chuyến chạy từ kho đầu (vị trí xe, BR-74) → ETA tính từ kho đó; kho trước kho đầu không thuộc chuyến
    goc = {n: (t, p) for n, t, p, _ in nut}
    t0, p0 = goc.get(chuyen.nut_dau_id, (min((t for t, _ in goc.values()), default=0), 0))
    nut = [x for x in nut if x[1] >= t0]
    return NguCanh(
        chuyen,
        db.get(Tuyen, chuyen.tuyen_id),
        xe or db.get(Xe, chuyen.xe_id),
        {n: t for n, t, _, _ in nut},
        {n: p - p0 for n, _, p, _ in nut},
        {n: ten for n, _, _, ten in nut},
        tham_so_dung(db),
        int(cau_hinh.lay(db, "CFG-05")),
    )


def dat_ket_thuc(c: Chuyen, ket_thuc: datetime, cfg05: int) -> None:
    """Kết thúc dự kiến (người chạy tiếp được, BR-64) và hoàn thành dự kiến (xe cộng CFG-27, BR-76) đi cùng nhau."""
    c.ket_thuc_du_kien = ket_thuc
    c.hoan_thanh_du_kien = ket_thuc - timedelta(minutes=cfg05)


def ghep_moi(c: Chuyen, d: DonHang) -> Ghep:
    """Bản ghi ghép, chép kho lấy (kho giữ nếu ghép lại, BR-69) và kho giao của đơn lúc ghép (review #138)."""
    return Ghep(chuyen_id=c.id, don_hang_id=d.id, nut_lay_id=d.nut_giu_id or d.nut_lay_id, nut_giao_id=d.nut_giao_id)


def chang_da_dong(db: Session, chuyen_id: int) -> dict[int, tuple[int, int]]:
    """Kho lấy, giao của các ghép đã đóng của chuyến (hết hiệu lực, có kết quả): đơn sau đó có thể đổi kho giữ
    (BR-88) hoặc đổi chiều (BR-90), lịch trình chuyến này vẫn như lúc chở (review #138). Đơn còn ghép hiệu lực
    trong chuyến thì theo ghép đó."""
    dong = db.execute(
        select(Ghep.don_hang_id, Ghep.hieu_luc, Ghep.nut_lay_id, Ghep.nut_giao_id).where(
            Ghep.chuyen_id == chuyen_id, or_(Ghep.hieu_luc, Ghep.ket_qua.is_not(None))
        )
    ).all()
    song = {i for i, hl, *_ in dong if hl}
    return {i: (lay, giao) for i, hl, lay, giao in dong if not hl and i not in song and lay and giao}


def chieu_ve(d: DonHang, ghep_nut_giao: int | None) -> bool:
    """D6 BR-90: lần ghép này chở đơn trả về kho gửi. Lần chở đi rồi giao không được thì không (review #138: cờ
    `chieu_tra` là của đơn hiện tại, chuyến đi đã chở đơn vẫn có doanh thu dự kiến của nó)."""
    return d.chieu_tra and (ghep_nut_giao or d.nut_giao_id) == d.nut_lay_id


def don_ghep(d: DonHang, chang: dict[int, tuple[int, int]] | None = None) -> DonGhep:
    # Đơn ghép lại sau khi đã lấy hàng: xe nhận hàng ở kho đang giữ (BR-69); ghép đã đóng: kho lúc ghép
    lay, giao = (chang or {}).get(d.id) or (d.nut_giu_id or d.nut_lay_id, d.nut_giao_id)
    return DonGhep(d.id, d.ma_don, d.kg, d.m3, lay, giao, d.han_giao)


def _dong_don_cua_chuyen(db: Session, chuyen_id: int) -> list:
    """Đơn của chuyến, dạng dòng của `truy_van_don` (có tên khách, tỉnh): ghép còn hiệu lực, hoặc đã có kết quả
    (đơn thất bại của chuyến đã kết thúc hết hiệu lực theo BR-36 nhưng vẫn thuộc chuyến – UC-32 quyết định 4)."""
    return db.execute(
        truy_van_don()
        .add_columns(Ghep.hieu_luc, Ghep.ket_qua, Ghep.nut_lay_id, Ghep.nut_giao_id)  # cuối dòng, xem _ra_don_cua
        .join(Ghep, Ghep.don_hang_id == DonHang.id)
        .where(Ghep.chuyen_id == chuyen_id, or_(Ghep.hieu_luc, Ghep.ket_qua.is_not(None)))
        .order_by(DonHang.id)
    ).all()


def _ra_don_cua(dong, ten_nut: dict[int, str]) -> dict:
    """Đơn trong chi tiết chuyến, theo lần ghép của chuyến này (review #138): `chieu_tra` chỉ ở lần chở về; ghép đã
    đóng hiện kho lấy, giao và kết quả lúc chở, không theo đơn hiện tại (đơn có thể đã đổi kho giữ, đổi chiều)."""
    d, *_, hieu_luc, ket_qua, g_lay, g_giao = dong
    ra = ra_don(dong) | {"chieu_tra": chieu_ve(d, g_giao)}
    if not hieu_luc and ket_qua and g_lay and g_giao:
        ra |= {"ten_kho_lay": ten_nut[g_lay], "ten_kho_giao": ten_nut[g_giao], "trang_thai": ket_qua}
    return ra


def chi_tiet(db: Session, chuyen_id: int) -> dict:
    """Tổng quan + thẻ Hàng (UC-13): tải, thể tích, % đầy, lịch trình BR-63, lãi dự kiến BR-52, đơn đang ghép."""
    goc = lay(db, chuyen_id)
    c = db.get(Chuyen, chuyen_id)
    nc = ngu_canh(db, c)
    dong = _dong_don_cua_chuyen(db, chuyen_id)
    don = [d for d, *_ in dong]
    chang = chang_da_dong(db, chuyen_id)
    dg = tren_tuyen([don_ghep(d, chang) for d in don], nc.thu_tu)
    diem = lich_trinh(c.khoi_hanh_du_kien, nc.thu_tu, nc.phut, dg, nc.ts)
    kg, m3 = tai_lon_nhat(dg, nc.thu_tu)  # tải lớn nhất theo đoạn (BR-01, 02)
    t = nc.tuyen
    # Khi LAP lấy định mức, lương từ tuyến; từ khi chốt lấy số đã chốt (BR-71)
    dinh_muc, luong = dinh_muc_luong(c, t)
    lai = lai_du_kien([cuoc_doanh_thu(d.cuoc_tinh, chieu_ve(d, giao)) for d, *_, giao in dong], dinh_muc, luong)
    ten_nut = dict(
        db.execute(select(Nut.id, Nut.ten).where(Nut.id.in_({x for *_, a, b in dong for x in (a, b)}))).all()
    )
    nut_tuyen = select(Nut.id, Nut.lat, Nut.lng).where(Nut.id.in_(nc.ten_nut))
    toa_do = {n: (lat, lng) for n, lat, lng in db.execute(nut_tuyen)}
    return goc | {
        "tai_trong": {"da_dung_kg": kg, "toi_da_kg": nc.xe.tai_trong_kg},
        "the_tich": {"da_dung_m3": m3, "toi_da_m3": nc.xe.the_tich_m3},
        "ty_le_lap_day": ty_le_lap_day(kg, m3, nc.xe.tai_trong_kg, nc.xe.the_tich_m3),
        "lich_trinh": [
            {
                "thu_tu": i,
                "nut": nc.ten_nut[d.nut],
                "viec": d.viec,
                "don_id": d.don.id,
                "ma_don": d.don.ma_don,
                "eta": d.eta,
                "roi": d.roi,
                "phut_dung": d.phut_dung,
                "lat": toa_do[d.nut][0],  # bản đồ chi tiết chuyến; nút chưa có tọa độ thì None
                "lng": toa_do[d.nut][1],
            }
            for i, d in enumerate(diem, start=1)
        ],
        "lai_du_kien": lai,
        "canh_bao_lai_am": lai < 0,  # chỉ cảnh báo khi ghép; xác nhận ở lúc chốt (quyết định UC-13 số 6)
        "chay_rong": c.chay_rong,
        "cho_bat_dau_ngoai_khung": c.cho_bat_dau_ngoai_khung,  # BR-26: Điều phối đã cho bắt đầu ngoài khung
        # BR-112: đơn chưa ghi kho đã nhận hàng → cảnh báo khi chốt, không chặn
        "chua_ghi_kho_nhan": [d.ma_don for d in don if d.kho_nhan_hang_luc is None and d.trang_thai == "DA_GHEP"]
        if c.trang_thai in ("LAP", "DA_CHOT")
        else [],
        "don": [_ra_don_cua(d, ten_nut) for d in dong],
        "canh_bao_gio": canh_bao_gio(db, c),
        "gio_lai_that": gio_lai_that(db, c),  # BR-83
        "tu_choi": tu_choi_dang_cho(db, c.id),  # BR-87
        "don_cho_chieu_ve": don_cho_chieu_ve(db, c) if c.trang_thai in ("LAP", "DA_CHOT") else None,  # BR-101
        **_phu_xe_ra(db, c, t),
    }


def luong_phu_xe(c: Chuyen, t: Tuyen | None) -> int:
    """BR-106: lương phụ xe – đã chốt thì số đã chốt, đang lập theo tuyến; không có phụ xe thì 0."""
    if c.phu_xe_id is None:
        return 0
    if c.dm_dau_chot is not None:
        return c.luong_phu_xe_chot or 0
    return t.dm_luong_phu_xe if t else 0


def dinh_muc_luong(c: Chuyen, t: Tuyen | None) -> tuple[int, int]:
    """Định mức và lương (tài xế + phụ xe) như lãi dự kiến: đã chốt thì số đã chốt, đang lập theo tuyến (BR-52, 71,
    106)."""
    if c.dm_dau_chot is not None:
        dm, luong = c.dm_dau_chot + c.dm_cau_duong_chot + c.dm_boc_xep_chot, c.luong_tai_xe_chot
    else:
        dm, luong = (t.dm_dau + t.dm_cau_duong + t.dm_boc_xep, t.dm_luong_tai_xe) if t else (0, 0)
    return dm, luong + luong_phu_xe(c, t)


def _phu_xe_ra(db: Session, c: Chuyen, t: Tuyen | None) -> dict:
    from app.modules.chuyen import phu_xe

    px = db.get(PhuXe, c.phu_xe_id) if c.phu_xe_id is not None else None
    return {
        "phu_xe_id": c.phu_xe_id,
        "ten_phu_xe": px.ho_ten if px else None,
        "phu_xe_roi_luc": c.phu_xe_roi_luc,
        "luong_phu_xe": luong_phu_xe(c, t),
        "nhac_phu_xe": phu_xe.nhac(db, c),  # BR-103, 108
    }


def gio_lai_that(db: Session, c: Chuyen) -> dict | None:
    """Giờ lái dự kiến, giờ lái thật đang dùng để xét BR-18 / 84, số đã sửa (chuyến đã xong)."""
    if c.ket_thuc_thuc_te is None or c.khoi_hanh_thuc_te is None:
        return None
    du_kien, tinh = phut_lai_cua(db, c)
    return {"du_kien": du_kien, "tinh": round(float(tinh), 2), "sua": c.phut_lai_sua}


def tu_choi_dang_cho(db: Session, chuyen_id: int) -> dict | None:
    t = db.scalar(select(TuChoiChuyen).where(TuChoiChuyen.chuyen_id == chuyen_id, TuChoiChuyen.ket_qua.is_(None)))
    if t is None:
        return None
    ten = db.scalar(select(NguoiDung.ho_ten).join(TaiXe).where(TaiXe.id == t.tai_xe_id))
    return {"ten_tai_xe": ten, "ly_do": t.ly_do, "qua_dien_thoai": t.qua_dien_thoai, "luc": t.luc}


def don_cho_chieu_ve(db: Session, c: Chuyen) -> int | None:
    """BR-101: lúc chốt chuyến đi, số đơn đang chờ ở kho cuối để chở về theo tuyến về (giao ở kho trên tuyến về)."""
    if c.tuyen_id is None or c.nut_cuoi_id is None:
        return None
    ve = db.scalar(select(Tuyen.tuyen_ve_id).where(Tuyen.id == c.tuyen_id))
    if ve is None:
        return None
    nut_ve = select(TuyenNut.nut_id).where(TuyenNut.tuyen_id == ve, TuyenNut.nut_id != c.nut_cuoi_id)
    return db.scalar(
        select(func.count()).where(
            DonHang.trang_thai == "CHO_GHEP",
            func.coalesce(DonHang.nut_giu_id, DonHang.nut_lay_id) == c.nut_cuoi_id,
            DonHang.nut_giao_id.in_(nut_ve),
        )
    )


def canh_bao_gio(db: Session, c: Chuyen) -> list[dict]:
    """D4: cảnh báo của tài xế chuyến đang lập / đã chốt – chưa quen tuyến (BR-110), giờ làm việc (BR-19, 111)."""
    if c.trang_thai not in ("LAP", "DA_CHOT"):
        return []
    tx = db.get(TaiXe, c.tai_xe_id)
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten
    k = _khung_cua(db, c)
    gio: dict[int, tuple[list[dict], int]] = {}
    _xet_tai_xe(db, k, [(tx, ten)], None, c.id, gio)
    cb = list(gio[tx.id][0])
    if not _quen_tuyen(db, k, [tx.id])[tx.id]:
        cb.insert(0, {"ma": "BR-110", "thong_diep": f"Tài xế {ten} chưa quen tuyến {k.tuyen.ma}"})
    return cb


_TEN_TRANG_THAI = {"LAP": "Đang lập", "DA_CHOT": "Đã chốt"}


def _khoa_chuyen(db: Session, chuyen_id: int, can: str = "LAP", viec: str = "thay đổi") -> tuple[Chuyen, Xe, TaiXe]:
    """Khóa chuyến rồi xe, tài xế (cùng thứ tự với lập chuyến) để hai thao tác trên một chuyến chạy lần lượt."""
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.trang_thai != can:
        raise LoiNghiepVu(
            "BR-09", f"Chuyến {c.ma_chuyen} không ở trạng thái {_TEN_TRANG_THAI[can]}, không {viec} được", 409
        )
    return c, db.get(Xe, c.xe_id, with_for_update=True), db.get(TaiXe, c.tai_xe_id, with_for_update=True)


def _doi_trang_thai(db: Session, don: list[DonHang], sang: str, nguoi: NguoiDung, ly_do: str | None = None) -> None:
    for d in don:
        db.add(
            LichSuTrangThai(doi_tuong="DON", doi_tuong_id=d.id, tu=d.trang_thai, sang=sang, ly_do=ly_do, nguoi=nguoi.id)
        )
        d.trang_thai = sang


def ghep(db: Session, chuyen_id: int, don_ids: list[int], nguoi: NguoiDung) -> dict:
    c, xe, tx = _khoa_chuyen(db, chuyen_id)
    ids = set(don_ids)
    moi = list(db.scalars(select(DonHang).where(DonHang.id.in_(ids)).order_by(DonHang.id).with_for_update()))
    if thieu := sorted(ids - {d.id for d in moi}):
        raise LoiNghiepVu("KHONG_TIM_THAY", f"Không tìm thấy đơn {thieu}", 404)
    if sai := [d.ma_don for d in moi if d.trang_thai != "CHO_GHEP"]:
        raise LoiNghiepVu("BR-09", f"Đơn {', '.join(sai)} không ở trạng thái Chờ ghép (có thể vừa được ghép)", 409)

    cu = [d for d, *_ in _dong_don_cua_chuyen(db, c.id)]
    ket_thuc, vp = xet_ca_chuyen(db, c, xe, tx, cu + moi, ids)
    if vp:
        # Không ghép đơn nào trong lô (UC-13 ngoại lệ 3a)
        raise LoiNghiepVu("VI_PHAM_GHEP", "Có đơn vi phạm quy tắc ghép, chưa ghép đơn nào", chi_tiet=vp)

    db.add_all(ghep_moi(c, d) for d in moi)
    _doi_trang_thai(db, moi, "DA_GHEP", nguoi)
    # Lập chuyến khác thấy đúng khoảng chiếm (quyết định UC-13 số 4)
    dat_ket_thuc(c, ket_thuc, int(cau_hinh.lay(db, "CFG-05")))
    try:
        db.commit()
    except IntegrityError:  # lớp chặn cuối: chỉ mục unique một ghép hiệu lực mỗi đơn
        db.rollback()
        raise LoiNghiepVu("BR-07", "Đơn vừa được ghép vào chuyến khác, tải lại danh sách", 409) from None
    return chi_tiet(db, c.id)


def xet_ca_chuyen(
    db: Session, c: Chuyen, xe: Xe, tx: TaiXe, don: list[DonHang], moi: set[int]
) -> tuple[datetime, list[dict]]:
    """Kiểm cả chuyến với danh sách đơn `don` (BR-67): BR-01…06, giấy tờ theo ngày kết thúc mới, trùng lịch theo
    khoảng chiếm mới. Dùng cho ghép (UC-13) và sửa đơn đang ghép (UC-10). Trả (kết thúc dự kiến, vi phạm)."""
    nc = ngu_canh(db, c, xe)
    diem, vp = xet_ghep(
        [don_ghep(d) for d in don],
        moi,
        nc.thu_tu,
        nc.phut,
        c.khoi_hanh_du_kien,
        nc.ts,
        xe.tai_trong_kg,
        xe.the_tich_m3,
        nc.ten_kho,
    )
    ket_thuc = ket_thuc_du_kien(c.khoi_hanh_du_kien, nc.phut_tuyen, diem, nc.cfg05)
    # Kết thúc dự kiến lùi: kiểm lại giấy tờ theo ngày kết thúc mới, trùng lịch theo khoảng chiếm mới (BR-67)
    k = replace(_khung_chuyen(db, c), ket_thuc=ket_thuc)
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten
    vp += [v for v in _xet_xe(db, k, [xe], c.id)[xe.id] if v["ma"] in ("BR-12", "BR-13", "BR-16")]
    vp += [v for v in _xet_tai_xe(db, k, [(tx, ten)], None, c.id)[tx.id] if v["ma"] in ("BR-15", "BR-17")]
    return ket_thuc, vp


def go(db: Session, chuyen_id: int, don_ids: list[int], nguoi: NguoiDung) -> dict:
    c, xe, _ = _khoa_chuyen(db, chuyen_id)
    ids = set(don_ids)
    cu = list(
        db.scalars(
            select(DonHang)
            .join(Ghep, Ghep.don_hang_id == DonHang.id)
            .where(Ghep.chuyen_id == c.id, Ghep.hieu_luc)
            .order_by(DonHang.id)
            .with_for_update(of=DonHang)
        )
    )
    if la := sorted(ids - {d.id for d in cu}):
        raise LoiNghiepVu("DON_KHONG_THUOC_CHUYEN", f"Đơn {la} không đang ghép trong chuyến {c.ma_chuyen}")
    go_da_khoa(db, c, xe, cu, ids, nguoi)
    db.commit()
    return chi_tiet(db, c.id)


def go_da_khoa(
    db: Session,
    c: Chuyen,
    xe: Xe,
    cu: list[DonHang],
    ids: set[int],
    nguoi: NguoiDung,
    ly_do: str | None = None,
    ma_loi: str = "VI_PHAM_GO",
) -> None:
    """Gỡ `ids` khỏi chuyến đã khóa (`cu`: đơn đang ghép đã khóa); chưa commit. Dùng ở gỡ (UC-13), hủy đơn (UC-10)."""
    nc = ngu_canh(db, c, xe)
    # Gỡ làm ETA phía sau sớm lên, có thể rơi trước khung giờ lấy (ghi chú BR-67). Kết thúc chỉ sớm đi
    # nên không cần kiểm lại giấy tờ, trùng lịch.
    diem, vp = xet_ghep(
        [don_ghep(d) for d in cu if d.id not in ids],
        set(),
        nc.thu_tu,
        nc.phut,
        c.khoi_hanh_du_kien,
        nc.ts,
        xe.tai_trong_kg,
        xe.the_tich_m3,
        nc.ten_kho,
    )
    if vp:
        raise LoiNghiepVu(ma_loi, "Gỡ đơn làm đơn khác vi phạm quy tắc, chưa gỡ đơn nào", chi_tiet=vp)

    db.execute(
        update(Ghep).where(Ghep.chuyen_id == c.id, Ghep.don_hang_id.in_(ids), Ghep.hieu_luc).values(hieu_luc=False)
    )
    _doi_trang_thai(db, [d for d in cu if d.id in ids], "CHO_GHEP", nguoi, ly_do)
    dat_ket_thuc(c, ket_thuc_du_kien(c.khoi_hanh_du_kien, nc.phut_tuyen, diem, nc.cfg05), nc.cfg05)


def don_phu_hop(db: Session, chuyen_id: int) -> list[dict]:
    """Đơn CHO_GHEP có điểm lấy (hoặc nơi giữ hàng) và điểm giao thuộc tuyến, đúng chiều (BR-03, 04)."""
    c = db.get(Chuyen, chuyen_id)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    nc = ngu_canh(db, c)
    nut_lay = func.coalesce(DonHang.nut_giu_id, DonHang.nut_lay_id)
    dong = db.execute(
        truy_van_don()
        .where(DonHang.trang_thai == "CHO_GHEP", nut_lay.in_(nc.thu_tu), DonHang.nut_giao_id.in_(nc.thu_tu))
        .order_by(DonHang.han_giao, DonHang.id)
        .limit(200)  # shortcut: 200 đơn hạn gần nhất, đủ cho nhà xe nhỏ; nhiều hơn thì thêm ô lọc
    ).all()
    return [ra_don(d) for d in dong if nc.thu_tu[d[0].nut_giu_id or d[0].nut_lay_id] <= nc.thu_tu[d[0].nut_giao_id]]


# ---------- UC-12: đổi xe, tài xế của chuyến LAP ----------


def _khung_cua(db: Session, c: Chuyen) -> KhungChuyen:
    """Khung của chuyến đã có: giữ kết thúc dự kiến đã tính theo đơn đang ghép (BR-64), đoạn lái theo lịch trình kế
    hoạch (mục 2.1, BR-18)."""
    k = replace(_khung_chuyen(db, c), ket_thuc=c.ket_thuc_du_kien)
    diem = _diem_ke_hoach(db, c)
    return replace(k, doan=tuple(doan_lai_ke_hoach(k.bat_dau, k.khoi_hanh, diem, k.phut_lai)))


def don_dang_ghep(db: Session, chuyen_id: int) -> list[DonGhep]:
    chang = chang_da_dong(db, chuyen_id)
    return [don_ghep(d, chang) for d, *_ in _dong_don_cua_chuyen(db, chuyen_id)]


def _chuyen(db: Session, chuyen_id: int) -> Chuyen:
    c = db.get(Chuyen, chuyen_id)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    return c


def xe_kha_dung_chuyen(db: Session, chuyen_id: int) -> list[dict]:
    c = _chuyen(db, chuyen_id)
    return _ds_xe(db, _khung_cua(db, c), c.id, don_dang_ghep(db, c.id), ngu_canh(db, c).thu_tu)


def tai_xe_kha_dung_chuyen(db: Session, chuyen_id: int, xe_id: int | None) -> list[dict]:
    c = _chuyen(db, chuyen_id)
    return _ds_tai_xe(db, _khung_cua(db, c), xe_id or c.xe_id, c.id)


def xet_doi_tai_xe(db: Session, c: Chuyen, tai_xe_id: int) -> list[dict]:
    """BR-87: kiểm tài xế thay giữ nguyên xe: BR-14…18, 84, nghỉ (BR-85) và nơi đứng (BR-75), như đổi tài xế UC-12."""
    tx = db.get(TaiXe, tai_xe_id, with_for_update=True)
    if tx is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tài xế", 404)
    xe = db.get(Xe, c.xe_id)
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten
    k = _khung_cua(db, c)
    return _xet_tai_xe(db, k, [(tx, ten)], xe.ktt_toan_bo_kg, c.id)[tx.id] + _xet_noi(db, k, None, tx, ten, c.id)


def phan_cong(db: Session, chuyen_id: int, xe_id: int, tai_xe_id: int) -> dict:
    """UC-12: đổi xe và/hoặc tài xế khi chuyến LAP; kiểm lại BR-11…19 và tải, thể tích theo đơn đang ghép (BR-67)."""
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.trang_thai != "LAP":
        raise LoiNghiepVu("BR-09", f"Chuyến {c.ma_chuyen} không ở trạng thái Đang lập, không đổi xe/tài xế được", 409)
    # Chỉ khóa xe, tài xế mới theo thứ tự xe → tài xế như lập chuyến (không khóa cái cũ: tránh khóa chéo)
    xe = db.get(Xe, xe_id, with_for_update=True)
    if xe is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy xe", 404)
    tx = db.get(TaiXe, tai_xe_id, with_for_update=True)
    if tx is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tài xế", 404)
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten
    k = _khung_cua(db, c)
    vp = (
        _xet_xe(db, k, [xe], c.id)[xe.id]
        + xet_tai(don_dang_ghep(db, c.id), ngu_canh(db, c, xe).thu_tu, xe.tai_trong_kg, xe.the_tich_m3)
        + _xet_tai_xe(db, k, [(tx, ten)], xe.ktt_toan_bo_kg, c.id)[tx.id]
        + _xet_noi(db, k, xe, tx, ten, c.id)
        + xet_hang_tren_xe(db, xe)
    )
    if vp:
        raise LoiNghiepVu(vp[0]["ma"], "Không đổi được xe/tài xế", chi_tiet=vp)
    c.xe_id, c.tai_xe_id = xe.id, tx.id
    db.commit()
    return chi_tiet(db, c.id)


# ---------- UC-15: chốt / mở chốt ----------


def _doi_trang_thai_chuyen(db: Session, c: Chuyen, sang: str, nguoi: NguoiDung, ly_do: str | None = None) -> None:
    db.add(
        LichSuTrangThai(doi_tuong="CHUYEN", doi_tuong_id=c.id, tu=c.trang_thai, sang=sang, ly_do=ly_do, nguoi=nguoi.id)
    )
    c.trang_thai = sang


def chot(
    db: Session,
    chuyen_id: int,
    xac_nhan_chay_rong: bool,
    xac_nhan_lai_am: bool,
    nguoi: NguoiDung,
    kho_cuoi_id: int | None = None,
) -> dict:
    c, xe, tx = _khoa_chuyen(db, chuyen_id, viec="chốt")
    nc = ngu_canh(db, c, xe)
    ghep_hl = list(db.scalars(select(Ghep).where(Ghep.chuyen_id == c.id, Ghep.hieu_luc)))
    don = list(db.scalars(select(DonHang).where(DonHang.id.in_([g.don_hang_id for g in ghep_hl]))))
    if not don and not xac_nhan_chay_rong:
        raise LoiNghiepVu("BR-23", "Chuyến chưa có đơn nào, cần xác nhận chạy rỗng")
    _chon_kho_cuoi(db, c, nc, don, kho_cuoi_id)

    # Kiểm lại nhóm A cho mọi đơn đang ghép, nhóm B đủ BR-11…19 theo khoảng chiếm hiện tại (BR-23)
    diem, vp = xet_ghep(
        [don_ghep(d) for d in don],
        set(),
        nc.thu_tu,
        nc.phut,
        c.khoi_hanh_du_kien,
        nc.ts,
        xe.tai_trong_kg,
        xe.the_tich_m3,
        nc.ten_kho,
    )
    k = _khung_cua(db, c)
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten
    vp += _xet_xe(db, k, [xe], c.id)[xe.id] + _xet_tai_xe(db, k, [(tx, ten)], xe.ktt_toan_bo_kg, c.id)[tx.id]
    vp += _xet_noi(db, k, xe, tx, ten, c.id)  # đứt chuỗi thì không chốt được (BR-78)
    from app.modules.chuyen import phu_xe  # D5: module phụ xe dùng hàm của service, nhập muộn tránh vòng

    chan_px, nhac_px = phu_xe.xet_khi_chot(db, c, len(don))  # BR-103, 105, 108
    vp += chan_px
    if vp:
        raise LoiNghiepVu("VI_PHAM_CHOT", "Chuyến vi phạm quy tắc, chưa chốt", chi_tiet=vp)

    t = nc.tuyen
    dm = _dinh_muc(db, c, bool(don))
    luong_px = t.dm_luong_phu_xe if c.phu_xe_id is not None else None  # BR-106
    if don:  # chuyến rỗng luôn lãi âm, xác nhận chạy rỗng là đủ (quyết định UC-15 số 2)
        giao = {g.don_hang_id: g.nut_giao_id for g in ghep_hl}
        cuoc = [cuoc_doanh_thu(d.cuoc_tinh, chieu_ve(d, giao[d.id])) for d in don]
        lai = lai_du_kien(cuoc, dm.tong, t.dm_luong_tai_xe + (luong_px or 0))
        if lai < 0 and not xac_nhan_lai_am:
            raise LoiNghiepVu("BR-52", f"Lãi dự kiến âm ({lai:,} đ)".replace(",", ".") + ", cần xác nhận")

    # Lưu định mức của chuyến theo đoạn chạy, lương và ETA kế hoạch từng điểm (BR-71, mục 2.1)
    c.dm_dau_chot, c.dm_cau_duong_chot, c.dm_boc_xep_chot = dm.dau, dm.cau_duong, dm.boc_xep
    c.luong_tai_xe_chot, c.luong_phu_xe_chot, c.chay_rong = t.dm_luong_tai_xe, luong_px, not don
    eta = {(d.don.id, d.viec): d.eta for d in diem}
    for g in ghep_hl:
        g.eta_lay_ke_hoach, g.eta_giao_ke_hoach = eta[g.don_hang_id, "LAY"], eta[g.don_hang_id, "GIAO"]
    # BR-103: chuyến gần chốt không phụ xe thì ghi ai chốt kèm nhắc
    _doi_trang_thai_chuyen(db, c, "DA_CHOT", nguoi, "Chốt chuyến gần không có phụ xe" if nhac_px else None)
    db.commit()
    return chi_tiet(db, c.id)


def _chon_kho_cuoi(db: Session, c: Chuyen, nc: NguCanh, don: list[DonHang], kho_cuoi_id: int | None) -> None:
    """Kho cuối chuyến (mục 2, BR-23): mặc định kho giao xa nhất, chọn được kho xa hơn; chạy tới kho xa hơn thì
    hoàn thành dự kiến lùi theo đường chạy thêm."""
    thu_tu_kho = {t: n for n, t in nc.thu_tu.items()}
    if kho_cuoi_id is not None and kho_cuoi_id not in nc.thu_tu:
        raise LoiNghiepVu("KHO_CUOI_SAI", "Kho cuối phải nằm trên tuyến, sau kho đầu chuyến")
    thu_tu = kho_cuoi_chuyen(
        [nc.thu_tu[d.nut_giao_id] for d in don if d.nut_giao_id in nc.thu_tu],
        nc.thu_tu.get(kho_cuoi_id),
        nc.thu_tu.get(c.nut_dau_id, min(thu_tu_kho)),
        max(thu_tu_kho),
    )
    c.nut_cuoi_id = thu_tu_kho[thu_tu]
    den_kho_cuoi = c.khoi_hanh_du_kien + timedelta(minutes=nc.phut[c.nut_cuoi_id])
    # Chạy rỗng: hoàn thành đúng lúc tới kho cuối đã chọn; có đơn: chỉ lùi khi chọn kho xa hơn kho giao cuối
    if not don or c.hoan_thanh_du_kien is None or den_kho_cuoi > c.hoan_thanh_du_kien:
        dat_ket_thuc(c, den_kho_cuoi + timedelta(minutes=nc.cfg05), nc.cfg05)


def _dinh_muc(db: Session, c: Chuyen, co_don: bool) -> DinhMuc:
    """Định mức của chuyến theo đoạn xe thật chạy (mục 2.1): km kho đầu → kho cuối, cộng km bãi nếu đi từ bãi."""
    t = db.get(Tuyen, c.tuyen_id)
    dong = db.execute(select(TuyenNut.nut_id, TuyenNut.km_tu_diem_dau).where(TuyenNut.tuyen_id == t.id))
    km = {n: k for n, k in dong}
    km_tuyen = max(km.values(), default=0)
    km_doan = km.get(c.nut_cuoi_id, km_tuyen) - km.get(c.nut_dau_id, 0)
    b = vi_tri.bai(db) if c.tu_bai else None
    buoc = int(cau_hinh.lay(db, "CFG-06"))
    return dinh_muc_chuyen(
        t.dm_dau, t.dm_cau_duong, t.dm_boc_xep, km_tuyen, km_doan, b.km_den_kho if b else 0, co_don, buoc
    )


def _con_tam_ung(db: Session, chuyen_id: int) -> bool:
    return (
        db.scalar(select(TamUng.id).where(TamUng.chuyen_id == chuyen_id, TamUng.trang_thai == "HIEU_LUC").limit(1))
        is not None
    )


def mo_chot(db: Session, chuyen_id: int, nguoi: NguoiDung) -> dict:
    c, _, _ = _khoa_chuyen(db, chuyen_id, can="DA_CHOT", viec="mở chốt")
    if _con_tam_ung(db, c.id):
        raise LoiNghiepVu("BR-24", "Chuyến còn tạm ứng chưa thu hồi, cần Kế toán thu hồi tạm ứng trước", 409)
    # Về LAP thì lãi dự kiến lấy lại từ tuyến; chốt lại lưu theo số mới (BR-52, 71; quyết định UC-15 số 4)
    c.dm_dau_chot = c.dm_cau_duong_chot = c.dm_boc_xep_chot = c.luong_tai_xe_chot = c.luong_phu_xe_chot = None
    c.chay_rong = False
    # BR-26: cho bắt đầu ngoài khung là cho giờ cũ; chốt lại (có thể đổi giờ) thì Điều phối xác nhận lại (review #153)
    c.cho_bat_dau_ngoai_khung = False
    db.execute(
        update(Ghep).where(Ghep.chuyen_id == c.id, Ghep.hieu_luc).values(eta_lay_ke_hoach=None, eta_giao_ke_hoach=None)
    )
    _doi_trang_thai_chuyen(db, c, "LAP", nguoi)
    db.commit()
    return chi_tiet(db, c.id)


def cho_bat_dau(db: Session, chuyen_id: int, ly_do: str, nguoi: NguoiDung) -> dict:
    """BR-26: cho chuyến đã chốt bắt đầu ngoài khung giờ; ghi lịch sử kèm lý do."""
    c, _, _ = _khoa_chuyen(db, chuyen_id, can="DA_CHOT", viec="xác nhận bắt đầu")
    c.cho_bat_dau_ngoai_khung = True
    db.add(
        LichSuTrangThai(
            doi_tuong="CHUYEN",
            doi_tuong_id=c.id,
            tu=c.trang_thai,
            sang=c.trang_thai,
            ly_do=f"Cho bắt đầu ngoài khung giờ: {ly_do}",
            nguoi=nguoi.id,
        )
    )
    db.commit()
    return chi_tiet(db, c.id)


# ---------- D1: chuyến điều xe (BR-77) ----------


def tao_dieu_xe(db: Session, vao, nguoi: NguoiDung) -> int:
    """Đưa xe rỗng từ nơi đang đứng tới kho khác hoặc bãi: một chuyến có km, chi phí như chuyến thường, không đơn.
    Lập xong chốt luôn (không có đơn để ghép), định mức và lương 0; chi phí thật ghi theo chứng từ, quyết toán như
    thường."""
    xe = db.get(Xe, vao.xe_id, with_for_update=True)
    if xe is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy xe", 404)
    tx = db.get(TaiXe, vao.tai_xe_id, with_for_update=True)
    if tx is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tài xế", 404)
    if vao.den_nut_id is not None and db.get(Nut, vao.den_nut_id) is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy kho đến", 404)
    if vao.khoi_hanh_du_kien <= bay_gio():
        raise LoiNghiepVu("KHOI_HANH_DA_QUA", "Giờ khởi hành đã qua, không lập chuyến được")
    ten = db.get(NguoiDung, tx.nguoi_dung_id).ho_ten
    v = vi_tri.vi_tri(db, "XE", xe.id, vao.khoi_hanh_du_kien)
    if v.loai == vi_tri.TREN_DUONG:
        raise LoiNghiepVu("BR-74", f"Xe {xe.bien_so} đang chạy chuyến khác lúc đó")
    tu_bai = v.loai == vi_tri.BAI
    if (tu_bai and vao.den_nut_id is None) or (not tu_bai and v.nut_id == vao.den_nut_id):
        raise LoiNghiepVu("DIEU_XE_SAI", "Nơi đến trùng nơi xe đang đứng")
    k = _khung_dieu_xe(db, vao.khoi_hanh_du_kien, vao.phut_du_kien, v.nut_id, vao.den_nut_id, tu_bai)
    vp = _xet_xe(db, k, [xe])[xe.id] + _xet_tai_xe(db, k, [(tx, ten)], xe.ktt_toan_bo_kg)[tx.id]
    dau = vi_tri.Diem(None, True) if tu_bai else vi_tri.Diem(v.nut_id)
    cuoi = vi_tri.Diem(None, True) if vao.den_nut_id is None else vi_tri.Diem(vao.den_nut_id)
    dau_nguoi = replace(dau, kho_gan_bai=vi_tri.kho_gan_bai(db)) if tu_bai else dau  # như lập chuyến thường
    vp += vi_tri.xet_noi_chuyen(db, "BR-74", "XE", xe.id, f"Xe {xe.bien_so}", k.khoi_hanh, dau, cuoi)
    vp += vi_tri.xet_noi_chuyen(db, "BR-75", "TAI_XE", tx.id, f"Tài xế {ten}", k.khoi_hanh, dau_nguoi, cuoi)
    if vp:
        raise LoiNghiepVu(vp[0]["ma"], "Không lập được chuyến điều xe", chi_tiet=vp)
    ngay = k.khoi_hanh.astimezone(GIO_VN).strftime("%y%m%d")
    db.execute(select(func.pg_advisory_xact_lock(int(ngay))))
    so = db.scalar(select(func.count()).where(Chuyen.ma_chuyen.startswith(f"CH-{ngay}-")))
    c = Chuyen(
        ma_chuyen=f"CH-{ngay}-{so + 1:02d}",
        loai="DIEU_XE",
        tuyen_id=None,
        xe_id=xe.id,
        tai_xe_id=tx.id,
        khoi_hanh_du_kien=k.khoi_hanh,
        ket_thuc_du_kien=k.ket_thuc,
        hoan_thanh_du_kien=k.hoan_thanh,
        nut_dau_id=v.nut_id,
        nut_cuoi_id=vao.den_nut_id,
        tu_bai=tu_bai,
        den_bai=vao.den_nut_id is None,
        phut_du_kien=vao.phut_du_kien,
        km_du_kien=vao.km_du_kien,
        dm_dau_chot=0,
        dm_cau_duong_chot=0,
        dm_boc_xep_chot=0,
        luong_tai_xe_chot=0,
        chay_rong=True,
        trang_thai="DA_CHOT",
        dieu_phoi_id=nguoi.id,
    )
    db.add(c)
    db.flush()
    for tu, sang in ((None, "LAP"), ("LAP", "DA_CHOT")):
        db.add(
            LichSuTrangThai(
                doi_tuong="CHUYEN", doi_tuong_id=c.id, tu=tu, sang=sang, ly_do=f"Điều xe: {vao.ly_do}", nguoi=nguoi.id
            )
        )
    db.commit()
    return c.id


# ---------- UC-16: hủy chuyến ----------


def huy(db: Session, chuyen_id: int, ly_do: str, nguoi: NguoiDung) -> dict:
    # Khóa dòng chuyến như ghép/gỡ/chốt: hủy và các thao tác đó trên cùng chuyến chạy lần lượt
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.trang_thai not in ("LAP", "DA_CHOT"):
        raise LoiNghiepVu("BR-25", f"Chuyến {c.ma_chuyen} đã chạy hoặc đã hủy, không hủy được", 409)
    if _con_tam_ung(db, c.id):
        raise LoiNghiepVu("BR-25", "Chuyến còn tạm ứng chưa thu hồi, cần Kế toán thu hồi tạm ứng trước", 409)

    don = list(
        db.scalars(
            select(DonHang)
            .join(Ghep, Ghep.don_hang_id == DonHang.id)
            .where(Ghep.chuyen_id == c.id, Ghep.hieu_luc)
            .order_by(DonHang.id)
            .with_for_update(of=DonHang)
        )
    )
    db.execute(update(Ghep).where(Ghep.chuyen_id == c.id, Ghep.hieu_luc).values(hieu_luc=False))
    _doi_trang_thai(db, don, "CHO_GHEP", nguoi, ly_do)
    # Giữ số đã chốt làm dấu vết (quyết định UC-16 số 5); chuyến HUY không chiếm lịch (BR-16, 17)
    _doi_trang_thai_chuyen(db, c, "HUY", nguoi, ly_do)
    db.commit()
    return chi_tiet(db, c.id)
