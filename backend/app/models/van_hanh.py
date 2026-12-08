"""Vận hành: đơn, chuyến, ghép, lượt quét, sự cố, tệp (so-do.md mục 5, 6)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, luc_tao
from app.models.danh_muc import ToaDo

SoKg = Numeric(10, 2)


class DonHang(Base):
    __tablename__ = "don_hang"

    id: Mapped[int] = mapped_column(primary_key=True)
    ma_don: Mapped[str] = mapped_column(String(20), unique=True)  # in QR
    khach_hang_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id"))
    mo_ta: Mapped[str | None] = mapped_column(String(300))
    kg: Mapped[Decimal] = mapped_column(SoKg)
    m3: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    so_kien: Mapped[int]

    # 0.6 (story D2): đơn kho → kho; khách mang hàng tới kho gửi, người nhận tới kho nhận lấy hàng
    nut_lay_id: Mapped[int] = mapped_column(ForeignKey("nut.id"))  # kho gửi
    nguoi_lien_he_lay: Mapped[str | None] = mapped_column(String(100))  # người gửi
    sdt_lay: Mapped[str] = mapped_column(String(15))

    nut_giao_id: Mapped[int] = mapped_column(ForeignKey("nut.id"))  # kho nhận
    nguoi_nhan: Mapped[str] = mapped_column(String(100))
    sdt_nhan: Mapped[str] = mapped_column(String(15))
    han_giao: Mapped[datetime]  # hạn xe tới kho nhận

    # Nơi giữ hàng khi ghép lại đơn đã lấy (BR-69): kho đã ký giữ
    nut_giu_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))

    # Bản sao giá chốt lúc tạo đơn (BR-32)
    don_gia_chot: Mapped[int]
    cuoc_toi_thieu_chot: Mapped[int]
    he_so_quy_doi_chot: Mapped[int]
    lam_tron_chot: Mapped[int]
    kl_tinh_cuoc: Mapped[Decimal] = mapped_column(SoKg)
    cuoc_tinh: Mapped[int]

    trang_thai: Mapped[str] = mapped_column(String(20), default="CHO_GHEP")  # ST-O
    so_lan_giao_that_bai: Mapped[int] = mapped_column(default=0)  # BR-37
    # 0.6 (phần của Tài và việc chung)
    kho_nhan_hang_luc: Mapped[datetime | None]  # BR-112
    nguoi_nhan_tai_kho: Mapped[str | None] = mapped_column(String(100))
    chieu_tra: Mapped[bool] = mapped_column(default=False)  # BR-90: đơn đổi chiều chở về kho gửi
    nut_giao_goc_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))  # D6: kho nhận ban đầu của đơn trả
    so_lan_kho_tu_choi: Mapped[int] = mapped_column(default=0, server_default="0")  # D6 BR-37, 89: kho vẫn từ chối
    xe_giu_id: Mapped[int | None] = mapped_column(ForeignKey("xe.id"))  # hàng trên xe sự cố (BR-68, 69)
    tao_luc: Mapped[datetime] = luc_tao()


class Chuyen(Base):
    __tablename__ = "chuyen"
    # Chuyến tuyến bắt buộc có tuyến; chuyến điều xe không có (BR-77)
    __table_args__ = (CheckConstraint("loai <> 'TUYEN' OR tuyen_id IS NOT NULL", name="tuyen_theo_loai"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ma_chuyen: Mapped[str] = mapped_column(String(20), unique=True)
    loai: Mapped[str] = mapped_column(String(10), default="TUYEN", server_default="TUYEN")  # TUYEN|DIEU_XE
    tuyen_id: Mapped[int | None] = mapped_column(ForeignKey("tuyen.id"))
    nut_dau_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))  # BR-74: vị trí xe lúc khởi hành
    nut_cuoi_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))  # kho cuối chuyến; điều xe về bãi: trống
    tu_bai: Mapped[bool] = mapped_column(default=False, server_default="false")  # đi từ bãi (BR-26, 74)
    den_bai: Mapped[bool] = mapped_column(default=False, server_default="false")  # chuyến điều xe về bãi
    phut_du_kien: Mapped[int | None]  # chuyến điều xe (BR-77)
    km_du_kien: Mapped[int | None]
    nut_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))  # nơi dừng khi kết thúc do sự cố (BR-68)
    hoan_thanh_du_kien: Mapped[datetime | None]  # trước khoảng cách 30 phút / 2 giờ (BR-64, 76)
    cho_bat_dau_ngoai_khung: Mapped[bool] = mapped_column(default=False, server_default="false")  # BR-26
    xe_id: Mapped[int] = mapped_column(ForeignKey("xe.id"))  # BR-22: bắt buộc ngay khi lập
    tai_xe_id: Mapped[int] = mapped_column(ForeignKey("tai_xe.id"))
    phu_xe_id: Mapped[int | None] = mapped_column(ForeignKey("phu_xe.id"))  # D5 BR-105: tối đa 1
    phu_xe_roi_luc: Mapped[datetime | None]  # D5 BR-107: phụ xe rời giữa đường
    khoi_hanh_du_kien: Mapped[datetime]
    ket_thuc_du_kien: Mapped[datetime]  # BR-64
    khoi_hanh_thuc_te: Mapped[datetime | None]
    ket_thuc_thuc_te: Mapped[datetime | None]
    km_bat_dau: Mapped[int | None]  # BR-70
    km_ket_thuc: Mapped[int | None]
    # Định mức, lương chép từ tuyến lúc chốt (BR-71)
    dm_dau_chot: Mapped[int | None]
    dm_cau_duong_chot: Mapped[int | None]
    dm_boc_xep_chot: Mapped[int | None]
    luong_tai_xe_chot: Mapped[int | None]
    luong_phu_xe_chot: Mapped[int | None]  # D5 BR-106: chép từ tuyến lúc chốt khi có phụ xe
    chay_rong: Mapped[bool] = mapped_column(default=False)  # BR-23
    ket_thuc_bat_thuong: Mapped[bool] = mapped_column(default=False)  # BR-68
    ly_do_ket_thuc: Mapped[str | None] = mapped_column(String(300))
    dieu_phoi_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    trang_thai: Mapped[str] = mapped_column(String(20), default="LAP")  # ST-T
    # D4 PR B: Điều phối sửa giờ lái thật (BR-83, phút, lý do ghi lịch sử); tài xế trả lời sau chuyến (BR-85)
    phut_lai_sua: Mapped[int | None]
    tiep_tuc: Mapped[str | None] = mapped_column(String(10))  # CHAY_TIEP|NGHI
    tiep_tuc_luc: Mapped[datetime | None]
    tao_luc: Mapped[datetime] = luc_tao()


class TuChoiChuyen(Base):
    """BR-87: tài xế từ chối chuyến được xếp (có lý do); Điều phối ghi hộ được ("qua điện thoại"). Điều phối xác nhận
    kèm tài xế thay (CHAP_NHAN) hoặc bác (BAC). Mỗi chuyến một lần từ chối đang chờ."""

    __tablename__ = "tu_choi_chuyen"
    __table_args__ = (Index("uq_tu_choi_dang_cho", "chuyen_id", unique=True, postgresql_where=text("ket_qua IS NULL")),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chuyen_id: Mapped[int] = mapped_column(ForeignKey("chuyen.id"))
    tai_xe_id: Mapped[int] = mapped_column(ForeignKey("tai_xe.id"))
    ly_do: Mapped[str] = mapped_column(String(300))
    qua_dien_thoai: Mapped[bool] = mapped_column(default=False, server_default="false")
    nguoi_ghi: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    luc: Mapped[datetime] = luc_tao()
    ket_qua: Mapped[str | None] = mapped_column(String(10))  # CHAP_NHAN|BAC
    xu_ly_luc: Mapped[datetime | None]
    nguoi_xu_ly: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"))
    tai_xe_thay_id: Mapped[int | None] = mapped_column(ForeignKey("tai_xe.id"))


class Ghep(Base):
    __tablename__ = "ghep"
    # BR-07: mỗi đơn tối đa một bản ghi ghép hiệu lực, chặn ngay ở CSDL
    __table_args__ = (
        Index(
            "uq_ghep_don_hieu_luc",
            "don_hang_id",
            unique=True,
            postgresql_where=text("hieu_luc"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    chuyen_id: Mapped[int] = mapped_column(ForeignKey("chuyen.id"))
    don_hang_id: Mapped[int] = mapped_column(ForeignKey("don_hang.id"))
    hieu_luc: Mapped[bool] = mapped_column(default=True)
    ket_qua: Mapped[str | None] = mapped_column(String(20))  # DA_GIAO|THAT_BAI|TRA_HANG (D6 đơn trả)
    giao_tre: Mapped[bool] = mapped_column(default=False)  # BR-72
    eta_lay_ke_hoach: Mapped[datetime | None]  # BR-71, lưu lúc chốt
    eta_giao_ke_hoach: Mapped[datetime | None]
    # Review #138: kho lấy (kho giữ nếu ghép lại, BR-69) và kho giao lúc ghép. Ghép đã đóng đọc từ đây, vì đơn có
    # thể đổi kho giữ (giao không được, BR-88) hoặc đổi chiều (trả hàng, BR-90) sau đó
    nut_lay_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))
    nut_giao_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))
    tao_luc: Mapped[datetime] = luc_tao()


class LuotQuet(Base):
    __tablename__ = "luot_quet"

    id: Mapped[int] = mapped_column(primary_key=True)
    ghep_id: Mapped[int] = mapped_column(ForeignKey("ghep.id"))
    tai_xe_id: Mapped[int] = mapped_column(ForeignKey("tai_xe.id"))
    loai: Mapped[str] = mapped_column(String(20))  # LAY|KHONG_LAY|GIAO|GIAO_THAT_BAI
    thoi_gian: Mapped[datetime] = luc_tao()  # giờ máy chủ, không nhận từ client
    lat: Mapped[Decimal | None] = mapped_column(ToaDo)
    lng: Mapped[Decimal | None] = mapped_column(ToaDo)
    do_chinh_xac_m: Mapped[Decimal | None] = mapped_column(Numeric(8, 1))
    thieu_gps: Mapped[bool] = mapped_column(default=False)  # BR-43
    ly_do_id: Mapped[int | None] = mapped_column(ForeignKey("ly_do.id"))
    ten_nguoi_nhan: Mapped[str | None] = mapped_column(String(100))
    # D6 BR-88: giao không được thì dỡ tại kho, người của kho ký giữ (chữ ký là TEP CHU_KY)
    tinh_trang_hang: Mapped[str | None] = mapped_column(String(300))
    ten_nguoi_ky_giu: Mapped[str | None] = mapped_column(String(100))
    # D7 BR-100: tài xế không quét được, Điều phối / Quản lý xác nhận hộ (lý do, ảnh; không GPS)
    xac_nhan_ho: Mapped[bool] = mapped_column(default=False, server_default="false")
    nguoi_xac_nhan: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"))
    ly_do_xac_nhan_ho: Mapped[str | None] = mapped_column(String(300))


class DoanhThuGhiSau(Base):
    """D6 BR-113: đơn giao được sau khi chuyến hưởng doanh thu đã quyết toán. Chỉ thêm, không sửa số đã khóa."""

    __tablename__ = "doanh_thu_ghi_sau"

    id: Mapped[int] = mapped_column(primary_key=True)
    don_hang_id: Mapped[int] = mapped_column(ForeignKey("don_hang.id"), unique=True)
    chuyen_id: Mapped[int] = mapped_column(ForeignKey("chuyen.id"))
    so_tien: Mapped[int]
    ngay_giao: Mapped[datetime]
    nguoi: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    luc: Mapped[datetime] = luc_tao()


class SuCo(Base):
    __tablename__ = "su_co"

    id: Mapped[int] = mapped_column(primary_key=True)
    chuyen_id: Mapped[int] = mapped_column(ForeignKey("chuyen.id"))
    tai_xe_id: Mapped[int] = mapped_column(ForeignKey("tai_xe.id"))
    loai: Mapped[str] = mapped_column(String(50))
    ghi_chu: Mapped[str | None] = mapped_column(String(500))
    trang_thai: Mapped[str] = mapped_column(String(10), default="MO")  # MO|DONG
    cach_xu_ly: Mapped[str | None] = mapped_column(String(500))
    luc: Mapped[datetime] = luc_tao()


class Tep(Base):
    __tablename__ = "tep"
    # Đúng một trong bốn khóa ngoại có giá trị (so-do.md mục 6)
    __table_args__ = (
        CheckConstraint(
            "num_nonnulls(luot_quet_id, chi_phi_id, su_co_id, chuyen_id) = 1",
            name="mot_chu_so_huu",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    luot_quet_id: Mapped[int | None] = mapped_column(ForeignKey("luot_quet.id"))
    chi_phi_id: Mapped[int | None] = mapped_column(ForeignKey("chi_phi.id"))
    su_co_id: Mapped[int | None] = mapped_column(ForeignKey("su_co.id"))
    chuyen_id: Mapped[int | None] = mapped_column(ForeignKey("chuyen.id"))  # ảnh đồng hồ km
    loai: Mapped[str] = mapped_column(String(20))  # ANH|CHU_KY|ANH_KM_BAT_DAU|ANH_KM_KET_THUC
    duong_dan: Mapped[str] = mapped_column(String(300))  # tên do server sinh
    kich_thuoc: Mapped[int]
    tao_luc: Mapped[datetime] = luc_tao()


class DieuChinhViTri(Base):
    """Chỉnh vị trí xe, tài xế bằng tay (BR-77): chỉ thêm, giữ lịch sử."""

    __tablename__ = "dieu_chinh_vi_tri"

    id: Mapped[int] = mapped_column(primary_key=True)
    doi_tuong: Mapped[str] = mapped_column(String(10))  # XE|TAI_XE
    doi_tuong_id: Mapped[int]
    nut_cu_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))  # trống = bãi hoặc chưa rõ
    nut_id: Mapped[int | None] = mapped_column(ForeignKey("nut.id"))  # trống = bãi
    ly_do: Mapped[str] = mapped_column(String(300))
    nguoi_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    luc: Mapped[datetime] = luc_tao()


class DiemDungKho(Base):
    """Một kho có việc trong lộ trình của chuyến (story D3): tạo lúc bắt đầu chuyến; tài xế bấm "Đã tới kho",
    "Rời kho" (BR-98), giờ máy chủ. Trễ tính từ giờ tới (BR-73)."""

    __tablename__ = "diem_dung"
    __table_args__ = (UniqueConstraint("chuyen_id", "nut_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chuyen_id: Mapped[int] = mapped_column(ForeignKey("chuyen.id"))
    nut_id: Mapped[int] = mapped_column(ForeignKey("nut.id"))
    thu_tu: Mapped[int]  # thứ tự kho trên tuyến
    gio_du_kien: Mapped[datetime]  # giờ tới theo lịch trình lúc bắt đầu chuyến
    toi_luc: Mapped[datetime | None]
    toi_lat: Mapped[Decimal | None] = mapped_column(ToaDo)
    toi_lng: Mapped[Decimal | None] = mapped_column(ToaDo)
    roi_luc: Mapped[datetime | None]
    roi_lat: Mapped[Decimal | None] = mapped_column(ToaDo)
    roi_lng: Mapped[Decimal | None] = mapped_column(ToaDo)
    tre_phut: Mapped[int | None]  # toi_luc − gio_du_kien (BR-73)
    khong_them_luc: Mapped[datetime | None]  # Điều phối bấm "Không thêm" (BR-80)
