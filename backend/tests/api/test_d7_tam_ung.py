# ruff: noqa: F811  (kb, c01 là fixture nhập từ test UC-13, UC-23)
"""Story D7-AC1 (TC6-BR100-01): Quản lý cấp, sửa, thu hồi tạm ứng như Kế toán; Điều phối, Tài xế vẫn 403
(`test_uc23_ac11_khong_phai_ke_toan_khong_ghi`)."""

from tests.api.test_uc13_ghep_don import kb  # noqa: F401
from tests.api.test_uc23_tam_ung import c01, cap, khoan, sua_tu, thu_hoi  # noqa: F401


def test_d7_ac1_quan_ly_tam_ung(client, db, dang_nhap_voi, c01):
    ql = dang_nhap_voi("QUAN_LY")
    r = cap(client, c01, 500_000)
    assert r.status_code == 201, r.text
    tu = r.json()["id"]
    assert sua_tu(client, tu, 400_000).status_code == 200
    assert [(k.so_tien, k.trang_thai, k.nguoi_tao) for k in khoan(db, c01)] == [(400_000, "HIEU_LUC", ql.id)]
    assert thu_hoi(client, tu).status_code == 200
