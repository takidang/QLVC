"""Story D3 PR B: thêm đơn khi xe đang ở kho (BR-79…82), chờ Điều phối (BR-80), gỡ đơn thêm, bỏ kho chưa ghé (BR-99).

Lịch trình khi đang chạy tính lại từ giờ khởi hành dự kiến với đơn hiện có (quyết định 14): kho chưa tới nhận giờ dự
kiến mới; giờ tới mới = giờ dự kiến + trễ ở kho tới gần nhất (BR-73)."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.chuyen import PHUT
from app.domain.cuoc import cuoc_doanh_thu
from app.domain.lich_trinh import DiemDung, ket_thuc_du_kien, lich_trinh, tai_theo_doan, tren_tuyen
from app.loi import LoiNghiepVu
from app.models import Chuyen, DiemDungKho, DonHang, Ghep, LichSuTrangThai, LuotQuet, NguoiDung, Nut, Xe
from app.modules.chuyen import diem_dung, service
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.thoi_gian import GIO_VN

THEM = "Thêm khi xe đang chạy"  # đầu lý do lịch sử → DA_GHEP: nhận ra đơn thêm (quyết định 16)
BO_KHO = "BR-99: xe không ghé kho"
GIAO = ("GIAO", "GIAO_THAT_BAI")


def _gio(t: datetime) -> str:
    return t.astimezone(GIO_VN).strftime("%H:%M")


@dataclass
class _Ctx:
    """Những gì cần để xét thêm một đơn vào chuyến đang chạy."""

    c: Chuyen
    nc: service.NguCanh
    xe: Xe
    o: DiemDungKho  # kho xe đang đứng (hoặc kho đầu trước khi rời)
    diem: dict[int, DiemDungKho]  # nút → điểm dừng
    don: list[DonHang]  # đơn của chuyến (hiệu lực hoặc đã có kết quả)
    lui: int  # phút trễ ở kho tới gần nhất, ≥ 0
    giao_cho: list[str]  # đơn giao ở kho đang đứng chưa xử lý (BR-80)
    ke_hoach: list[DiemDung]  # lịch trình hiện tại

    def thu_tu(self, nut: int) -> int:
        return self.nc.thu_tu[nut]


def _ke_hoach(c: Chuyen, nc: service.NguCanh, don: list[DonHang]) -> list[DiemDung]:
    dg = tren_tuyen([service.don_ghep(d) for d in don], nc.thu_tu)
    return lich_trinh(c.khoi_hanh_du_kien, nc.thu_tu, nc.phut, dg, nc.ts)


def _don_cua_chuyen(db: Session, chuyen_id: int, khoa: bool = False) -> list[DonHang]:
    q = (
        select(DonHang)
        .join(Ghep, Ghep.don_hang_id == DonHang.id)
        .where(Ghep.chuyen_id == chuyen_id, Ghep.hieu_luc)
        .order_by(DonHang.id)
    )
    return list(db.scalars(q.with_for_update(of=DonHang) if khoa else q))


def vi_tri(db: Session, c: Chuyen) -> DiemDungKho | None:
    """BR-99: kho xe đang đứng (đã tới, chưa rời); chưa tới kho nào thì kho đầu; xe giữa hai kho → None."""
    ds = diem_dung.cac_diem(db, c.id)
    dang = next((p for p in ds if p.toi_luc and not p.roi_luc), None)
    if dang is not None:
        return dang
    return ds[0] if ds and all(p.toi_luc is None for p in ds) else None


def _ctx(db: Session, c: Chuyen, o: DiemDungKho, khoa: bool = False) -> _Ctx:
    nc = service.ngu_canh(db, c)
    don = _don_cua_chuyen(db, c.id, khoa)
    giao_cho = [d.ma_don for d in don if d.trang_thai == "DA_LAY" and d.nut_giao_id == o.nut_id] if o.toi_luc else []
    return _Ctx(
        c,
        nc,
        nc.xe,
        o,
        {p.nut_id: p for p in diem_dung.cac_diem(db, c.id)},
        don,
        max(0, diem_dung.tre_gan_nhat(db, c.id) or 0),
        giao_cho,
        _ke_hoach(c, nc, don),
    )


def _tre_han(ctx: _Ctx, kh: list[DiemDung]) -> dict[int, datetime]:
    """Đơn chưa giao sẽ tới kho nhận sau hạn: đơn → giờ tới (giờ kế hoạch + trễ hiện tại)."""
    chua = {d.id for d in ctx.don if d.trang_thai in ("DA_GHEP", "DA_LAY")} | {
        p.don.id for p in kh if p.don.id not in {d.id for d in ctx.don}
    }
    return {
        p.don.id: p.eta + ctx.lui * PHUT
        for p in kh
        if p.viec == "GIAO" and p.don.id in chua and p.eta + ctx.lui * PHUT > p.don.han_giao
    }


def _xet(ctx: _Ctx, d: DonHang) -> dict:
    """BR-79, 81, 82 cho một đơn. Trả {"loi": thông điệp} hoặc thông tin gợi ý (cước, phút trễ thêm, cảnh báo)."""
    if d.trang_thai != "CHO_GHEP":
        return {"loi": f"Đơn {d.ma_don} không ở trạng thái Chờ ghép"}
    lay, giao, tt = d.nut_giu_id or d.nut_lay_id, d.nut_giao_id, ctx.nc.thu_tu
    if lay not in tt or tt[lay] < ctx.thu_tu(ctx.o.nut_id):
        return {"loi": f"Đơn {d.ma_don}: kho lấy đã qua hoặc không thuộc tuyến"}
    p_giao = ctx.diem.get(giao)
    if p_giao is None or p_giao.toi_luc is not None or tt[giao] <= tt[lay]:
        return {"loi": f"Đơn {d.ma_don}: kho nhận chưa có trong lộ trình dừng phía sau kho lấy"}

    # BR-79 (1): còn chỗ trên mọi đoạn đơn đi qua; giao thất bại đã dỡ nên không chiếm chỗ (BR-99)
    tren = [service.don_ghep(x) for x in ctx.don if x.trang_thai in ("DA_GHEP", "DA_LAY")] + [service.don_ghep(d)]
    for k, kg, m3 in tai_theo_doan(tren_tuyen(tren, tt), tt):
        if tt[lay] <= tt[k] < tt[giao] and (kg > ctx.xe.tai_trong_kg or m3 > ctx.xe.the_tich_m3):
            ten = ctx.nc.ten_nut.get(k, "?")
            return {"loi": f"Đơn {d.ma_don}: rời kho {ten} chở {kg:f} kg, {m3:f} m³, vượt tải xe"}

    kh_moi = _ke_hoach(ctx.c, ctx.nc, ctx.don + [d])
    cu, moi = _tre_han(ctx, ctx.ke_hoach), _tre_han(ctx, kh_moi)
    ten_don = {x.id: x.ma_don for x in ctx.don} | {d.id: d.ma_don}
    han = {p.don.id: p.don.han_giao for p in kh_moi}
    canh_bao = [
        f"Đơn {ten_don[i]} có thể trễ hạn: tới kho nhận {_gio(t)}, hạn {_gio(han[i])}"
        for i, t in moi.items()
        if i not in cu
    ]
    cuoi = (kh_moi[-1].eta - ctx.ke_hoach[-1].eta) if ctx.ke_hoach else None  # giờ tới kho cuối (K4)
    return {
        "don_id": d.id,
        "ma_don": d.ma_don,
        "kho_lay": ctx.nc.ten_nut[lay],
        "kho_nhan": ctx.nc.ten_nut[giao],
        "kg": d.kg,
        "m3": d.m3,
        "han_giao": d.han_giao,
        "cuoc_them": cuoc_doanh_thu(d.cuoc_tinh, d.chieu_tra),
        "them_diem_dung": lay not in ctx.diem,
        "tre_them_phut": int(cuoi.total_seconds() // 60) if cuoi is not None else 0,
        "canh_bao": canh_bao,
        "chi_xem": lay == ctx.o.nut_id and bool(ctx.giao_cho),  # BR-80: giao xong mới thêm
        "_ke_hoach": kh_moi,
    }


def _ung_vien(db: Session, ctx: _Ctx) -> list[DonHang]:
    nut_lay = func.coalesce(DonHang.nut_giu_id, DonHang.nut_lay_id)
    return list(
        db.scalars(
            select(DonHang)
            .where(
                DonHang.trang_thai == "CHO_GHEP",
                nut_lay.in_(ctx.nc.thu_tu),
                DonHang.nut_giao_id.in_(list(ctx.diem)),
            )
            .order_by(DonHang.han_giao, DonHang.id)
            .limit(200)  # như don_phu_hop: 200 đơn hạn gần nhất
        )
    )


def _goi_y(db: Session, ctx: _Ctx) -> list[dict]:
    """BR-82: chỉ đơn thêm được; sắp sát hạn → không thêm điểm dừng → cước cao."""
    ds = [x for x in (_xet(ctx, d) for d in _ung_vien(db, ctx)) if "loi" not in x]
    ds.sort(key=lambda x: (x["han_giao"], x["them_diem_dung"], -x["cuoc_them"]))
    for x in ds:
        del x["_ke_hoach"]
    return ds


def la_don_them(db: Session, don_ids: list[int]) -> set[int]:
    """Đơn có lần → DA_GHEP gần nhất là thêm khi xe đang chạy (quyết định 16)."""
    if not don_ids:
        return set()
    moi_nhat = (
        select(LichSuTrangThai.doi_tuong_id, func.max(LichSuTrangThai.id).label("id"))
        .where(
            LichSuTrangThai.doi_tuong == "DON",
            LichSuTrangThai.doi_tuong_id.in_(don_ids),
            LichSuTrangThai.sang == "DA_GHEP",
        )
        .group_by(LichSuTrangThai.doi_tuong_id)
        .subquery()
    )
    return set(
        db.scalars(
            select(LichSuTrangThai.doi_tuong_id)
            .join(moi_nhat, moi_nhat.c.id == LichSuTrangThai.id)
            .where(LichSuTrangThai.ly_do.startswith(THEM))
        )
    )


def dong_bo(db: Session, c: Chuyen) -> None:
    """Sau thêm / gỡ / bỏ kho: kho chưa tới nhận giờ dự kiến mới; kho mới có việc thêm điểm dừng (BR-81); kho chưa
    tới hết việc thì bỏ; kết thúc dự kiến theo lịch mới (quyết định 14). Chưa commit."""
    db.flush()
    nc = service.ngu_canh(db, c)
    kh = _ke_hoach(c, nc, _don_cua_chuyen(db, c.id))
    gio: dict[int, datetime] = {}
    for p in kh:
        gio.setdefault(p.nut, p.eta)
    ds = diem_dung.cac_diem(db, c.id)
    da_toi = [nc.thu_tu[p.nut_id] for p in ds if p.toi_luc]
    moc = max(da_toi, default=-1)
    for p in ds:
        if p.toi_luc is None:
            if p.nut_id in gio:
                p.gio_du_kien = gio[p.nut_id]
            else:
                db.delete(p)
    co = {p.nut_id for p in ds}
    db.add_all(
        DiemDungKho(chuyen_id=c.id, nut_id=n, thu_tu=nc.thu_tu[n], gio_du_kien=t)
        for n, t in gio.items()
        if n not in co and nc.thu_tu[n] > moc
    )
    service.dat_ket_thuc(c, ket_thuc_du_kien(c.khoi_hanh_du_kien, nc.phut_tuyen, kh, nc.cfg05), nc.cfg05)
    db.flush()


# ---------- BR-80: chờ Điều phối trước khi rời kho có hàng giao ----------


def cho_toi(db: Session, c: Chuyen, p: DiemDungKho) -> datetime | None:
    """Giờ được rời nếu đang phải chờ Điều phối (BR-80, quyết định 15); None nếu không phải chờ. Chỉ kho có đơn
    giao; tính từ lúc xử lý xong đơn giao cuối; "Không thêm" hoặc đã thêm đơn lấy ở kho này thì thôi chờ."""
    if p.khong_them_luc is not None or p.toi_luc is None:
        return None
    giao = db.execute(
        select(Ghep.id, DonHang.trang_thai)
        .join(DonHang, DonHang.id == Ghep.don_hang_id)
        .where(Ghep.chuyen_id == c.id, Ghep.hieu_luc, DonHang.nut_giao_id == p.nut_id)
    ).all()
    if not giao or any(tt == "DA_LAY" for _, tt in giao):
        return None  # không có giao, hoặc chưa giao xong (rời kho đã chặn bằng BR-98)
    xong = db.scalar(
        select(func.max(LuotQuet.thoi_gian)).where(LuotQuet.ghep_id.in_([g for g, _ in giao]), LuotQuet.loai.in_(GIAO))
    )
    if xong is None:
        return None
    han = xong + int(cau_hinh.lay(db, "CFG-12")) * PHUT
    if diem_dung.bay_gio() >= han:
        return None
    lay_o_day = [
        d.id
        for d in _don_cua_chuyen(db, c.id)
        if (d.nut_giu_id or d.nut_lay_id) == p.nut_id and d.trang_thai in ("DA_GHEP", "DA_LAY")
    ]
    if la_don_them(db, lay_o_day):
        return None  # Điều phối đã thêm đơn ở kho này: nhận xong là đi (BR-80)
    ctx = _ctx(db, c, p)
    return han if any(not x["chi_xem"] for x in _goi_y(db, ctx)) else None


# ---------- BR-99: bỏ kho chưa ghé ----------


def bo_qua_duoc(db: Session, c: Chuyen, p: DiemDungKho) -> bool:
    """Kho chưa tới mà việc còn lại toàn là nhận đơn thêm (quyết định 16)."""
    if p.toi_luc is not None:
        return False
    con = [
        d
        for d in _don_cua_chuyen(db, c.id)
        if (d.trang_thai == "DA_LAY" and d.nut_giao_id == p.nut_id)
        or (d.trang_thai == "DA_GHEP" and (d.nut_giu_id or d.nut_lay_id) == p.nut_id)
    ]
    if not con or any(d.trang_thai == "DA_LAY" for d in con):
        return False
    return la_don_them(db, [d.id for d in con]) == {d.id for d in con}


def bo_kho(db: Session, c: Chuyen, bo: list[DiemDungKho], nguoi: NguoiDung) -> None:
    """BR-99: đơn nhận ở kho bị bỏ về CHO_GHEP, bỏ điểm dừng, báo Điều phối (qua thông báo). Chưa commit."""
    for p in bo:
        if not bo_qua_duoc(db, c, p):
            ten = db.scalar(select(Nut.ten).where(Nut.id == p.nut_id))
            raise LoiNghiepVu("BR-98", f"Kho tiếp theo trong lộ trình là {ten}", 409)
    for p in bo:
        ten = db.scalar(select(Nut.ten).where(Nut.id == p.nut_id))
        don = [
            d
            for d in _don_cua_chuyen(db, c.id, khoa=True)
            if d.trang_thai == "DA_GHEP" and (d.nut_giu_id or d.nut_lay_id) == p.nut_id
        ]
        db.query(Ghep).filter(Ghep.chuyen_id == c.id, Ghep.hieu_luc, Ghep.don_hang_id.in_([d.id for d in don])).update(
            {"hieu_luc": False}
        )
        service._doi_trang_thai(db, don, "CHO_GHEP", nguoi, f"{BO_KHO} {ten} (chuyến {c.ma_chuyen})")
        db.delete(p)
    dong_bo(db, c)


# ---------- API Điều phối ----------


def _khoa(db: Session, chuyen_id: int) -> Chuyen:
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.trang_thai != "DANG_CHAY":
        raise LoiNghiepVu("BR-09", f"Chuyến {c.ma_chuyen} không đang chạy", 409)
    return c


def _o(db: Session, c: Chuyen) -> DiemDungKho:
    o = vi_tri(db, c)
    if o is None:
        raise LoiNghiepVu("BR-99", "Xe đang giữa hai kho: chỉ thêm đơn khi xe đang ở kho", 422)
    return o


def goi_y(db: Session, chuyen_id: int) -> dict:
    """GET goi-y-them: gợi ý (BR-82), có phải chỉ xem (BR-80), có nên ghé (CFG-26), giờ chờ, đơn thêm để gỡ."""
    c = db.get(Chuyen, chuyen_id)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    ra = {"kho": None, "dang_o_kho": False, "giao_cho": [], "khong_nen_ghe": False, "cho_toi": None}
    don_them = la_don_them(db, [d.id for d in _don_cua_chuyen(db, c.id)]) if c.trang_thai == "DANG_CHAY" else set()
    ra["don_them"] = [
        {"don_id": d.id, "ma_don": d.ma_don, "trang_thai": d.trang_thai}
        for d in _don_cua_chuyen(db, c.id)
        if d.id in don_them
    ]
    o = vi_tri(db, c) if c.trang_thai == "DANG_CHAY" else None
    if o is None:
        return ra | {"don": []}
    ctx = _ctx(db, c, o)
    t = diem_dung.tai_hien_tai(db, c)
    trong = min(t["con_nhan_kg"] / ctx.xe.tai_trong_kg, t["con_nhan_m3"] / ctx.xe.the_tich_m3) * 100
    return ra | {
        "kho": ctx.nc.ten_nut[o.nut_id],
        "dang_o_kho": o.toi_luc is not None,
        "giao_cho": ctx.giao_cho,
        "khong_nen_ghe": trong < Decimal(cau_hinh.lay(db, "CFG-26")),
        "cho_toi": cho_toi(db, c, o),
        "don": _goi_y(db, ctx),
    }


def them(db: Session, chuyen_id: int, don_id: int, ly_do: str | None, nguoi: NguoiDung) -> None:
    """POST them-don: khóa chuyến rồi kiểm lại lúc bấm (BR-99: hai Điều phối cùng thêm, người sau báo lỗi)."""
    c = _khoa(db, chuyen_id)
    o = _o(db, c)
    d = db.get(DonHang, don_id, with_for_update=True)
    if d is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy đơn", 404)
    ctx = _ctx(db, c, o, khoa=True)
    x = _xet(ctx, d)
    if "loi" in x:
        raise LoiNghiepVu("BR-79", x["loi"], 422)
    if x["chi_xem"]:
        cau = f"Kho {ctx.nc.ten_nut[o.nut_id]} còn đơn giao chưa xử lý ({', '.join(ctx.giao_cho)}): giao xong mới thêm"
        raise LoiNghiepVu("BR-80", cau, 422)
    if x["canh_bao"] and not ly_do:
        raise LoiNghiepVu(
            "BR-82",
            "Thêm đơn làm đơn khác có thể trễ hạn, ghi lý do",
            422,
            chi_tiet=[{"ma": "BR-82", "thong_diep": cb} for cb in x["canh_bao"]],
        )
    g = service.ghep_moi(c, d)
    for p in x["_ke_hoach"]:
        if p.don.id == d.id:
            setattr(g, "eta_lay_ke_hoach" if p.viec == "LAY" else "eta_giao_ke_hoach", p.eta)
    db.add(g)
    service._doi_trang_thai(db, [d], "DA_GHEP", nguoi, THEM + (f": {ly_do}" if ly_do else ""))
    dong_bo(db, c)
    try:
        db.commit()
    except IntegrityError:  # chỉ mục unique một ghép hiệu lực mỗi đơn
        db.rollback()
        raise LoiNghiepVu("BR-07", "Đơn vừa được ghép vào chuyến khác, tải lại gợi ý", 409) from None


def go(db: Session, chuyen_id: int, don_id: int, nguoi: NguoiDung) -> None:
    """BR-99: gỡ đơn thêm khi chưa lấy; đã lấy lên xe thì không gỡ."""
    c = _khoa(db, chuyen_id)
    d = next((x for x in _don_cua_chuyen(db, c.id, khoa=True) if x.id == don_id), None)
    if d is None or d.id not in la_don_them(db, [d.id]):
        raise LoiNghiepVu("BR-99", "Chỉ gỡ được đơn đã thêm khi xe đang chạy", 422)
    if d.trang_thai != "DA_GHEP":
        raise LoiNghiepVu("BR-99", f"Đơn {d.ma_don} đã lấy lên xe, không gỡ được", 422)
    db.query(Ghep).filter(Ghep.chuyen_id == c.id, Ghep.hieu_luc, Ghep.don_hang_id == d.id).update({"hieu_luc": False})
    service._doi_trang_thai(db, [d], "CHO_GHEP", nguoi, "Gỡ đơn thêm khi xe đang chạy")
    dong_bo(db, c)
    db.commit()


def khong_them(db: Session, chuyen_id: int) -> None:
    """BR-80: Điều phối bấm "Không thêm" thì xe được rời ngay."""
    c = _khoa(db, chuyen_id)
    p = diem_dung.dang_dung(db, c.id)
    if p is None:
        raise LoiNghiepVu("BR-80", "Xe chưa ở kho nào", 422)
    p.khong_them_luc = diem_dung.bay_gio()
    db.commit()
