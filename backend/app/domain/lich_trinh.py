"""Ghép đơn: lịch trình theo kho và ETA (BR-20, 63, 64), tải theo đoạn và kiểm ghép cho cả chuyến (BR-01…04, 06,
67), lãi dự kiến (BR-52). Hàm thuần."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domain.chuyen import PHUT, ket_thuc_chay_rong
from app.thoi_gian import GIO_VN


@dataclass
class DonGhep:
    id: int
    ma_don: str
    kg: Decimal  # kg thực: kiểm tải theo kg thực, không theo KL tính cước (BR-49)
    m3: Decimal
    nut_lay: int  # kho đang giữ hàng nếu có (BR-69), không thì kho gửi
    nut_giao: int  # kho nhận
    han_giao: datetime


@dataclass(frozen=True)
class ThamSoDung:
    """Mục 2.1, BR-20, 63: phút dừng việc đầu (CFG-08), mỗi việc thêm (CFG-11); dừng từ CFG-18 phút thì ngắt lái
    liên tục; lái liên tục quá `lien_tuc` phút thì cộng CFG-18 phút nghỉ."""

    cfg08: int
    cfg11: int = 0
    cfg18: int = 15
    lien_tuc: int = 240


@dataclass
class DiemDung:
    """Một việc (nhận hoặc giao một đơn) ở một kho. Mọi việc cùng kho chung giờ tới (`eta`), giờ rời, phút dừng."""

    don: DonGhep
    viec: str  # LAY (kho nhận hàng của đơn lên xe) | GIAO
    nut: int
    eta: datetime
    roi: datetime | None = None
    phut_dung: int = 0
    nghi: tuple[tuple[datetime, datetime], ...] = ()  # BR-20: nghỉ dọc đường trước khi tới kho này (D4, BR-18)


def phut_dung_kho(so_viec: int, ts: ThamSoDung) -> int:
    """Mục 2.1: CFG-08 + (n − 1) × CFG-11, n = số việc (giao + nhận) ở kho."""
    return ts.cfg08 + (so_viec - 1) * ts.cfg11


def tren_tuyen(don: list[DonGhep], thu_tu: dict[int, int]) -> list[DonGhep]:
    """Đơn có điểm lấy (hoặc nơi giữ) và điểm giao thuộc tuyến. Đơn đã dỡ ở kho ngoài tuyến (BR-68, 69) vẫn thuộc
    chuyến nhưng không còn điểm dừng trên tuyến, bỏ khỏi lịch trình để không lỗi tra `thu_tu`."""
    return [x for x in don if x.nut_lay in thu_tu and x.nut_giao in thu_tu]


def lich_trinh(khoi_hanh: datetime, thu_tu: dict[int, int], phut: dict[int, int], don: list[DonGhep], ts: ThamSoDung):
    """BR-63: mỗi kho có việc là một điểm dừng; tại kho giao trước, nhận sau, trong nhóm hạn giao sớm trước rồi mã
    đơn. `thu_tu`, `phut`: kho của chuyến → thứ tự, phút tính từ kho đầu chuyến. Đơn phải thuộc tuyến (đã qua BR-03).

    Giờ tới kho = giờ rời kho trước + chênh phút + nghỉ BR-20: lái liên tục quá `lien_tuc` phút thì nghỉ CFG-18 phút
    ngay tại mốc đó; dừng ở kho từ CFG-18 phút trở lên thì ngắt lái liên tục."""

    def khoa(d: DiemDung):
        return (thu_tu[d.nut], d.viec != "GIAO", d.don.han_giao.timestamp(), d.don.ma_don)

    diem = sorted(
        [DiemDung(x, "LAY", x.nut_lay, khoi_hanh) for x in don]
        + [DiemDung(x, "GIAO", x.nut_giao, khoi_hanh) for x in don],
        key=khoa,
    )
    t, o_phut, lai = khoi_hanh, 0, 0  # giờ đang xét, phút tuyến nơi xe đang ở, phút lái liên tục
    i = 0
    while i < len(diem):
        kho = diem[i].nut
        cung = [d for d in diem[i:] if d.nut == kho]
        chay = phut[kho] - o_phut
        nghi = []
        while lai + chay > ts.lien_tuc:  # BR-20: nghỉ đúng lúc chạm mốc lái liên tục
            t += (ts.lien_tuc - lai) * PHUT
            nghi.append((t, t + ts.cfg18 * PHUT))
            t += ts.cfg18 * PHUT
            chay -= ts.lien_tuc - lai
            lai = 0
        t += chay * PHUT
        lai += chay
        dung = phut_dung_kho(len(cung), ts)
        for d in cung:
            d.eta, d.roi, d.phut_dung, d.nghi = t, t + dung * PHUT, dung, tuple(nghi)
        t += dung * PHUT
        if dung >= ts.cfg18:
            lai = 0
        o_phut = phut[kho]
        i += len(cung)
    return diem


def ket_thuc_du_kien(khoi_hanh: datetime, phut_tuyen: int, diem: list[DiemDung], cfg05: int) -> datetime:
    """BR-64: hoàn thành = giờ rời kho cuối có việc; kết thúc (người chạy tiếp được) = hoàn thành + CFG-05. Chuyến 0
    đơn tính như chạy rỗng."""
    if not diem:
        return ket_thuc_chay_rong(khoi_hanh, phut_tuyen, cfg05)
    return diem[-1].roi + cfg05 * PHUT


def _so(x: Decimal | int) -> str:
    nguyen, _, le = f"{Decimal(x):f}".partition(".")
    le = le.rstrip("0")
    return f"{int(nguyen):,}".replace(",", ".") + ("," + le if le else "")


def _gio(t: datetime) -> str:
    return t.astimezone(GIO_VN).strftime("%H:%M %d/%m")


def xet_ghep(
    don: list[DonGhep],
    moi: set[int],
    thu_tu: dict[int, int],
    phut: dict[int, int],
    khoi_hanh: datetime,
    ts: ThamSoDung,
    tai_trong_kg: int,
    the_tich_m3: Decimal,
    ten_kho: dict[int, str] | None = None,
) -> tuple[list[DiemDung], list[dict]]:
    """Kiểm cả chuyến sau khi ghép/gỡ (BR-67): BR-01…04, 06 cho mọi đơn hiệu lực. `moi`: id đơn đang ghép thêm.

    Trả (lịch trình, vi phạm); vi phạm ở đơn đã ghép trước được ghi rõ để Điều phối biết vì sao bị chặn."""
    vp: list[dict] = []

    def loi(x: DonGhep, ma: str, cau: str):
        ten = f"Đơn {x.ma_don}: " if x.id in moi else f"Đơn đã ghép {x.ma_don}: "
        vp.append({"don_id": x.id, "ma": ma, "thong_diep": ten + cau})

    hop_le = []
    for x in don:
        if x.nut_lay not in thu_tu or x.nut_giao not in thu_tu:
            loi(x, "BR-03", "kho gửi hoặc kho nhận không thuộc tuyến của chuyến")
        elif thu_tu[x.nut_lay] >= thu_tu[x.nut_giao]:
            loi(x, "BR-04", "sai chiều tuyến, kho nhận đứng trước kho gửi")
        else:
            hop_le.append(x)

    vp += xet_tai(hop_le, thu_tu, tai_trong_kg, the_tich_m3, ten_kho)

    diem = lich_trinh(khoi_hanh, thu_tu, phut, hop_le, ts)
    for d in diem:
        if d.viec == "GIAO" and d.eta > d.don.han_giao:
            loi(d.don, "BR-06", f"tới kho nhận {_gio(d.eta)} sau hạn giao {_gio(d.don.han_giao)}")
    return diem, vp


def tai_theo_doan(don: list[DonGhep], thu_tu: dict[int, int]) -> list[tuple[int, Decimal, Decimal]]:
    """Mục 2.1: (kho, kg, m³) trên xe lúc rời mỗi kho có nhận hàng = Σ đơn nhận ở kho ≤ k và giao ở kho > k.
    Tải chỉ tăng ở kho có nhận nên chỉ cần xét các kho đó. Đơn phải thuộc tuyến."""
    ra = []
    for k in sorted({x.nut_lay for x in don}, key=thu_tu.__getitem__):
        tren = [x for x in don if thu_tu[x.nut_lay] <= thu_tu[k] < thu_tu[x.nut_giao]]
        ra.append((k, sum((x.kg for x in tren), Decimal(0)), sum((x.m3 for x in tren), Decimal(0))))
    return ra


def xet_tai(
    don: list[DonGhep],
    thu_tu: dict[int, int],
    tai_trong_kg: int,
    the_tich_m3: Decimal,
    ten_kho: dict[int, str] | None = None,
) -> list[dict]:
    """BR-01, 02 (0.6): kg thực, m³ trên xe khi rời từng kho ≤ tải trọng, thể tích; báo đoạn vượt đầu tiên.
    Đơn có kho không thuộc tuyến bỏ qua (đã báo BR-03)."""
    doan = tai_theo_doan(tren_tuyen(don, thu_tu), thu_tu)
    ten = ten_kho or {}
    vp = []
    for ma, vi_tri, gioi_han, don_vi, thung in (
        ("BR-01", 1, tai_trong_kg, "kg", "tải trọng xe"),
        ("BR-02", 2, the_tich_m3, "m³", "thể tích thùng"),
    ):
        vuot = next((d for d in doan if d[vi_tri] > gioi_han), None)
        if vuot:
            noi = ten.get(vuot[0], f"kho {vuot[0]}")
            cau = f"Rời {noi} chở {_so(vuot[vi_tri])} {don_vi}, vượt {thung} {_so(gioi_han)} {don_vi}"
            vp.append({"don_id": None, "ma": ma, "thong_diep": cau})
    return vp


def tai_lon_nhat(don: list[DonGhep], thu_tu: dict[int, int]) -> tuple[Decimal, Decimal]:
    """Kg, m³ lớn nhất trên các đoạn (hiện ở thẻ Hàng, tính % đầy theo mục 2.1)."""
    doan = tai_theo_doan(tren_tuyen(don, thu_tu), thu_tu)
    return max((d[1] for d in doan), default=Decimal(0)), max((d[2] for d in doan), default=Decimal(0))


def ty_le_lap_day(kg: Decimal, m3: Decimal, tai_trong_kg: int, the_tich_m3: Decimal) -> Decimal:
    """max(kg / tải trọng, m³ / thể tích) (mục 2.1); kg, m³ là tải lớn nhất theo đoạn."""
    return round(max(kg / tai_trong_kg, m3 / the_tich_m3), 4)


def lai_du_kien(cuoc: list[int], dinh_muc: int, luong: int) -> int:
    """BR-52: Σ cước đơn hiệu lực − định mức (dầu + cầu đường + bốc xếp) − lương khoán."""
    return sum(cuoc) - dinh_muc - luong
