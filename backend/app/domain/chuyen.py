"""Lập chuyến: thời gian chuyến (BR-64, 65) và điều kiện xe, tài xế (BR-11…19, 84, 111). Hàm thuần, không đụng CSDL."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.domain.gio_lai import Ca, Doan, canh_bao_lam_viec, xet_br18, xet_br84
from app.domain.xe_tai_xe import kiem_br14_hang_gplx
from app.loi import LoiNghiepVu
from app.thoi_gian import GIO_VN

PHUT = timedelta(minutes=1)


def ket_thuc_chay_rong(khoi_hanh: datetime, phut_tuyen: int, phut_dem: int) -> datetime:
    """BR-64, chuyến 0 đơn: khởi hành + thời gian toàn tuyến + CFG-05. Khoảng chiếm = [khởi hành, kết thúc)."""
    return khoi_hanh + (phut_tuyen + phut_dem) * PHUT


def _gio(t: datetime) -> str:
    return t.astimezone(GIO_VN).strftime("%H:%M %d/%m")


def _ngay(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _vp(ma: str, thong_diep: str) -> dict:
    return {"ma": ma, "thong_diep": thong_diep}


@dataclass
class XeXet:
    bien_so: str
    trang_thai: str
    han_dang_kiem: date
    han_bao_hiem: date


@dataclass
class TaiXeXet:
    ho_ten: str
    trang_thai: str
    hang_gplx: str
    han_gplx: date


@dataclass
class LichChuyen:
    """Một chuyến khác (khác HUY) của cùng xe hoặc tài xế."""

    ma_chuyen: str
    khoi_hanh: datetime  # lúc người / xe bắt đầu bị chiếm (rời bãi nếu đi từ bãi)
    ket_thuc: datetime  # hết khoảng chiếm (hoàn thành + CFG-05 / CFG-27)
    phut_lai: int
    hoan_thanh: datetime | None = None  # giờ làm việc, đợt (BR-84, 111); không có thì lấy ket_thuc
    doan: tuple[Doan, ...] = ()  # đoạn lái theo lịch trình (mục 2.1); không có thì lái liền từ khoi_hanh

    def cac_doan(self) -> list[Doan]:
        if self.doan:
            return list(self.doan)
        return [Doan.lien(self.khoi_hanh, self.khoi_hanh + self.phut_lai * PHUT)] if self.phut_lai > 0 else []

    def ca(self) -> Ca:
        return Ca(self.ma_chuyen, self.khoi_hanh, self.hoan_thanh or self.ket_thuc)


def xet_xe(xe: XeXet, ngay_ket_thuc: date) -> list[dict]:
    """BR-11, 12, 13. Hạn đúng bằng ngày kết thúc dự kiến vẫn đạt."""
    vp = []
    if xe.trang_thai != "HOAT_DONG":
        vp.append(_vp("BR-11", f"Xe {xe.bien_so} đang ngừng hoạt động"))
    if xe.han_dang_kiem < ngay_ket_thuc:
        vp.append(
            _vp(
                "BR-12",
                f"Xe {xe.bien_so} hết hạn đăng kiểm {_ngay(xe.han_dang_kiem)}, "
                f"trước ngày kết thúc chuyến {_ngay(ngay_ket_thuc)}",
            )
        )
    if xe.han_bao_hiem < ngay_ket_thuc:
        vp.append(
            _vp(
                "BR-13",
                f"Xe {xe.bien_so} hết hạn bảo hiểm {_ngay(xe.han_bao_hiem)}, "
                f"trước ngày kết thúc chuyến {_ngay(ngay_ket_thuc)}",
            )
        )
    return vp


def xet_tai_xe(tx: TaiXeXet, ngay_ket_thuc: date, ktt_xe: int | None) -> list[dict]:
    """Tài xế NGUNG (quyết định UC-11 số 3), BR-14 (khi đã biết xe), BR-15."""
    vp = []
    if tx.trang_thai != "HOAT_DONG":
        vp.append(_vp("TAI_XE_NGUNG", f"Tài xế {tx.ho_ten} đang ngừng hoạt động"))
    if ktt_xe is not None:
        try:
            kiem_br14_hang_gplx(tx.hang_gplx, ktt_xe)
        except LoiNghiepVu as e:
            vp.append(_vp(e.ma, f"Tài xế {tx.ho_ten}: {e.thong_diep}"))
    if tx.han_gplx < ngay_ket_thuc:
        vp.append(
            _vp(
                "BR-15",
                f"GPLX của {tx.ho_ten} hết hạn {_ngay(tx.han_gplx)}, trước ngày kết thúc chuyến {_ngay(ngay_ket_thuc)}",
            )
        )
    return vp


def xet_trung_lich(ma: str, ai: str, khoi_hanh: datetime, ket_thuc: datetime, lich: list[LichChuyen]) -> list[dict]:
    """BR-16 (xe), BR-17 (tài xế): khoảng chiếm nửa mở [a, b) – kết thúc 11:30 không chồng bắt đầu 11:30."""
    return [
        _vp(ma, f"{ai} trùng lịch chuyến {c.ma_chuyen} ({_gio(c.khoi_hanh)} → {_gio(c.ket_thuc)})")
        for c in lich
        if c.khoi_hanh < ket_thuc and khoi_hanh < c.ket_thuc
    ]


@dataclass(frozen=True)
class GioNguoi:
    """CFG-07 (số đầu), CFG-19, 31 (BR-84), CFG-28, 29, 32 (BR-19, 111)."""

    lai_24: int = 10
    nghi_dot: int = 12
    dot: int = 14
    lam_24: int = 12
    lam_tuan: int = 48
    nghi_tuan: int = 24


def xet_gio_lai(
    ten: str, doan_moi: list[Doan], ca_moi: Ca, lich: list[LichChuyen], g: GioNguoi
) -> tuple[list[dict], list[dict], int]:
    """Story D4: BR-18 (24 giờ liên tiếp), BR-84 (đợt làm việc) chặn; BR-19, 111 (giờ làm việc) chỉ cảnh báo.
    Trả (vi phạm, cảnh báo, phút lái còn trong 24 giờ quanh chuyến mới)."""
    vp, con = xet_br18(ten, [d for c in lich for d in c.cac_doan()], doan_moi, g.lai_24)
    ca = [c.ca() for c in lich]
    vp += xet_br84(ten, ca, ca_moi, g.nghi_dot, g.dot)
    return vp, canh_bao_lam_viec(ten, ca, ca_moi, g.lam_24, g.lam_tuan, g.nghi_tuan), con
