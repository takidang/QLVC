"""D4: giờ lái trong 24 giờ liên tiếp (BR-18), giờ lái thật (BR-83), đợt làm việc (BR-84), giờ làm việc (BR-19, 111).
Hàm thuần, không đụng CSDL. Phút tính bằng phân số chính xác (Fraction), không làm tròn (mục 2.1)."""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from fractions import Fraction

from app.thoi_gian import GIO_VN

PHUT = timedelta(minutes=1)
NGAY = timedelta(hours=24)


def _phut(a: datetime, b: datetime) -> Fraction:
    return Fraction(int((b - a).total_seconds()), 60)


@dataclass(frozen=True)
class Doan:
    """`phut` phút (lái hoặc làm việc) rải đều trong [dau, cuoi). Đoạn lái thường: phut = độ dài đoạn."""

    dau: datetime
    cuoi: datetime
    phut: Fraction

    @staticmethod
    def lien(dau: datetime, cuoi: datetime) -> "Doan":
        return Doan(dau, cuoi, _phut(dau, cuoi))

    def trong(self, tu: datetime, den: datetime) -> Fraction:
        a, b = max(self.dau, tu), min(self.cuoi, den)
        if a >= b:
            return Fraction(0)
        return self.phut * _phut(a, b) / _phut(self.dau, self.cuoi)


def doan_lai_ke_hoach(bat_dau: datetime, khoi_hanh: datetime, diem: Iterable, phut_lai: int) -> list[Doan]:
    """Mục 2.1 "giờ lái dự kiến" đặt vào lịch trình: đường bãi → kho đầu [bat_dau, khoi_hanh), rồi đoạn giữa giờ rời
    kho trước và giờ tới kho sau, bỏ nghỉ BR-20. `diem`: các DiemDung của `lich_trinh` (eta, roi, nghi). Chưa có điểm
    dừng (chuyến 0 đơn, điều xe) thì lái liền từ bat_dau. Phần còn lại (kho cuối xa hơn kho có việc) lái sau kho
    cuối."""
    ds: list[Doan] = []
    if bat_dau < khoi_hanh:
        ds.append(Doan.lien(bat_dau, khoi_hanh))
    t, da_xet = khoi_hanh, set()
    for d in diem:
        if (d.nut, d.eta) in da_xet:
            continue
        da_xet.add((d.nut, d.eta))
        for a, b in d.nghi:
            if t < a:
                ds.append(Doan.lien(t, a))
            t = b
        if t < d.eta:
            ds.append(Doan.lien(t, d.eta))
        t = d.roi
    if not da_xet:
        return [Doan.lien(bat_dau, bat_dau + phut_lai * PHUT)] if phut_lai > 0 else []
    con = Fraction(phut_lai) - sum((x.phut for x in ds), Fraction(0))
    if con > 0:
        ds.append(Doan(t, t + timedelta(seconds=float(con * 60)), con))
    return ds


def phut_dung(diem: Iterable) -> int:
    """Σ phút dừng dự kiến ở các kho (mỗi kho tính một lần), **cộng nghỉ dọc đường BR-20** đã có trong lịch: không cộng
    thì chuyến chạy đúng giờ có giờ lái thật lớn hơn dự kiến, trái mục 2.1 ("chạy đúng giờ thì giống hệt dự kiến")."""
    kho = {(d.nut, d.eta): d.phut_dung + sum(int((b - a).total_seconds()) // 60 for a, b in d.nghi) for d in diem}
    return sum(kho.values())


def phut_lai_that(bat_dau: datetime, ket_thuc: datetime, phut_lai: int, tong_dung: int) -> Fraction:
    """BR-83, mục 2.1: max(giờ lái dự kiến, (kết thúc − bắt đầu) − Σ phút dừng dự kiến ở các kho)."""
    return max(Fraction(phut_lai), _phut(bat_dau, ket_thuc) - tong_dung)


def doan_lai_thuc(
    ke_hoach: list[Doan],
    bat_dau_du_kien: datetime,
    bat_dau: datetime | None,
    ket_thuc: datetime | None,
    phut_lai: int,
    tong_dung: int,
    lai_sua: Fraction | None = None,
) -> list[Doan]:
    """Mục 2.1: chưa chạy → kế hoạch; đang chạy → dời theo giờ bắt đầu thật; đã xong → dời và rải đều phần dư
    (giờ lái thật − dự kiến) từ bắt đầu tới kết thúc thật. `lai_sua`: giờ lái thật Điều phối đã sửa (BR-83)."""
    if bat_dau is None:
        return ke_hoach
    lech = bat_dau - bat_dau_du_kien
    ds = [Doan(x.dau + lech, x.cuoi + lech, x.phut) for x in ke_hoach]
    if ket_thuc is None or ket_thuc <= bat_dau:
        return ds
    du = (lai_sua if lai_sua is not None else phut_lai_that(bat_dau, ket_thuc, phut_lai, tong_dung)) - phut_lai
    if du > 0:
        ds.append(Doan(bat_dau, ket_thuc, du))
    elif du < 0:  # Điều phối sửa thấp hơn dự kiến: thu các đoạn theo tỉ lệ
        ty_le = (phut_lai + du) / phut_lai
        ds = [Doan(x.dau, x.cuoi, x.phut * ty_le) for x in ds]
    return ds


def lon_nhat_24h(khac: list[Doan], moi: list[Doan]) -> tuple[Fraction, datetime | None]:
    """Tổng lớn nhất trong một cửa sổ 24 giờ có chạm chuyến mới. Tổng là hàm tuyến tính từng khúc theo đầu cửa sổ nên
    chỉ cần xét cửa sổ bắt đầu hoặc kết thúc ở một mốc đầu / cuối đoạn. Trả (tổng, đầu cửa sổ)."""
    if not moi:
        return Fraction(0), None
    tu, den = min(x.dau for x in moi), max(x.cuoi for x in moi)
    tat_ca = khac + moi
    moc = {t for x in tat_ca for t in (x.dau, x.cuoi)}
    tot, dau_tot = Fraction(-1), None
    for s in sorted({m for t in moc for m in (t, t - NGAY)}):
        if s >= den or s + NGAY <= tu:
            continue
        tong = sum((x.trong(s, s + NGAY) for x in tat_ca), Fraction(0))
        if tong > tot:
            tot, dau_tot = tong, s
    return max(tot, Fraction(0)), dau_tot


def _gio(t: datetime) -> str:
    return t.astimezone(GIO_VN).strftime("%H:%M %d/%m")


def _so_gio(phut: Fraction) -> str:
    """ "9 giờ 59" khi lẻ phút, "10 giờ" khi tròn; lẻ giây bỏ (chỉ để hiển thị)."""
    p = int(phut)
    return f"{p // 60} giờ {p % 60:02d}" if p % 60 else f"{p // 60} giờ"


def xet_br18(ten: str, khac: list[Doan], moi: list[Doan], gioi_han_gio: int) -> tuple[list[dict], int]:
    """BR-18: trong bất kỳ 24 giờ liên tiếp nào lái ≤ CFG-07 giờ. Trả (vi phạm, phút lái còn – âm khi đã vượt)."""
    tong, dau = lon_nhat_24h(khac, moi)
    con = gioi_han_gio * 60 - tong
    vp = []
    if con < 0:
        vp.append(
            {
                "ma": "BR-18",
                "thong_diep": f"{ten} lái {_so_gio(tong)} trong 24 giờ từ {_gio(dau)} tới {_gio(dau + NGAY)}, "
                f"vượt {gioi_han_gio} giờ",
            }
        )
    return vp, math.floor(con)


@dataclass(frozen=True)
class Ca:
    """Một chuyến của người, tính giờ làm việc: [bat_dau, hoan_thanh) (mục 2: gồm dừng và bốc dỡ, không cộng CFG-05)."""

    ma: str
    bat_dau: datetime
    hoan_thanh: datetime


def dot_lam_viec(khac: list[Ca], moi: Ca, nghi_gio: int) -> tuple[datetime, datetime]:
    """BR-84: chuyến nối nhau mà khoảng nghỉ **dưới** CFG-19 giờ thì chung đợt. Trả (đầu, cuối) đợt chứa chuyến mới."""
    nghi = timedelta(hours=nghi_gio)
    dau, cuoi, dot = None, None, None
    for c in sorted(khac + [moi], key=lambda x: (x.bat_dau, x.hoan_thanh)):
        if cuoi is None or c.bat_dau - cuoi >= nghi:
            if dot is not None:
                break  # đợt chứa chuyến mới đã khép
            dau, cuoi = c.bat_dau, c.hoan_thanh
        else:
            cuoi = max(cuoi, c.hoan_thanh)
        if c is moi:
            dot = True
    return dau, cuoi


def xet_br84(ten: str, khac: list[Ca], moi: Ca, nghi_gio: int, dot_toi_da_gio: int) -> list[dict]:
    dau, cuoi = dot_lam_viec(khac, moi, nghi_gio)
    if cuoi - dau <= timedelta(hours=dot_toi_da_gio):
        return []
    return [
        {
            "ma": "BR-84",
            "thong_diep": f"{ten} có đợt làm việc {_gio(dau)} → {_gio(cuoi)} dài {_so_gio(_phut(dau, cuoi))}, "
            f"vượt {dot_toi_da_gio} giờ (nghỉ liền dưới {nghi_gio} giờ vẫn tính chung đợt)",
        }
    ]


def _tuan(d: date) -> datetime:
    """Thứ Hai 00:00 giờ Việt Nam của tuần chứa ngày d."""
    return datetime.combine(d - timedelta(days=d.weekday()), time(), GIO_VN)


def canh_bao_lam_viec(ten: str, khac: list[Ca], moi: Ca, gio_24: int, gio_tuan: int, nghi_tuan_gio: int) -> list[dict]:
    """BR-111 (và BR-19 0.6): chỉ cảnh báo. Giờ làm việc trong 24 giờ liên tiếp quá CFG-28; trong tuần (Thứ Hai 00:00 →
    hết Chủ Nhật) quá CFG-29; tuần chưa có lần nghỉ liền CFG-32 giờ."""
    cb = []
    doan = [Doan.lien(c.bat_dau, c.hoan_thanh) for c in khac if c.bat_dau < c.hoan_thanh]
    doan_moi = [Doan.lien(moi.bat_dau, moi.hoan_thanh)] if moi.bat_dau < moi.hoan_thanh else []
    tong, dau = lon_nhat_24h(doan, doan_moi)
    if tong > gio_24 * 60:
        cb.append(
            {
                "ma": "BR-111",
                "thong_diep": f"{ten} làm việc {_so_gio(tong)} trong 24 giờ từ {_gio(dau)}, quá {gio_24} giờ",
            }
        )
    tuan = _tuan(moi.bat_dau.astimezone(GIO_VN).date())
    het = _tuan(moi.hoan_thanh.astimezone(GIO_VN).date()) + timedelta(days=7)
    while tuan < het:
        cuoi_tuan = tuan + timedelta(days=7)
        ds = sorted((x for x in doan + doan_moi if x.dau < cuoi_tuan and tuan < x.cuoi), key=lambda x: x.dau)
        tong = sum((x.trong(tuan, cuoi_tuan) for x in ds), Fraction(0))
        ngay = tuan.strftime("%d/%m")
        if tong > gio_tuan * 60:
            cb.append(
                {
                    "ma": "BR-19",
                    "thong_diep": f"{ten} làm việc {_so_gio(tong)} trong tuần từ {ngay}, quá {gio_tuan} giờ",
                }
            )
        nghi, t = timedelta(0), tuan
        for x in ds:
            nghi = max(nghi, x.dau - t)
            t = max(t, x.cuoi)
        nghi = max(nghi, cuoi_tuan - t)
        if nghi < timedelta(hours=nghi_tuan_gio):
            cb.append(
                {
                    "ma": "BR-111",
                    "thong_diep": f"{ten} chưa có lần nghỉ liền {nghi_tuan_gio} giờ trong tuần từ {ngay}",
                }
            )
        tuan = cuoi_tuan
    return cb
