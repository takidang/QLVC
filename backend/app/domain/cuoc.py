"""Cước và tính hợp lệ của đơn (nghiep-vu.md mục 2.1, BR-31, 46–48). Hàm thuần, test không cần CSDL."""

import math
from datetime import datetime
from decimal import Decimal

from app.loi import LoiNghiepVu


def kl_quy_doi(m3: Decimal, he_so: int) -> Decimal:
    """BR-46: khối lượng quy đổi (kg) = m³ × CFG-01."""
    return m3 * he_so


def kl_tinh_cuoc(kg: Decimal, kl_qd: Decimal) -> Decimal:
    """BR-47: lấy số lớn hơn giữa kg thực và kg quy đổi."""
    return max(kg, kl_qd)


def tinh_cuoc(kl_tc: Decimal, don_gia_kg: int, cuoc_toi_thieu: int, buoc_lam_tron: int) -> int:
    """BR-48: max(cước tối thiểu, đơn giá × KL tính cước), làm tròn LÊN bội CFG-06."""
    tien = max(Decimal(cuoc_toi_thieu), don_gia_kg * kl_tc)
    return math.ceil(tien / buoc_lam_tron) * buoc_lam_tron


def cuoc_doanh_thu(cuoc_tinh: int, chieu_tra: bool) -> int:
    """Cước đơn tính vào doanh thu chuyến: đơn trả (đổi chiều) giữ cước gốc nhưng giao về không sinh doanh thu
    (BR-40, 90), nên tính 0 cho lãi dự kiến (BR-52), cước thêm (BR-79), doanh thu dự kiến (review #138)."""
    return 0 if chieu_tra else cuoc_tinh


def kiem_br31_don_hop_le(nut_lay_id: int, nut_giao_id: int, han_giao: datetime, bay_gio: datetime) -> None:
    """BR-31 (0.6) phần giữa các trường (kg, m³, số kiện > 0 đã kiểm ở schema): kho gửi ≠ kho nhận, hạn giao sau lúc
    tạo. Gom mọi vi phạm vào một lỗi. Tuyến nối thẳng kiểm ở service (cần CSDL)."""
    vi_pham = []
    if nut_lay_id == nut_giao_id:
        vi_pham.append("Kho gửi trùng kho nhận")
    if han_giao <= bay_gio:
        vi_pham.append("Hạn giao phải sau thời điểm tạo đơn")
    if vi_pham:
        chi_tiet = [{"ma": "BR-31", "thong_diep": v} for v in vi_pham]
        raise LoiNghiepVu("BR-31", "Đơn hàng không hợp lệ", chi_tiet=chi_tiet)
