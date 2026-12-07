import { useEffect, useState, type FormEvent } from 'react'
import {
  ganPhuXe,
  phuXeKhaDung,
  phuXeRoi,
  type ChuyenChiTiet as Chuyen,
  type PhuXeKhaDung,
} from '../../api/chuyen'
import { LoiApi, kemMaBr } from '../../api/goi'
import { danhSachNut, type Nut } from '../../api/tuyen'
import { ChonKhaDung, type KhaDung } from './ChuyenDanhSach'

// Story D5 – khối phụ xe trong chi tiết chuyến của Điều phối: gán / đổi / bỏ khi chưa chạy (BR-105, 107),
// nhắc chốt (BR-103, 108), phụ xe rời giữa đường (BR-107)

const dong = (n: number) => `${n.toLocaleString('vi-VN')} đ`
const loiCua = (e: unknown) =>
  e instanceof LoiApi && e.chiTiet.length
    ? (e.chiTiet as { ma: string; thong_diep: string }[]).map((v) => kemMaBr(v.thong_diep, v.ma))
    : [e instanceof LoiApi ? e.message : 'Không lưu được, vui lòng thử lại']
const tenPhuXe = (p: PhuXeKhaDung) => `${p.goi_y ? '★ ' : ''}${p.ho_ten} · ${p.vi_tri}`

export default function PhuXeChuyen({ c, onLuu }: { c: Chuyen; onLuu: (c: Chuyen) => void }) {
  const chuaChay = c.trang_thai === 'LAP' || c.trang_thai === 'DA_CHOT'
  const [ds, setDs] = useState<KhaDung<PhuXeKhaDung>>()
  const [chon, setChon] = useState('')
  const [loi, setLoi] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)
  const [lanTai, setLanTai] = useState(0)

  useEffect(() => {
    if (!chuaChay || c.tuyen_id == null) return
    let bo = false
    phuXeKhaDung(c.id)
      .then((r) => {
        if (bo) return
        setDs({ khoa: '', ds: r, loi: '' })
        setChon(String(r.find((p) => p.kha_dung && p.id !== c.phu_xe_id)?.id ?? ''))
      })
      .catch((e) => !bo && setDs({ khoa: '', ds: [], loi: loiCua(e)[0] }))
    return () => {
      bo = true
    }
  }, [chuaChay, c.id, c.tuyen_id, c.phu_xe_id, lanTai])

  if (c.tuyen_id == null) return null // chuyến điều xe chạy rỗng

  async function lam(viec: () => Promise<Chuyen>) {
    setDangGui(true)
    setLoi([])
    try {
      onLuu(await viec())
      setLanTai((n) => n + 1)
    } catch (e) {
      setLoi(loiCua(e))
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="phu-xe-chuyen" role="region" aria-label="Phụ xe">
      <p>
        Phụ xe: <b>{c.ten_phu_xe ?? 'chưa có'}</b>
        {c.phu_xe_roi_luc &&
          ` · đã rời chuyến lúc ${new Date(c.phu_xe_roi_luc).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}`}
        {!!c.luong_phu_xe && ` · lương phụ xe ${dong(c.luong_phu_xe)} (đã trừ trong lãi dự kiến)`}
      </p>
      {chuaChay && (c.nhac_phu_xe?.length ?? 0) > 0 && (
        <ul className="canh-bao-chon">
          {c.nhac_phu_xe!.map((v) => (
            <li key={v.ma + v.thong_diep}>⚠ {kemMaBr(v.thong_diep, v.ma)}</li>
          ))}
        </ul>
      )}
      {chuaChay && (
        <form
          className="hai-cot"
          onSubmit={(e) => {
            e.preventDefault()
            lam(() => ganPhuXe(c.id, Number(chon)))
          }}
        >
          <ChonKhaDung
            nhan={c.phu_xe_id ? 'Đổi phụ xe' : 'Phụ xe'}
            kq={ds}
            gia_tri={chon}
            onChon={setChon}
            ten={tenPhuXe}
          />
          <div className="nut">
            <button disabled={dangGui || !chon}>{c.phu_xe_id ? 'Đổi' : 'Gán phụ xe'}</button>
            {c.phu_xe_id && (
              <button
                type="button"
                className="phu"
                disabled={dangGui}
                onClick={() => lam(() => ganPhuXe(c.id, null))}
              >
                Bỏ phụ xe
              </button>
            )}
          </div>
        </form>
      )}
      {c.trang_thai === 'DANG_CHAY' && c.phu_xe_id && !c.phu_xe_roi_luc && (
        <PhuXeRoi c={c} onLuu={(r) => lam(async () => r)} />
      )}
      {loi.length > 0 && (
        <ul role="alert" className="loi">
          {loi.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

function PhuXeRoi({ c, onLuu }: { c: Chuyen; onLuu: (c: Chuyen) => void }) {
  const [mo, setMo] = useState(false)
  const [nut, setNut] = useState<Nut[]>([])
  const [nutId, setNutId] = useState('')
  const [lyDo, setLyDo] = useState('')
  const [loi, setLoi] = useState<string[]>([])

  useEffect(() => {
    if (!mo) return
    danhSachNut({ so_dong: 100 })
      .then((r) => setNut(r.du_lieu))
      .catch(() => setLoi(['Không tải được danh sách kho']))
  }, [mo])

  async function luu(e: FormEvent) {
    e.preventDefault()
    try {
      onLuu(await phuXeRoi(c.id, Number(nutId), lyDo))
      setMo(false)
    } catch (err) {
      setLoi(loiCua(err))
    }
  }

  if (!mo)
    return (
      <p>
        <button className="phu" onClick={() => setMo(true)}>
          Phụ xe rời chuyến giữa đường
        </button>
      </p>
    )
  return (
    <form onSubmit={luu} className="canh-bao">
      <p className="ghi-chu">
        Xe chạy tiếp không phụ xe (không đổi người giữa chuyến). Phụ xe chuyển sang nghỉ, vị trí ở
        kho rời; Kế toán nhập lương phụ xe thực trả khi quyết toán.
      </p>
      <div className="hai-cot">
        <label>
          Kho phụ xe rời xe
          <select required value={nutId} onChange={(e) => setNutId(e.target.value)}>
            <option value="">– Chọn kho –</option>
            {nut.map((n) => (
              <option key={n.id} value={n.id}>
                {n.ten}
              </option>
            ))}
          </select>
        </label>
        <label>
          Lý do (bắt buộc)
          <input required maxLength={300} value={lyDo} onChange={(e) => setLyDo(e.target.value)} />
        </label>
      </div>
      {loi.length > 0 && (
        <ul role="alert" className="loi">
          {loi.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      )}
      <div className="nut">
        <button type="button" className="phu" onClick={() => setMo(false)}>
          Hủy
        </button>
        <button disabled={!nutId || !lyDo.trim()}>Ghi phụ xe rời</button>
      </div>
    </form>
  )
}
