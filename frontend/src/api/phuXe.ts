import { goi, guiJson, query } from './goi'
import type { DanhSach } from './xe'

// D5 (BR-104): phụ xe không bằng lái, không tài khoản; nhận / nghỉ do Điều phối bấm hộ (BR-105)
export type PhuXe = {
  id: number
  ma: string
  ho_ten: string
  sdt: string
  cccd: string
  ngay_vao_lam: string // YYYY-MM-DD
  kho_goc_id: number | null
  trang_thai: 'HOAT_DONG' | 'NGUNG'
  nghi_tu: string | null
  san_sang_luc: string | null
}
export type PhuXeVao = Omit<PhuXe, 'id' | 'trang_thai' | 'nghi_tu' | 'san_sang_luc'>
export type PhuXeSua = Partial<Omit<PhuXeVao, 'ma'> & { trang_thai: PhuXe['trang_thai'] }>

export const danhSachPhuXe = (loc: {
  tim?: string
  trang_thai?: string
  trang?: number
  so_dong?: number
}) => goi<DanhSach<PhuXe>>(`/api/phu-xe?${query(loc)}`)
export const themPhuXe = (vao: PhuXeVao) => guiJson<PhuXe>('/api/phu-xe', 'POST', vao)
export const suaPhuXe = (id: number, vao: PhuXeSua) =>
  guiJson<PhuXe>(`/api/phu-xe/${id}`, 'PATCH', vao)
export const nghiPhuXe = (id: number, nghi: boolean) =>
  goi<PhuXe>(`/api/phu-xe/${id}/${nghi ? 'nghi' : 'san-sang'}`, { method: 'POST' })
