import type { Chuyen, LyDo, TaiXeKhaDung } from '../../api/chuyen'
import { kemMaBr } from '../../api/goi'

const cauLoi = (ly_do: LyDo[]) => ly_do.map((v) => kemMaBr(v.thong_diep, v.ma))

const hhmm = (iso: string) =>
  new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })

// D4: tên tài xế trong ô chọn kèm giờ lái còn trong 24 giờ quanh chuyến (BR-18); PR B: ★ gợi ý tài xế cũ vừa xong
// ở kho đầu, trả lời chạy tiếp (BR-86)
export const tenTaiXe = (t: TaiXeKhaDung, viTri = true) =>
  (t.goi_y ? `★ Gợi ý${t.som_nhat ? ` (sớm nhất ${hhmm(t.som_nhat)})` : ''}: ` : '') +
  `${t.ho_ten} (hạng ${t.hang_gplx})${viTri ? ` – ${t.vi_tri}` : ''}` +
  (t.phut_lai_con >= 0
    ? ` · còn ${Math.floor(t.phut_lai_con / 60)} giờ ${String(t.phut_lai_con % 60).padStart(2, '0')} lái`
    : ' · hết giờ lái')

// D4: chọn người có cảnh báo (chưa quen tuyến, giờ làm việc) thì hỏi lại trước khi lưu (BR-110, 111)
export async function hoiCanhBao(
  hoi: (cau: string, nut?: string) => Promise<boolean>,
  t: TaiXeKhaDung | undefined,
) {
  if (!t?.canh_bao.length) return true
  return hoi(`${cauLoi(t.canh_bao).join('; ')}. Vẫn xếp ${t.ho_ten}?`, 'Vẫn xếp')
}

export const cauCanhBao = (c: Chuyen) =>
  c.canh_bao_gio?.length ? ` · Cảnh báo: ${cauLoi(c.canh_bao_gio).join('; ')}` : ''
