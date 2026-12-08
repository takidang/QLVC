"""UC-22 xử lý đơn thất bại (BR-36): giao lại (BR-37, 69), kho nhận lại / vẫn từ chối (D6 BR-89), trả hàng bằng
chuyến đúng chiều (D6 BR-90). Hủy ở `sua_huy.huy`.

"Đã lấy hàng" = có lượt quét `LAY` ở bất kỳ lần ghép nào (quyết định 1), không suy từ trạng thái.
Giao không được thì hàng dỡ ngay tại kho (D6 BR-88): ghép hết hiệu lực lúc quét nên xử lý được ngay.
"""

from datetime import timedelta

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, aliased

from app import luu_tru
from app.domain.cuoc import kiem_br31_don_hop_le
from app.loi import LoiNghiepVu
from app.models import (
    Chuyen,
    DoanhThuGhiSau,
    DonHang,
    Ghep,
    LichSuTrangThai,
    LuotQuet,
    LyDo,
    NguoiDung,
    Nut,
    QuyetToan,
    Tep,
    Tuyen,
    TuyenNut,
)
from app.modules.chuyen.service import _doi_trang_thai
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.modules.don import service
from app.modules.don.schemas import GhepLaiVao
from app.thoi_gian import bay_gio


def _quet_cua(don_id: int):
    return select(LuotQuet).join(Ghep, Ghep.id == LuotQuet.ghep_id).where(Ghep.don_hang_id == don_id)


def da_lay(db: Session, don_id: int) -> bool:
    return db.scalar(select(exists(_quet_cua(don_id).where(LuotQuet.loai == "LAY"))))


def so_lan_giao_tb_khach(db: Session, don_id: int) -> int:
    """D6 BR-37: mọi lần giao không được, phía `KHACH` hoặc `VAN_CHUYEN`, cộng số lần kho vẫn từ chối khi Điều phối
    đề nghị nhận lại (BR-89). Sự cố xe và không lấy được thì không đếm."""
    q = (
        select(func.count())
        .select_from(LuotQuet)
        .join(Ghep, Ghep.id == LuotQuet.ghep_id)
        .join(LyDo, LyDo.id == LuotQuet.ly_do_id)
        .where(
            Ghep.don_hang_id == don_id,
            LuotQuet.loai == "GIAO_THAT_BAI",
            LyDo.phia.in_(("KHACH", "VAN_CHUYEN")),
        )
    )
    return db.scalar(q) + (db.scalar(select(DonHang.so_lan_kho_tu_choi).where(DonHang.id == don_id)) or 0)


def _kiem_br37(db: Session, d: DonHang, viec: str) -> None:
    nguong = int(cau_hinh.lay(db, "CFG-04"))
    if (so := so_lan_giao_tb_khach(db, d.id)) >= nguong:
        raise LoiNghiepVu(
            "BR-37",
            f"Đơn {d.ma_don} đã {so} lần giao không được (ngưỡng {nguong}), không {viec} được: chỉ còn trả hàng",
        )


def _kiem_tren_xe(d: DonHang, viec: str) -> None:
    """BR-69: hàng còn trên xe sự cố thì phải dỡ ở kho trước."""
    if d.xe_giu_id is not None:
        raise LoiNghiepVu("BR-69", f"Hàng đơn {d.ma_don} còn trên xe sự cố: dỡ ở kho trước rồi mới {viec}", 422)


def _con_ghep(db: Session, don_id: int) -> bool:
    return db.scalar(select(exists().where(Ghep.don_hang_id == don_id, Ghep.hieu_luc)))


def khoa_that_bai(db: Session, don_id: int, viec: str, ma_br: str = "BR-36") -> DonHang:
    """Khóa đơn THAT_BAI của chuyến đã kết thúc (ghép đã hết hiệu lực, BR-36)."""
    d = db.get(DonHang, don_id, with_for_update=True, populate_existing=True)
    if d is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy đơn hàng", 404)
    if d.trang_thai != "THAT_BAI":
        raise LoiNghiepVu(ma_br, f"Đơn {d.ma_don} không ở trạng thái Thất bại, không {viec} được", 409)
    if _con_ghep(db, d.id):
        raise LoiNghiepVu(ma_br, f"Đơn {d.ma_don} còn ở chuyến chưa kết thúc, chờ chuyến kết thúc rồi {viec}", 409)
    return d


def ghep_lai(db: Session, don_id: int, vao: GhepLaiVao, nguoi: NguoiDung) -> dict:
    d = khoa_that_bai(db, don_id, "ghép lại")
    _kiem_tren_xe(d, "giao lại")
    _kiem_br37(db, d, "giao lại")
    ly_do = "Ghép lại"
    if da_lay(db, d.id):
        if d.nut_giu_id is not None and vao.nut_giu_id not in (None, d.nut_giu_id):
            # BR-88: nơi giữ là kho đã ký giữ lúc dỡ, Điều phối không đổi được
            raise LoiNghiepVu("BR-69", f"Hàng đơn {d.ma_don} đang giữ ở kho khác kho đã chọn")
        nut_id = vao.nut_giu_id or d.nut_giu_id
        if nut_id is None:
            raise LoiNghiepVu("BR-69", f"Đơn {d.ma_don} đã lấy hàng: cần chọn kho đang giữ hàng")
        nut = db.get(Nut, nut_id)
        if nut is None:
            raise LoiNghiepVu("KHONG_TIM_THAY", f"Không tìm thấy kho {nut_id}", 404)
        if nut.id == d.nut_giao_id:  # BR-89: hàng đã ở kho nhận, không chuyến nào chở tiếp được
            raise LoiNghiepVu("BR-89", f"Hàng đơn {d.ma_don} đang ở kho nhận: dùng Kho nhận lại hoặc Trả hàng", 422)
        d.nut_giu_id = nut.id  # kho giữ thay kho gửi khi ghép (BR-69)
        ly_do = f"Ghép lại, giữ hàng tại kho {nut.ten}"
    elif vao.nut_giu_id is not None:
        raise LoiNghiepVu("BR-69", f"Đơn {d.ma_don} chưa lấy hàng, không có nơi giữ hàng")
    if vao.han_giao is not None:
        d.han_giao = vao.han_giao
        kiem_br31_don_hop_le(d.nut_lay_id, d.nut_giao_id, d.han_giao, bay_gio())
    _doi_trang_thai(db, [d], "CHO_GHEP", nguoi, ly_do)  # cước giữ nguyên (BR-69)
    db.commit()
    return service.lay(db, d.id)


def _co_tuyen_ve(db: Session, tu: int, toi: int) -> bool:
    """BR-90: có tuyến đang hoạt động đi qua kho giữ rồi tới kho gửi."""
    a, b = aliased(TuyenNut), aliased(TuyenNut)
    return db.scalar(
        select(
            exists()
            .where(a.tuyen_id == Tuyen.id, b.tuyen_id == Tuyen.id)
            .where(Tuyen.trang_thai == "HOAT_DONG", a.nut_id == tu, b.nut_id == toi, a.thu_tu < b.thu_tu)
        )
    )


HAN_DON_TRA = timedelta(days=365)  # BR-90: đơn trả không có hạn; hạn xa để đơn có hạn được ưu tiên ghép trước


def tra_hang(db: Session, don_id: int, ly_do: str | None, nguoi: NguoiDung) -> dict:
    """D6 BR-90 (quyết định 3): chính đơn gốc đổi chiều, lấy ở kho giữ, giao ở kho gửi, không thu thêm cước."""
    tt = db.scalar(select(DonHang.trang_thai).where(DonHang.id == don_id))
    if tt == "DA_LAY":  # khách đòi trả lúc hàng trên xe: xe vẫn giao tới kho nhận (BR-90)
        raise LoiNghiepVu("BR-90", "Hàng đang trên xe: xe vẫn giao tới kho nhận, xử lý trả sau khi kho từ chối", 422)
    d = khoa_that_bai(db, don_id, "trả hàng")
    if not da_lay(db, d.id):
        raise LoiNghiepVu("BR-36", f"Đơn {d.ma_don} chưa lấy hàng, không có gì để trả: ghép lại hoặc hủy")
    _kiem_tren_xe(d, "trả hàng")
    if d.nut_giu_id is None:
        raise LoiNghiepVu("BR-69", f"Đơn {d.ma_don} chưa có kho giữ hàng")
    if not _co_tuyen_ve(db, d.nut_giu_id, d.nut_lay_id):
        giu, gui = (db.scalar(select(Nut.ten).where(Nut.id == i)) for i in (d.nut_giu_id, d.nut_lay_id))
        raise LoiNghiepVu(
            "BR-90",
            f"Chưa có tuyến đi qua kho {giu} rồi tới kho {gui} để trả hàng: tạo tuyến về trước",
            422,
            chi_tiet=[{"ma": "BR-90", "goi_y": "TAO_TUYEN_VE", "nut_giu_id": d.nut_giu_id, "nut_gui_id": d.nut_lay_id}],
        )
    d.chieu_tra, d.nut_giao_goc_id, d.nut_giao_id = True, d.nut_giao_id, d.nut_lay_id
    d.han_giao = bay_gio() + HAN_DON_TRA
    _doi_trang_thai(db, [d], "CHO_GHEP", nguoi, ly_do or "Trả hàng về kho gửi")  # cước giữ, không sinh phải thu
    db.commit()
    return service.lay(db, d.id)


def _ghep_cho_toi(db: Session, d: DonHang) -> Ghep:
    """Lần ghép đã chở đơn tới kho nhận và bị từ chối (D6 BR-88): chuyến đó hưởng doanh thu khi kho nhận lại."""
    g = db.scalar(
        select(Ghep)
        .join(LuotQuet, LuotQuet.ghep_id == Ghep.id)
        .where(Ghep.don_hang_id == d.id, LuotQuet.loai == "GIAO_THAT_BAI")
        .order_by(Ghep.id.desc())
        .limit(1)
    )
    if g is None or d.nut_giu_id != d.nut_giao_id or d.chieu_tra:
        raise LoiNghiepVu("BR-89", f"Hàng đơn {d.ma_don} không ở kho nhận, ghép chuyến chở tới kho nhận", 422)
    return g


def kho_nhan_lai(
    db: Session, don_id: int, anh: list[bytes], chu_ky: bytes | None, ten_nguoi_nhan: str | None, nd: NguoiDung
) -> dict:
    """D6 BR-89: hàng ở kho nhận, Điều phối ghi kho nhận lại → DA_GIAO, doanh thu cho chuyến đã chở tới (BR-50).
    Chuyến đó đã quyết toán thì số khóa giữ nguyên, thêm một dòng doanh thu ghi sau (BR-113)."""
    from app.modules.quet.service import _sinh_phai_thu  # tránh vòng import

    d = khoa_that_bai(db, don_id, "ghi kho nhận lại")
    g = _ghep_cho_toi(db, d)
    _kiem_br37(db, d, "đề nghị kho nhận lại")
    ten = (ten_nguoi_nhan or "").strip()
    if not anh and not chu_ky:
        raise LoiNghiepVu("BR-89", "Kho nhận lại cần ảnh biên nhận hoặc chữ ký", 422)
    if not ten:
        raise LoiNghiepVu("BR-89", "Kho nhận lại cần tên người nhận", 422)
    duoi = [luu_tru.kiem_anh(a) for a in anh]
    if chu_ky is not None and luu_tru.kiem_anh(chu_ky) != ".png":
        raise LoiNghiepVu("ANH_SAI_LOAI", "Chữ ký phải là ảnh PNG", 400)
    # Review #138: khóa chuyến như quyết toán (FOR UPDATE): hai việc cùng lúc thì việc sau thấy kết quả việc trước,
    # đơn không lọt cả số khóa sổ lẫn doanh thu ghi sau
    c = db.get(Chuyen, g.chuyen_id, with_for_update=True, populate_existing=True)
    da_ghi: list[str] = []
    try:
        # Bằng chứng giao lưu như một lượt giao của chuyến đã chở tới (công nợ đọc ảnh, chữ ký từ đây);
        # người ghi là Điều phối, có ở lịch sử trạng thái
        lq = LuotQuet(ghep_id=g.id, tai_xe_id=c.tai_xe_id, loai="GIAO", thieu_gps=False, ten_nguoi_nhan=ten)
        db.add(lq)
        db.flush()
        tep = [(a, du, "ANH") for a, du in zip(anh, duoi, strict=True)] + (
            [(chu_ky, ".png", "CHU_KY")] if chu_ky else []
        )
        for du_lieu, du, loai_tep in tep:
            da_ghi.append(luu_tru.luu(du_lieu, du))
            db.add(Tep(luot_quet_id=lq.id, loai=loai_tep, duong_dan=da_ghi[-1], kich_thuoc=len(du_lieu)))
        g.ket_qua = "DA_GIAO"
        d.nut_giu_id = None
        _doi_trang_thai(db, [d], "DA_GIAO", nd, f"Kho nhận lại, người nhận {ten}")
        _sinh_phai_thu(db, d, nd)  # BR-56: kể cả kho nhận lại
        if db.scalar(select(exists().where(QuyetToan.chuyen_id == c.id))):
            db.add(
                DoanhThuGhiSau(don_hang_id=d.id, chuyen_id=c.id, so_tien=d.cuoc_tinh, ngay_giao=bay_gio(), nguoi=nd.id)
            )
        db.commit()
    except Exception:
        db.rollback()
        for ten_tep in da_ghi:
            luu_tru.xoa(ten_tep)
        raise
    return service.lay(db, d.id)


def kho_van_tu_choi(db: Session, don_id: int, ly_do: str, nd: NguoiDung) -> dict:
    """D6 BR-37, 89: Điều phối đề nghị kho nhận lại mà kho vẫn từ chối: ghi lý do, đếm một lần."""
    d = khoa_that_bai(db, don_id, "đề nghị kho nhận lại")
    _ghep_cho_toi(db, d)
    _kiem_br37(db, d, "đề nghị kho nhận lại")
    d.so_lan_kho_tu_choi += 1
    db.add(
        LichSuTrangThai(
            doi_tuong="DON",
            doi_tuong_id=d.id,
            tu="THAT_BAI",
            sang="THAT_BAI",
            ly_do=f"Kho vẫn từ chối: {ly_do}",
            nguoi=nd.id,
        )
    )
    db.commit()
    return service.lay(db, d.id)


def can_xu_ly(db: Session) -> list[dict]:
    """Đơn THAT_BAI kèm thông tin để chọn cách xử lý (UC-22 bước 1)."""
    nguong = int(cau_hinh.lay(db, "CFG-04"))
    dong = db.execute(service.truy_van_don().where(DonHang.trang_thai == "THAT_BAI").order_by(DonHang.id)).all()
    ra = []
    for d in dong:
        don_id = d[0].id
        # Lý do của lần vào THAT_BAI gần nhất: quét thất bại ghi tên lý do, kết thúc do sự cố ghi "Sự cố xe: …"
        cuoi = db.scalar(
            select(LichSuTrangThai.ly_do)
            .where(
                LichSuTrangThai.doi_tuong == "DON",
                LichSuTrangThai.doi_tuong_id == don_id,
                LichSuTrangThai.sang == "THAT_BAI",
            )
            .order_by(LichSuTrangThai.id.desc())
            .limit(1)
        ) or db.scalar(
            _quet_cua(don_id)
            .with_only_columns(LyDo.ten)
            .join(LyDo, LyDo.id == LuotQuet.ly_do_id)
            .order_by(LuotQuet.id.desc())
            .limit(1)
        )
        ra.append(
            service.ra_don(d)
            | {
                "da_lay": da_lay(db, don_id),
                "o_kho_nhan": d[0].nut_giu_id is not None and d[0].nut_giu_id == d[0].nut_giao_id,
                "tren_xe_su_co": d[0].xe_giu_id is not None,
                "so_lan_giao_tb_khach": so_lan_giao_tb_khach(db, don_id),
                "nguong": nguong,
                "ly_do_cuoi": cuoi,
                "cho_chuyen_xong": _con_ghep(db, don_id),
            }
        )
    return ra
