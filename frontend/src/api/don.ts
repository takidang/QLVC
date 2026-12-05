import { goi, guiJson, query } from './goi'
import type { DanhSach } from './xe'

// shortcut: kiểu viết tay, thay bằng kiểu sinh từ OpenAPI (kien-truc.md KT-06) khi nhóm chọn công cụ sinh
export type Don = {
  id: number
  ma_don: string
  khach_hang_id: number
  ten_khach: string
  mo_ta: string | null
  kg: string
  m3: string
  so_kien: number
  nut_lay_id: number // kho gửi (0.6: đơn kho → kho, giữ tên API cũ)
  ten_kho_lay: string
  tinh_lay: string
  nguoi_lien_he_lay: string | null
  sdt_lay: string
  nut_giao_id: number // kho nhận
  ten_kho_giao: string
  tinh_giao: string
  nguoi_nhan: string
  sdt_nhan: string
  han_giao: string
  kho_nhan_hang_luc: string | null // BR-112
  nguoi_nhan_tai_kho: string | null
  cuoc_tinh: number
  trang_thai: string
  tao_luc: string
  trang_thai_chuyen?: string | null // chỉ có ở danh sách: chuyến của đơn đang ghép (BR-33, 34)
}

export const TEN_TRANG_THAI_DON: Record<string, string> = {
  CHO_GHEP: 'Chờ ghép',
  DA_GHEP: 'Đã ghép',
  DA_LAY: 'Đã lấy',
  DA_GIAO: 'Đã giao',
  THAT_BAI: 'Thất bại',
  TRA_HANG: 'Trả hàng',
  HUY: 'Hủy',
}

export type DonVao = {
  khach_hang_id: number
  mo_ta: string | null
  kg: string
  m3: string
  so_kien: number
  nut_lay_id: number
  nguoi_lien_he_lay: string | null
  sdt_lay: string
  nut_giao_id: number
  nguoi_nhan: string
  sdt_nhan: string
  han_giao: string
  kho_nhan_hang_luc?: string | null // BR-112: ghi kèm lúc tạo, phải đủ cả hai
  nguoi_nhan_tai_kho?: string | null
}

export type BaoGia = {
  kl_quy_doi: string
  kl_tinh_cuoc: string
  don_gia_kg: number
  cuoc_toi_thieu: number
  cuoc: number
}

export function danhSachDon(loc: {
  tim?: string
  trang_thai?: string
  trang?: number
  so_dong?: number
}) {
  return goi<DanhSach<Don>>(`/api/don?${query(loc)}`)
}
export const tinhCuoc = (vao: {
  nut_lay_id: number
  nut_giao_id: number
  kg: string
  m3: string
}) => guiJson<BaoGia>('/api/don/tinh-cuoc', 'POST', vao)
export const taoDon = (vao: DonVao) => guiJson<Don>('/api/don', 'POST', vao)
// UC-10: gửi trường nào sửa trường đó; khách, kho gửi / nhận không sửa được (BR-32, 33)
export const suaDon = (
  id: number,
  thay: Partial<Omit<DonVao, 'kho_nhan_hang_luc' | 'nguoi_nhan_tai_kho'>>,
) => guiJson<Don>(`/api/don/${id}`, 'PATCH', thay)
export const huyDon = (id: number, ly_do: string) =>
  guiJson<Don>(`/api/don/${id}/huy`, 'POST', { ly_do })
// BR-112: Điều phối ghi kho đã nhận hàng của khách (đơn chưa lấy, giờ không ở tương lai)
export const ghiKhoNhanHang = (
  id: number,
  vao: { kho_nhan_hang_luc: string; nguoi_nhan_tai_kho: string },
) => guiJson<Don>(`/api/don/${id}/kho-nhan-hang`, 'POST', vao)

// UC-22: đơn thất bại sau khi chuyến kết thúc (BR-36, 37, 69)
export type DonThatBai = Don & {
  da_lay: boolean
  so_lan_giao_tb_khach: number
  nguong: number
  ly_do_cuoi: string | null
  cho_chuyen_xong: boolean
}
export const donCanXuLy = () => goi<DonThatBai[]>('/api/don/can-xu-ly')
export const ghepLaiDon = (id: number, vao: { han_giao?: string; nut_giu_id?: number }) =>
  guiJson<Don>(`/api/don/${id}/ghep-lai`, 'POST', vao)
export const traHangDon = (id: number) => guiJson<Don>(`/api/don/${id}/tra-hang`, 'POST', {})
