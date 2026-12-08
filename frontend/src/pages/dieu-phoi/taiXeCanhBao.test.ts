import { describe, expect, it, vi } from 'vitest'
import type { Chuyen, TaiXeKhaDung } from '../../api/chuyen'
import { cauCanhBao, hoiCanhBao, tenTaiXe } from './taiXeCanhBao'

const tx = (doi: Partial<TaiXeKhaDung> = {}): TaiXeKhaDung => ({
  id: 1,
  ho_ten: 'Hòa',
  hang_gplx: 'C',
  vi_tri: 'Kho Cần Thơ',
  kha_dung: true,
  ly_do: [],
  canh_bao: [],
  quen_tuyen: true,
  phut_lai_con: 330,
  trang_thai_nhan: 'SAN_SANG',
  goi_y: false,
  som_nhat: null,
  ...doi,
})
const CHUA_QUEN = { ma: 'BR-110', thong_diep: 'Tài xế Hòa chưa quen tuyến T01-V' }

// Story D4-AC9: ô chọn tài xế hiện giờ lái còn, hỏi lại khi chọn người có cảnh báo (BR-18, 110, 111)
describe('tenTaiXe', () => {
  it('kèm vị trí và giờ lái còn (BR-18)', () => {
    expect(tenTaiXe(tx())).toBe('Hòa (hạng C) – Kho Cần Thơ · còn 5 giờ 30 lái')
    expect(tenTaiXe(tx({ phut_lai_con: 60 }), false)).toBe('Hòa (hạng C) · còn 1 giờ 00 lái')
    expect(tenTaiXe(tx({ phut_lai_con: 0 }), false)).toBe('Hòa (hạng C) · còn 0 giờ 00 lái')
    expect(tenTaiXe(tx({ phut_lai_con: -1 }), false)).toBe('Hòa (hạng C) · hết giờ lái')
  })
  it('D4-AC12: gợi ý tài xế cũ kèm giờ sớm nhất (BR-86)', () => {
    const iso = '2030-10-22T07:00:00Z'
    // giờ hiện theo múi giờ máy (máy VN: 14:00), test không phụ thuộc múi giờ của CI
    const hh = new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
    expect(tenTaiXe(tx({ goi_y: true, som_nhat: iso }), false)).toBe(
      `★ Gợi ý (sớm nhất ${hh}): Hòa (hạng C) · còn 5 giờ 30 lái`,
    )
  })
})

describe('hoiCanhBao', () => {
  it('không cảnh báo thì không hỏi', async () => {
    const hoi = vi.fn()
    expect(await hoiCanhBao(hoi, tx())).toBe(true)
    expect(await hoiCanhBao(hoi, undefined)).toBe(true)
    expect(hoi).not.toHaveBeenCalled()
  })
  it('có cảnh báo thì hỏi lại, theo câu trả lời (BR-110)', async () => {
    const hoi = vi.fn().mockResolvedValue(false)
    expect(await hoiCanhBao(hoi, tx({ canh_bao: [CHUA_QUEN] }))).toBe(false)
    expect(hoi.mock.calls[0][0]).toContain('chưa quen tuyến T01-V')
    expect(hoi.mock.calls[0][0]).toContain('Vẫn xếp Hòa?')
    hoi.mockResolvedValue(true)
    expect(await hoiCanhBao(hoi, tx({ canh_bao: [CHUA_QUEN] }))).toBe(true)
  })
})

describe('cauCanhBao', () => {
  it('kết quả lập chuyến kèm cảnh báo giờ làm việc (BR-111)', () => {
    const c = { canh_bao_gio: [{ ma: 'BR-111', thong_diep: 'An làm việc 13 giờ trong 24 giờ' }] }
    expect(cauCanhBao(c as Chuyen)).toContain('Cảnh báo: An làm việc 13 giờ trong 24 giờ')
    expect(cauCanhBao({} as Chuyen)).toBe('')
  })
})
