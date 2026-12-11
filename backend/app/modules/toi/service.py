"""Trang tài xế: chuyến được giao, lịch trình (UC-17); bắt đầu / kết thúc chuyến (UC-18). Chỉ chuyến của mình."""

from datetime import datetime, timedelta

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app import luu_tru
from app.domain.chuyen import TaiXeXet, XeXet, xet_tai_xe, xet_xe
from app.domain.lich_trinh import lich_trinh, tren_tuyen
from app.loi import LoiNghiepVu
from app.models import Chuyen, DonHang, Ghep, LichSuTrangThai, LuotQuet, NguoiDung, PhuXe, TaiXe, Tep, Xe
from app.modules.chuyen import diem_dung, nhan_nghi, vi_tri
from app.modules.chuyen.service import (
    chang_da_dong,
    don_ghep,
    ngu_canh,
    ra_chuyen,
    truy_van_chuyen,
    tu_choi_dang_cho,
    xet_bat_dau,
)
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.modules.don.service import truy_van_don
from app.phan_trang import PhanTrang
from app.thoi_gian import GIO_VN, bay_gio

# Từ DA_CHOT trở đi; LAP (Điều phối còn sửa) và HUY không bao giờ hiện (quyết định UC-17 số 1)
NHOM = {"can_lam": ("DA_CHOT", "DANG_CHAY"), "da_xong": ("HOAN_THANH", "DA_QUYET_TOAN")}
THAY_DUOC = NHOM["can_lam"] + NHOM["da_xong"]

# Đơn của chuyến: ghép hiệu lực, cộng đơn đã có kết quả (đơn thất bại bị gỡ hiệu lực khi kết thúc, BR-36)
_DON_CUA_CHUYEN = or_(Ghep.hieu_luc, Ghep.ket_qua.is_not(None))


def _tai_xe_id(db: Session, nd: NguoiDung) -> int | None:
    return db.scalar(select(TaiXe.id).where(TaiXe.nguoi_dung_id == nd.id))


def danh_sach(db: Session, nd: NguoiDung, nhom: str, pt: PhanTrang) -> tuple[list[dict], int]:
    so_don = (
        select(func.count()).where(Ghep.chuyen_id == Chuyen.id, _DON_CUA_CHUYEN).correlate(Chuyen).scalar_subquery()
    )
    loc = truy_van_chuyen().where(Chuyen.tai_xe_id == _tai_xe_id(db, nd), Chuyen.trang_thai.in_(NHOM[nhom]))
    tong = db.scalar(select(func.count()).select_from(loc.subquery()))
    if nhom == "can_lam":  # chuyến đang chạy lên đầu, rồi chuyến sắp chạy sớm trước
        thu_tu = (case((Chuyen.trang_thai == "DANG_CHAY", 0), else_=1), Chuyen.khoi_hanh_du_kien, Chuyen.id)
    else:
        thu_tu = (Chuyen.khoi_hanh_du_kien.desc(), Chuyen.id.desc())
    dong = db.execute(loc.add_columns(so_don).order_by(*thu_tu).offset(pt.bo_qua).limit(pt.so_dong))
    return [ra_chuyen(d[:-1]) | {"so_don": d[-1]} for d in dong], tong


def _chuyen_cua_toi(db: Session, nd: NguoiDung, chuyen_id: int, khoa: bool = False) -> Chuyen:
    c = db.get(Chuyen, chuyen_id, with_for_update=khoa)
    # Chuyến người khác, chuyến LAP/HUY, id không có: cùng một 404, không lộ chuyến có tồn tại (BR-58, IDOR)
    if c is None or c.tai_xe_id != _tai_xe_id(db, nd) or c.trang_thai not in THAY_DUOC:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    return c


def tu_choi(db: Session, nd: NguoiDung, chuyen_id: int, ly_do: str) -> None:
    """BR-87: tài xế từ chối chuyến của mình chưa chạy. Chỉ thấy chuyến từ Đã chốt (BR-58), nên chuyến Đang lập thì
    Điều phối ghi hộ."""
    nhan_nghi.ghi_tu_choi(db, _chuyen_cua_toi(db, nd, chuyen_id, khoa=True), ly_do, nd, False)


def chi_tiet(db: Session, nd: NguoiDung, chuyen_id: int) -> dict:
    c = _chuyen_cua_toi(db, nd, chuyen_id)

    dong = db.execute(
        truy_van_don()
        .add_columns(Ghep.hieu_luc, Ghep.ket_qua, Ghep.eta_lay_ke_hoach, Ghep.eta_giao_ke_hoach)
        .join(Ghep, Ghep.don_hang_id == DonHang.id)
        .where(Ghep.chuyen_id == chuyen_id, _DON_CUA_CHUYEN)
        .order_by(DonHang.id)
    ).all()
    don = {d.id: d for d, *_ in dong}
    ten_khach = {d.id: k for d, k, *_ in dong}
    # Ghép đã đóng: kết quả trên chính chuyến này, không theo đơn hiện tại (review #138: đơn có thể đã trả hàng)
    ket_qua = {d.id: kq for d, *_, hl, kq, _, _ in dong if not hl and kq}
    # Giờ dự kiến: ETA kế hoạch lưu lúc chốt (BR-71); chưa lưu thì tính theo lịch trình hiện tại (quyết định số 4)
    eta_kh = {(d.id, "LAY"): lay for d, *_, lay, _ in dong} | {(d.id, "GIAO"): giao for d, *_, giao in dong}
    # Đơn đã quét lấy trong chính chuyến này: điểm Lấy của đơn giao thất bại vẫn là "Đã lấy" (góp ý #21).
    # Đếm theo chuyến, không theo đơn: đơn ghép lại (BR-69) có thể đã lấy ở chuyến trước
    da_lay = set(
        db.scalars(
            select(Ghep.don_hang_id)
            .join(LuotQuet, LuotQuet.ghep_id == Ghep.id)
            .where(Ghep.chuyen_id == chuyen_id, LuotQuet.loai == "LAY")
        )
    )
    nc = ngu_canh(db, c)
    chang = chang_da_dong(db, chuyen_id)
    dg = tren_tuyen([don_ghep(d, chang) for d in don.values()], nc.thu_tu)
    diem = lich_trinh(c.khoi_hanh_du_kien, nc.thu_tu, nc.phut, dg, nc.ts)

    def ra_diem(i: int, p) -> dict:
        d = don[p.don.id]
        # D6 BR-90: lần ghép chở đơn trả về kho gửi (không theo cờ hiện tại: chuyến đi của đơn đó giữ như cũ).
        # Đơn trả nhận ở kho giữ (kho nhận cũ), giao cho người gửi: đảo người liên hệ (kiểm thử 08/12 mục 3)
        tra = d.chieu_tra and p.don.nut_giao == d.nut_lay_id
        lay = (p.viec == "LAY") != tra
        return {
            "thu_tu": i,
            "nut": nc.ten_nut[p.nut],
            "viec": p.viec,
            "eta": eta_kh[(d.id, p.viec)] or p.eta,
            "roi": p.roi,
            "phut_dung": p.phut_dung,
            "don_id": d.id,
            "ma_don": d.ma_don,
            "ten_khach": ten_khach[d.id],
            "mo_ta": d.mo_ta,
            "kg": d.kg,
            "m3": d.m3,
            "so_kien": d.so_kien,
            "trang_thai_don": ket_qua.get(d.id, d.trang_thai),
            "da_lay": d.id in da_lay,
            "nguoi_lien_he": d.nguoi_lien_he_lay if lay else d.nguoi_nhan,
            "sdt": d.sdt_lay if lay else d.sdt_nhan,
            # Đơn đã thành đơn trả: hạn hiện tại là của chuyến về (BR-90), không phải hạn của chuyến đi này
            "han_giao": None if d.chieu_tra and not tra else d.han_giao,
            "tra_hang": tra,
        }

    goc = ra_chuyen(db.execute(truy_van_chuyen().where(Chuyen.id == chuyen_id)).one())
    return goc | {
        "so_don": len(don),
        "luong_tai_xe_chot": c.luong_tai_xe_chot,
        "lich_trinh": [ra_diem(i, p) for i, p in enumerate(diem, start=1)],
        "diem_dung": diem_dung.ra_diem(db, c),
        "tu_choi_cho": tu_choi_dang_cho(db, c.id) is not None,  # BR-87: đã gửi, chờ Điều phối
        "tai_hien_tai": diem_dung.tai_hien_tai(db, c) if c.trang_thai == "DANG_CHAY" else None,
        **_phu_xe(db, c),
    }


def _phu_xe(db: Session, c: Chuyen) -> dict:
    """D5: phụ xe đi cùng; rời giữa đường (BR-107) thì không hiện nữa."""
    px = db.get(PhuXe, c.phu_xe_id) if c.phu_xe_id is not None and c.phu_xe_roi_luc is None else None
    return {"ten_phu_xe": px.ho_ten if px else None, "sdt_phu_xe": px.sdt if px else None}


# ---------- UC-18: bắt đầu / kết thúc chuyến ----------


def _can_trang_thai(c: Chuyen, can: str, viec: str) -> None:
    if c.trang_thai != can:
        raise LoiNghiepVu("SAI_TRANG_THAI", f"Chuyến {c.ma_chuyen} đang {c.trang_thai}, không {viec} được", 409)


def _chuyen_trang_thai(db: Session, c: Chuyen, nd: NguoiDung, sang: str, anh: bytes, duoi: str, loai: str) -> None:
    """Ghi ảnh đồng hồ và đổi trạng thái trong cùng giao dịch; CSDL lỗi thì xóa file vừa ghi (không để ảnh mồ côi)."""
    ten = luu_tru.luu(anh, duoi)
    try:
        db.add(Tep(chuyen_id=c.id, loai=loai, duong_dan=ten, kich_thuoc=len(anh)))
        db.add(LichSuTrangThai(doi_tuong="CHUYEN", doi_tuong_id=c.id, tu=c.trang_thai, sang=sang, nguoi=nd.id))
        c.trang_thai = sang
        db.commit()
    except Exception:
        db.rollback()
        luu_tru.xoa(ten)
        raise


def khung_bat_dau(db: Session, c: Chuyen, luc: datetime) -> None:
    """BR-26 (0.6): bắt đầu trong [dự kiến − CFG-33, dự kiến + CFG-34]; đi từ bãi tính theo giờ rời bãi. Ngoài khung
    thì cần Điều phối xác nhận trước (cờ `cho_bat_dau_ngoai_khung`)."""
    if c.cho_bat_dau_ngoai_khung:
        return
    b = vi_tri.bai(db)
    du_kien = vi_tri.bat_dau(c, b.phut_den_kho if b else 0)
    som, tre = int(cau_hinh.lay(db, "CFG-33")), int(cau_hinh.lay(db, "CFG-34"))
    if not du_kien - timedelta(minutes=som) <= luc <= du_kien + timedelta(minutes=tre):
        gio = du_kien.astimezone(GIO_VN).strftime("%H:%M %d/%m")
        raise LoiNghiepVu(
            "BR-26",
            f"Chuyến {c.ma_chuyen} dự kiến bắt đầu {gio}; chỉ bắt đầu được từ {som} phút trước tới {tre} phút sau, "
            "ngoài khung cần Điều phối xác nhận",
        )


def bat_dau(db: Session, nd: NguoiDung, chuyen_id: int, km: int, anh: bytes) -> None:
    duoi = luu_tru.kiem_anh(anh)
    c = _chuyen_cua_toi(db, nd, chuyen_id, khoa=True)  # bấm hai lần: lần sau đợi rồi thấy DANG_CHAY → 409
    _can_trang_thai(c, "DA_CHOT", "bắt đầu")
    luc = bay_gio()
    khung_bat_dau(db, c, luc)

    xe = db.get(Xe, c.xe_id, with_for_update=True)
    tx = db.get(TaiXe, c.tai_xe_id, with_for_update=True)
    # BR-26: xe và tài xế không có chuyến khác đang chạy (chuyến trước chạy trễ phải kết thúc trước)
    dang_chay = db.scalar(
        select(Chuyen)
        .where(
            Chuyen.id != c.id,
            Chuyen.trang_thai == "DANG_CHAY",
            or_(Chuyen.xe_id == c.xe_id, Chuyen.tai_xe_id == c.tai_xe_id),
        )
        .limit(1)
    )
    if dang_chay is not None:
        if dang_chay.xe_id == c.xe_id:
            tb = (
                f"Xe {xe.bien_so} đang chạy chuyến {dang_chay.ma_chuyen}: chờ chuyến đó kết thúc, "
                "hoặc báo Điều phối mở chốt để đổi xe"
            )
        else:
            tb = f"Bạn đang chạy chuyến {dang_chay.ma_chuyen}, kết thúc chuyến đó trước"
        raise LoiNghiepVu("BR-26", tb, 409)

    # Giấy tờ có thể hết hạn sau lúc lập chuyến: kiểm lại BR-11…15 bằng đúng hàm của UC-11
    ngay_ket_thuc = vi_tri.hoan_thanh(c).astimezone(GIO_VN).date()  # 0.6: hạn giấy tờ so với ngày hoàn thành
    vp = xet_xe(XeXet(xe.bien_so, xe.trang_thai, xe.han_dang_kiem, xe.han_bao_hiem), ngay_ket_thuc) + xet_tai_xe(
        TaiXeXet(nd.ho_ten, tx.trang_thai, tx.hang_gplx, tx.han_gplx), ngay_ket_thuc, xe.ktt_toan_bo_kg
    )
    vp += xet_bat_dau(db, c, xe, tx, nd.ho_ten, luc)  # vị trí, khoảng cách sau chuyến trước theo giờ thật
    if vp:
        raise LoiNghiepVu(vp[0]["ma"], "Không bắt đầu được chuyến, báo Điều phối", chi_tiet=vp)

    # BR-70: km chỉ tăng. Sàn = km đồng hồ của xe (cập nhật mỗi lần kết thúc) và km bắt đầu các chuyến trước
    # (chuyến kết thúc do sự cố không có km cuối – quyết định UC-18 số 3)
    km_truoc = db.scalar(select(func.max(Chuyen.km_bat_dau)).where(Chuyen.xe_id == xe.id, Chuyen.id != c.id))
    san = max(xe.km_dong_ho, km_truoc or 0)
    if km < san:
        raise LoiNghiepVu("BR-70", f"Km bắt đầu {km:,} nhỏ hơn km đã ghi của xe {xe.bien_so} ({san:,})")

    c.km_bat_dau, c.khoi_hanh_thuc_te = km, luc  # giờ máy chủ, không nhận giờ từ điện thoại
    diem_dung.tao(db, c)  # D3: mỗi kho có việc một điểm dừng, cùng giao dịch
    _chuyen_trang_thai(db, c, nd, "DANG_CHAY", anh, duoi, "ANH_KM_BAT_DAU")


def toi_kho(db: Session, nd: NguoiDung, chuyen_id: int, nut_id: int | None, gps: diem_dung.Gps) -> None:
    """D3 (BR-98, 73): "Đã tới kho" ở kho kế tiếp trong lộ trình."""
    c = _chuyen_cua_toi(db, nd, chuyen_id, khoa=True)  # bấm hai lần: lần sau đợi, thấy đã tới → 409
    _can_trang_thai(c, "DANG_CHAY", "báo tới kho")
    if nut_id is None:
        raise LoiNghiepVu("DU_LIEU_KHONG_HOP_LE", "Chọn kho đang tới", 400)
    diem_dung.toi_kho(db, c, nut_id, gps, nd)
    db.commit()


def roi_kho(db: Session, nd: NguoiDung, chuyen_id: int, gps: diem_dung.Gps) -> None:
    """D3 (BR-98): "Rời kho" khi mọi đơn của kho đã quét hoặc đã báo không lấy / giao được."""
    c = _chuyen_cua_toi(db, nd, chuyen_id, khoa=True)  # lượt quét giữ khóa đọc chuyến: rời kho đợi quét xong
    _can_trang_thai(c, "DANG_CHAY", "rời kho")
    diem_dung.roi_kho(db, c, gps)
    db.commit()


def ket_thuc(db: Session, nd: NguoiDung, chuyen_id: int, km: int, anh: bytes) -> None:
    duoi = luu_tru.kiem_anh(anh)
    c = _chuyen_cua_toi(db, nd, chuyen_id, khoa=True)
    _can_trang_thai(c, "DANG_CHAY", "kết thúc")

    ghep = db.execute(
        select(Ghep, DonHang.ma_don, DonHang.trang_thai)
        .join(DonHang, DonHang.id == Ghep.don_hang_id)
        .where(Ghep.chuyen_id == c.id, Ghep.hieu_luc)
        .order_by(DonHang.ma_don)
    ).all()
    con = [ma for _, ma, tt in ghep if tt not in ("DA_GIAO", "THAT_BAI", "TRA_HANG")]  # BR-28: xe phải trống
    if con:
        raise LoiNghiepVu(
            "BR-28",
            f"Còn {len(con)} đơn chưa giao hoặc báo thất bại: {', '.join(con)}",
            chi_tiet=[{"ma": "BR-28", "thong_diep": f"Đơn {ma} chưa có kết quả", "ma_don": ma} for ma in con],
        )
    if c.km_bat_dau is not None and km <= c.km_bat_dau:
        raise LoiNghiepVu("BR-70", f"Km kết thúc {km:,} phải lớn hơn km bắt đầu {c.km_bat_dau:,}")

    for g, _, tt in ghep:
        g.ket_qua = g.ket_qua or tt  # để lịch sử chuyến còn thấy đơn thất bại (quyết định UC-18 số 4)
        if tt == "THAT_BAI":
            g.hieu_luc = False  # BR-36: Điều phối ghép lại / trả hàng / hủy
    db.get(Xe, c.xe_id, with_for_update=True).km_dong_ho = km  # BR-70
    c.km_ket_thuc, c.ket_thuc_thuc_te = km, bay_gio()
    _chuyen_trang_thai(db, c, nd, "HOAN_THANH", anh, duoi, "ANH_KM_KET_THUC")
