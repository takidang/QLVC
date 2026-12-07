"""Story D4 PR B: sửa giờ lái thật (BR-83), nhận / nghỉ sau chuyến (BR-85), từ chối chuyến (BR-87), xe chờ và hàng chờ
chiều về (BR-101). Gợi ý tài xế cũ (BR-86) và chặn người đang nghỉ nằm ở bộ lọc tài xế (`service._ds_tai_xe`)."""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.nhan_nghi import CHAY_TIEP, CHO_TRA_LOI, con_hoi
from app.domain.vi_tri import dinh_muc_chuyen
from app.loi import LoiNghiepVu
from app.models import Chuyen, DonHang, LichSuTrangThai, NguoiDung, Nut, TaiXe, TuChoiChuyen, Tuyen, TuyenNut, Xe
from app.modules.chuyen import service, vi_tri
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.thoi_gian import GIO_VN, bay_gio

CHUA_CHAY = ("LAP", "DA_CHOT")


def _gio(t: datetime) -> str:
    return t.astimezone(GIO_VN).strftime("%H:%M %d/%m")


def _ghi(db: Session, doi_tuong: str, id_: int, tu: str | None, sang: str, ly_do: str, nguoi: NguoiDung) -> None:
    db.add(LichSuTrangThai(doi_tuong=doi_tuong, doi_tuong_id=id_, tu=tu, sang=sang, ly_do=ly_do[:300], nguoi=nguoi.id))


def _tai_xe_cua(db: Session, nd: NguoiDung) -> TaiXe:
    tx = db.scalar(select(TaiXe).where(TaiXe.nguoi_dung_id == nd.id))
    if tx is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tài xế", 404)
    return tx


# ---------- BR-83: Điều phối sửa giờ lái thật ----------


def sua_gio_lai(db: Session, chuyen_id: int, phut: int, ly_do: str, nguoi: NguoiDung) -> dict:
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.ket_thuc_thuc_te is None or c.khoi_hanh_thuc_te is None:
        raise LoiNghiepVu("BR-83", f"Chuyến {c.ma_chuyen} chưa xong, chưa có giờ lái thật để sửa")
    if not ly_do.strip():
        raise LoiNghiepVu("BR-83", "Sửa giờ lái thật phải có lý do")
    cu = service.gio_lai_that(db, c)["tinh"]
    c.phut_lai_sua = phut
    _ghi(db, "CHUYEN", c.id, c.trang_thai, c.trang_thai, f"BR-83 sửa giờ lái thật {cu:g}′ → {phut}′: {ly_do}", nguoi)
    db.commit()
    return service.chi_tiet(db, c.id)


# ---------- BR-85: nhận / nghỉ ----------


def trang_thai_toi(db: Session, nd: NguoiDung) -> dict:
    """Màn tài xế: trạng thái nhận chuyến và câu hỏi "chạy tiếp hay nghỉ" nếu còn hạn trả lời."""
    tx = _tai_xe_cua(db, nd)
    st, c = service.trang_thai_nhan(db, tx.id)
    hoi = None
    if st == CHO_TRA_LOI:
        han = c.ket_thuc_thuc_te + timedelta(minutes=int(cau_hinh.lay(db, "CFG-20")))
        hoi = {"chuyen_id": c.id, "ma_chuyen": c.ma_chuyen, "han": han}
    nghi_den = None
    if st == "NGHI":
        nghi_den = c.ket_thuc_thuc_te + timedelta(hours=int(cau_hinh.lay(db, "CFG-32")))
    return {"trang_thai": st, "hoi": hoi, "nghi_den": nghi_den}


def tra_loi(db: Session, nd: NguoiDung, chuyen_id: int, chay_tiep: bool) -> dict:
    """Tài xế trả lời sau chuyến vừa xong: trong CFG-20 phút, chỉ một lần, chuyến xong gần nhất của chính mình."""
    tx = _tai_xe_cua(db, nd)
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    cuoi = service.chuyen_xong_cuoi(db, tx.id, bay_gio())
    if c is None or c.tai_xe_id != tx.id or cuoi is None or cuoi.id != c.id:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến vừa xong để trả lời", 404)
    if c.tiep_tuc is not None:
        raise LoiNghiepVu("BR-85", "Đã trả lời cho chuyến này", 409)
    if service.het_gio_lai(db, c):
        raise LoiNghiepVu("BR-85", "Đã hết giờ lái trong 24 giờ (BR-18), phải nghỉ")
    if not con_hoi(c.ket_thuc_thuc_te, bay_gio(), int(cau_hinh.lay(db, "CFG-20"))):
        raise LoiNghiepVu("BR-85", 'Quá hạn trả lời, đã coi là nghỉ; muốn nhận chuyến thì bấm "Sẵn sàng"')
    c.tiep_tuc, c.tiep_tuc_luc = (CHAY_TIEP if chay_tiep else "NGHI"), bay_gio()
    db.commit()
    return trang_thai_toi(db, nd)


def san_sang(db: Session, tai_xe_id: int, nguoi: NguoiDung, qua_dien_thoai: bool) -> None:
    """Hết nghỉ: tài xế bấm, hoặc Điều phối bấm hộ (ghi "qua điện thoại")."""
    tx = db.get(TaiXe, tai_xe_id, with_for_update=True)
    if tx is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy tài xế", 404)
    tx.san_sang_luc = bay_gio()
    ghi = "Sẵn sàng nhận chuyến" + (" (qua điện thoại)" if qua_dien_thoai else "")
    _ghi(db, "TAI_XE", tx.id, None, "SAN_SANG", ghi, nguoi)
    db.commit()


def san_sang_toi(db: Session, nd: NguoiDung) -> dict:
    san_sang(db, _tai_xe_cua(db, nd).id, nd, False)
    return trang_thai_toi(db, nd)


# ---------- BR-87: từ chối chuyến ----------


def _tu_choi_cho(db: Session, chuyen_id: int) -> TuChoiChuyen | None:
    return db.scalar(select(TuChoiChuyen).where(TuChoiChuyen.chuyen_id == chuyen_id, TuChoiChuyen.ket_qua.is_(None)))


def ghi_tu_choi(db: Session, c: Chuyen, ly_do: str, nguoi: NguoiDung, qua_dien_thoai: bool) -> None:
    if c.trang_thai not in CHUA_CHAY:
        raise LoiNghiepVu("BR-87", f"Chuyến {c.ma_chuyen} đã chạy hoặc đã xong, không từ chối được")
    if not ly_do.strip():
        raise LoiNghiepVu("BR-87", "Từ chối chuyến phải có lý do chính đáng (ốm, mệt…)")
    db.add(
        TuChoiChuyen(
            chuyen_id=c.id, tai_xe_id=c.tai_xe_id, ly_do=ly_do, qua_dien_thoai=qua_dien_thoai, nguoi_ghi=nguoi.id
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise LoiNghiepVu("BR-87", "Chuyến đã có một lần từ chối đang chờ Điều phối xử lý", 409) from None


def tu_choi_ho(db: Session, chuyen_id: int, ly_do: str, nguoi: NguoiDung) -> dict:
    """Điều phối ghi hộ khi tài xế báo qua điện thoại."""
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    ghi_tu_choi(db, c, ly_do, nguoi, True)
    return service.chi_tiet(db, c.id)


def _xu_ly(db: Session, chuyen_id: int) -> tuple[Chuyen, TuChoiChuyen]:
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    t = _tu_choi_cho(db, c.id)
    if t is None:
        raise LoiNghiepVu("BR-87", f"Chuyến {c.ma_chuyen} không có lần từ chối nào đang chờ", 409)
    if c.trang_thai not in CHUA_CHAY:
        raise LoiNghiepVu("BR-87", f"Chuyến {c.ma_chuyen} đã chạy, không đổi tài xế được")
    return c, t


def xac_nhan_tu_choi(db: Session, chuyen_id: int, tai_xe_id: int, nguoi: NguoiDung) -> dict:
    """Quyết định 13 (Kiệt 07/12): xác nhận kèm tài xế thay, qua đủ bộ lọc (BR-14…18, 75, 84, 87), cả khi đã chốt.
    Không ai đạt thì Điều phối dời / hủy chuyến (xe chờ, BR-101)."""
    c, t = _xu_ly(db, chuyen_id)
    if tai_xe_id == c.tai_xe_id:
        raise LoiNghiepVu("BR-87", "Chọn tài xế khác người đã từ chối")
    vp = service.xet_doi_tai_xe(db, c, tai_xe_id)
    if vp:
        raise LoiNghiepVu(vp[0]["ma"], "Tài xế thay không đạt điều kiện", chi_tiet=vp)
    t.ket_qua, t.xu_ly_luc, t.nguoi_xu_ly, t.tai_xe_thay_id = "CHAP_NHAN", bay_gio(), nguoi.id, tai_xe_id
    c.tai_xe_id = tai_xe_id
    _ghi(db, "CHUYEN", c.id, c.trang_thai, c.trang_thai, f"BR-87 đổi tài xế vì từ chối: {t.ly_do}", nguoi)
    db.commit()
    return service.chi_tiet(db, c.id)


def bac_tu_choi(db: Session, chuyen_id: int, nguoi: NguoiDung) -> dict:
    """Điều phối không chấp nhận lý do: tài xế giữ chuyến."""
    c, t = _xu_ly(db, chuyen_id)
    t.ket_qua, t.xu_ly_luc, t.nguoi_xu_ly = "BAC", bay_gio(), nguoi.id
    db.commit()
    return service.chi_tiet(db, c.id)


# ---------- BR-101: xe chờ, hàng chờ chiều về ----------


def _don_cho_o(db: Session, nut_id: int) -> int:
    """Đơn chờ ghép đang nằm ở kho (kho gửi, hoặc kho đang giữ hàng sau sự cố / thất bại)."""
    return db.scalar(
        select(func.count()).where(
            DonHang.trang_thai == "CHO_GHEP", func.coalesce(DonHang.nut_giu_id, DonHang.nut_lay_id) == nut_id
        )
    )


def xe_cho(db: Session) -> list[dict]:
    """BR-101: xe đang đứng ở kho, không có chuyến đang chạy hay sắp chạy. Chỉ hiện số liệu (chờ bao lâu, hàng ở kho
    này và kho gần, chi phí chạy rỗng), không đặt mốc giờ – Điều phối tự quyết."""
    now = bay_gio()
    buoc = int(cau_hinh.lay(db, "CFG-06"))
    ra = []
    for x in db.scalars(select(Xe).where(Xe.trang_thai == "HOAT_DONG").order_by(Xe.bien_so)):
        con = db.scalar(
            select(Chuyen.id).where(Chuyen.xe_id == x.id, Chuyen.trang_thai.in_((*CHUA_CHAY, "DANG_CHAY"))).limit(1)
        )
        if con is not None:
            continue
        noi = vi_tri.vi_tri(db, "XE", x.id, now)
        if noi.nut_id is None:
            continue  # ở bãi / chưa rõ: không phải xe chờ ở kho
        xong = db.scalar(
            select(func.max(Chuyen.ket_thuc_thuc_te)).where(Chuyen.xe_id == x.id, Chuyen.ket_thuc_thuc_te.is_not(None))
        )
        kho_gan = []
        for t in db.scalars(select(Tuyen).where(Tuyen.trang_thai == "HOAT_DONG").order_by(Tuyen.ma)):
            nut = db.execute(
                select(TuyenNut.nut_id, TuyenNut.km_tu_diem_dau)
                .where(TuyenNut.tuyen_id == t.id)
                .order_by(TuyenNut.thu_tu)
            ).all()
            if not nut or nut[0][0] != noi.nut_id:
                continue
            km = nut[-1][1]
            dm = dinh_muc_chuyen(t.dm_dau, t.dm_cau_duong, t.dm_boc_xep, km, km, 0, False, buoc)
            kho_gan.append(
                {
                    "tuyen": t.ma,
                    "kho": db.scalar(select(Nut.ten).where(Nut.id == nut[-1][0])),
                    "don_cho": _don_cho_o(db, nut[-1][0]),
                    "chi_phi_chay_rong": dm.dau + dm.cau_duong + dm.boc_xep,
                }
            )
        ra.append(
            {
                "xe_id": x.id,
                "bien_so": x.bien_so,
                "kho": vi_tri.ten_noi(db, noi),
                "cho_tu": xong,
                "phut_cho": int((now - xong).total_seconds() // 60) if xong else None,
                "don_cho_tai_kho": _don_cho_o(db, noi.nut_id),
                "kho_gan": kho_gan,
            }
        )
    return ra
