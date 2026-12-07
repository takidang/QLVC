"""Danh mục lý do lấy / giao không được (BR-42), mỗi lý do có phía để BR-37 đếm (story UC-19, quyết định 2).

Migration `uc19_nap_danh_muc_ly_do` ghi cứng cùng danh sách này; test so khớp hai nơi.
"""

LY_DO: tuple[tuple[str, str, str], ...] = (  # (tên, áp dụng, phía)
    ("Hàng chưa chuẩn bị xong", "LAY", "KHACH"),
    ("Không liên lạc được người gửi", "LAY", "KHACH"),
    ("Sai địa chỉ lấy hàng", "LAY", "KHACH"),
    ("Hàng khác mô tả (quá khổ, quá nặng)", "LAY", "KHACH"),
    ("Lý do khác", "LAY", "KHACH"),
    ("Xe hỏng / sự cố trên đường", "LAY", "SU_CO_XE"),
    ("Người nhận vắng", "GIAO", "KHACH"),
    ("Người nhận từ chối nhận", "GIAO", "KHACH"),
    ("Sai địa chỉ giao", "GIAO", "KHACH"),
    ("Lý do khác", "GIAO", "KHACH"),
    ("Hàng hư hỏng", "GIAO", "VAN_CHUYEN"),  # D6 BR-42: lỗi vận chuyển, BR-37 có đếm (migration d6 đổi phía)
    ("Xe hỏng / sự cố trên đường", "GIAO", "SU_CO_XE"),
)

# BR-112 (story D3): quét lấy đơn chưa ghi "kho đã nhận hàng" phải chọn một lý do. Không phải thất bại nên phía
# không dùng cho BR-37. Migration `d3_diem_dung` nạp cùng danh sách này (id 13…15)
LY_DO_LAY_KHO: tuple[tuple[str, str, str], ...] = (
    ("Kho quên ghi", "LAY_KHO", "KHACH"),
    ("Khách gửi sát giờ chạy", "LAY_KHO", "KHACH"),
    ("Khác", "LAY_KHO", "KHACH"),
)

# D6 (BR-42): lý do phía vận chuyển khi kho nhận từ chối (hàng thiếu, sai do chở). Migration `d6_hang_that_bai` nạp
# cùng danh sách này (id 16, 17)
LY_DO_VAN_CHUYEN: tuple[tuple[str, str, str], ...] = (
    ("Thiếu kiện so với phiếu", "GIAO", "VAN_CHUYEN"),
    ("Giao sai hàng", "GIAO", "VAN_CHUYEN"),
)
