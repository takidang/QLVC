import { goi, guiJson } from './goi'
import type { HinhThuc } from './tamUng'

// UC-24 quyết toán (Kế toán ghi, Quản lý xem) – api.md 2.6, 3.3
export type XuLy = 'TAI_XE_DA_NOP' | 'CONG_TY_DA_TRA' | 'KHONG_CHENH'
export const TEN_XU_LY: Record<XuLy, string> = {
  TAI_XE_DA_NOP: 'Tài xế đã nộp lại',
  CONG_TY_DA_TRA: 'Công ty đã trả thêm',
  KHONG_CHENH: 'Không chênh lệch',
}
export type KhoanChiQt = {
  id: number
  loai: 'DAU' | 'CAU_DUONG' | 'BOC_XEP' | 'PHAT_SINH'
  so_tien_khai: number
  so_tien_duyet: number | null
  so_lit: string | null
  ghi_chu: string
  trang_thai: 'CHO_DUYET' | 'DA_DUYET' | 'TU_CHOI'
  anh: number[]
  tao_luc: string
  nguoi_tao?: number | null // D7 BR-100: không tự duyệt khoản mình nhập hộ
  nhap_ho_boi?: string | null // review #139: khoản nhập hộ: ai nhập, lý do
  ly_do_nhap_ho?: string | null
}
type DonQt = { id: number; ma_don: string; ten_khach: string; cuoc: number }
export type BangQuyetToan = {
  chuyen_id: number
  ma_chuyen: string
  trang_thai: string
  bien_so: string
  ten_tai_xe: string
  ten_tuyen: string
  ket_thuc_bat_thuong: boolean
  ly_do_ket_thuc: string | null
  don_giao: DonQt[]
  don_that_bai: DonQt[]
  don_tra: DonQt[] // D6 BR-90: đơn trả chở về kho gửi, 0 đồng
  doanh_thu: number
  chi_theo_loai: {
    loai: KhoanChiQt['loai']
    dinh_muc: number
    thuc_te: number
    chenh_lech: number
  }[]
  dinh_muc: number
  tong_chi: number
  km: number | null
  dau_tham_khao_lit: string | null
  dau_thuc_te_lit: string
  khoan: KhoanChiQt[]
  so_cho_duyet: number
  luong_chot: number
  luong_tai_xe: number
  can_luong_tay: boolean
  ly_do_luong_tay: string | null
  // D5: lương phụ xe (BR-106); phụ xe rời giữa đường thì nhập tay (BR-107)
  ten_phu_xe?: string | null
  luong_phu_xe_chot?: number
  luong_phu_xe?: number
  can_luong_phu_xe_tay?: boolean
  ly_do_luong_phu_xe_tay?: string | null
  tong_tam_ung_hieu_luc: number
  chenh_lech_tam_ung: number
  xu_ly_goi_y: XuLy
  lai: number
  lai_du_kien: number
  // D6 BR-113: đơn kho nhận lại sau khi khóa sổ; lãi hiển thị = lãi đã khóa + Σ ghi sau
  doanh_thu_ghi_sau: {
    don_hang_id: number
    ma_don: string
    so_tien: number
    ngay_giao: string
    nguoi: string
  }[]
  lai_hien_thi: number
  ly_do_lech: { mo_ta: string; so_tien: number }[]
  xu_ly_chenh_lech: XuLy | null
  hinh_thuc: HinhThuc | null
  luc_xu_ly: string | null
  luc_quyet_toan: string | null
}
export type QuyetToanVao = {
  xu_ly_chenh_lech: XuLy
  hinh_thuc?: HinhThuc
  luc_xu_ly?: string
  luong_tay?: number
  ly_do_luong_tay?: string
  luong_phu_xe_tay?: number
  ly_do_luong_phu_xe_tay?: string
}

export const bangQuyetToan = (chuyen_id: number) =>
  goi<BangQuyetToan>(`/api/chuyen/${chuyen_id}/quyet-toan`)
export const quyetToan = (chuyen_id: number, vao: QuyetToanVao) =>
  guiJson<unknown>(`/api/chuyen/${chuyen_id}/quyet-toan`, 'POST', vao)
export const duyetChi = (id: number, so_tien_duyet: number, ly_do?: string) =>
  guiJson<KhoanChiQt>(`/api/chi-phi/${id}/duyet`, 'POST', { so_tien_duyet, ly_do: ly_do || null })
export const tuChoiChi = (id: number, ly_do: string) =>
  guiJson<KhoanChiQt>(`/api/chi-phi/${id}/tu-choi`, 'POST', { ly_do })
// D7 BR-100: Kế toán / Quản lý nhập chi phí hộ tài xế (ảnh, lý do bắt buộc); người khác duyệt
export function nhapChiPhiHo(
  chuyen_id: number,
  vao: {
    loai: string
    so_tien: number
    so_lit?: string
    ghi_chu: string
    ly_do: string
    anh: Blob[]
  },
) {
  const form = new FormData()
  form.append('loai', vao.loai)
  form.append('so_tien', String(vao.so_tien))
  if (vao.so_lit) form.append('so_lit', vao.so_lit)
  form.append('ghi_chu', vao.ghi_chu)
  form.append('ly_do', vao.ly_do)
  vao.anh.forEach((a, i) => form.append('anh', a, `chung-tu-${i + 1}.jpg`))
  return goi<unknown>(`/api/chuyen/${chuyen_id}/chi-phi-ho`, { method: 'POST', body: form })
}
// Link ảnh có hạn 5 phút (NFR-SEC-04): lấy ngay lúc bấm xem
export const linkAnh = (tep_id: number) => goi<{ url: string }>(`/api/tep/${tep_id}/link`)
