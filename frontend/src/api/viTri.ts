import { goi, guiJson, query } from './goi'
import type { Chuyen } from './chuyen'

// Story D1: vị trí xe, tài xế suy từ chuyến và lần chỉnh tay (BR-74, 75, 77)
export type DoiTuong = 'XE' | 'TAI_XE'
export type ViTri = {
  doi_tuong: DoiTuong
  doi_tuong_id: number
  loai: 'KHO' | 'BAI' | 'TREN_DUONG'
  nut_id: number | null
  noi: string
  luc: string
}

export const xemViTri = (doi_tuong: DoiTuong, doi_tuong_id: number) =>
  goi<ViTri>(`/api/vi-tri?${query({ doi_tuong, doi_tuong_id })}`)
// nut_id null = bãi; lý do bắt buộc (BR-77)
export const chinhViTri = (vao: {
  doi_tuong: DoiTuong
  doi_tuong_id: number
  nut_id: number | null
  ly_do: string
}) => guiJson<ViTri>('/api/vi-tri/chinh', 'POST', vao)

// Chuyến điều xe: xe rỗng tới kho khác (den_nut_id) hoặc về bãi (null), không ghép đơn
export const dieuXe = (vao: {
  xe_id: number
  tai_xe_id: number
  khoi_hanh_du_kien: string
  den_nut_id: number | null
  phut_du_kien: number
  km_du_kien: number
  ly_do: string
}) => guiJson<Chuyen>('/api/chuyen/dieu-xe', 'POST', vao)
