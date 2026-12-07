import { useEffect, useState, type FormEvent } from 'react'
import {
  bacTuChoi,
  ghiTuChoi,
  suaGioLai,
  taiXeKhaDungChuyen,
  xacNhanTuChoi,
  type ChuyenChiTiet as Chuyen,
  type TaiXeKhaDung,
} from '../../api/chuyen'
import { LoiApi, kemMaBr } from '../../api/goi'
import { useXacNhan } from '../../xacNhanKho'
import { ChonKhaDung, type KhaDung } from './ChuyenDanhSach'
import { hoiCanhBao, tenTaiXe } from './taiXeCanhBao'

// Story D4 PR B – khối trong chi tiết chuyến của Điều phối: sửa giờ lái thật (BR-83), từ chối chuyến (BR-87),
// hàng chờ chiều về khi chốt (BR-101)

const phut = (n: number) =>
  `${Math.floor(n / 60)} giờ ${String(Math.round(n % 60)).padStart(2, '0')}′`
const loiCua = (e: unknown) =>
  e instanceof LoiApi && e.chiTiet.length
    ? (e.chiTiet as { ma: string; thong_diep: string }[]).map((v) => kemMaBr(v.thong_diep, v.ma))
    : [e instanceof LoiApi ? e.message : 'Không lưu được, vui lòng thử lại']

function Loi({ loi }: { loi: string[] }) {
  if (!loi.length) return null
  return (
    <ul role="alert" className="loi">
      {loi.map((x) => (
        <li key={x}>{x}</li>
      ))}
    </ul>
  )
}

export function GioLaiThat({ c, onLuu }: { c: Chuyen; onLuu: (c: Chuyen) => void }) {
  const g = c.gio_lai_that
  const [mo, setMo] = useState(false)
  const [so, setSo] = useState('')
  const [lyDo, setLyDo] = useState('')
  const [loi, setLoi] = useState<string[]>([])
  if (!g) return null

  async function luu(e: FormEvent) {
    e.preventDefault()
    try {
      onLuu(await suaGioLai(c.id, Number(so), lyDo))
      setMo(false)
      setLoi([])
    } catch (e) {
      setLoi(loiCua(e))
    }
  }

  return (
    <div className="gio-lai-that">
      <p>
        Giờ lái dự kiến {phut(g.du_kien)} · giờ lái thật {phut(g.tinh)}
        {g.sua !== null && ' (Điều phối đã sửa)'}
        {!mo && (
          <button className="phu" onClick={() => setMo(true)}>
            Sửa giờ lái thật
          </button>
        )}
      </p>
      {mo && (
        <form onSubmit={luu} className="canh-bao">
          <label>
            Giờ lái thật (phút)
            <input
              type="number"
              min={0}
              max={10000}
              required
              value={so}
              onChange={(e) => setSo(e.target.value)}
            />
          </label>
          <label>
            Lý do (bắt buộc)
            <input
              required
              maxLength={250}
              value={lyDo}
              onChange={(e) => setLyDo(e.target.value)}
            />
          </label>
          <Loi loi={loi} />
          <div className="nut">
            <button type="button" className="phu" onClick={() => setMo(false)}>
              Hủy
            </button>
            <button disabled={!so || !lyDo.trim()}>Lưu giờ lái</button>
          </div>
        </form>
      )}
    </div>
  )
}

export function TuChoi({ c, onLuu }: { c: Chuyen; onLuu: (c: Chuyen) => void }) {
  const tc = c.tu_choi
  const [ghiHo, setGhiHo] = useState<string | null>(null) // null: chưa mở ô lý do
  const [taiXe, setTaiXe] = useState<KhaDung<TaiXeKhaDung>>()
  const [taiXeId, setTaiXeId] = useState('')
  const [loi, setLoi] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)
  const hoi = useXacNhan()
  const coTuChoi = !!tc

  useEffect(() => {
    if (!coTuChoi) return
    let bo = false
    taiXeKhaDungChuyen(c.id, undefined)
      .then((ds) => {
        if (bo) return
        const khac = ds.filter((t) => t.id !== c.tai_xe_id) // bỏ người đã từ chối
        setTaiXe({ khoa: '', ds: khac, loi: '' })
        setTaiXeId(String(khac.find((t) => t.kha_dung)?.id ?? '')) // gợi ý sẵn người đầu (BR-110)
      })
      .catch((e) => !bo && setTaiXe({ khoa: '', ds: [], loi: loiCua(e)[0] }))
    return () => {
      bo = true
    }
  }, [coTuChoi, c.id, c.tai_xe_id])

  if (c.trang_thai !== 'LAP' && c.trang_thai !== 'DA_CHOT') return null

  async function lam(viec: () => Promise<Chuyen>) {
    setDangGui(true)
    setLoi([])
    try {
      onLuu(await viec())
      setGhiHo(null)
    } catch (e) {
      setLoi(loiCua(e))
    } finally {
      setDangGui(false)
    }
  }

  async function xacNhan() {
    if (
      !(await hoiCanhBao(
        hoi,
        taiXe?.ds.find((t) => String(t.id) === taiXeId),
      ))
    )
      return
    lam(() => xacNhanTuChoi(c.id, Number(taiXeId)))
  }

  if (!tc)
    return ghiHo === null ? (
      <p>
        <button className="phu" onClick={() => setGhiHo('')}>
          Ghi từ chối hộ tài xế
        </button>
      </p>
    ) : (
      <form
        className="canh-bao"
        onSubmit={(e) => {
          e.preventDefault()
          lam(() => ghiTuChoi(c.id, ghiHo))
        }}
      >
        <label>
          Lý do tài xế báo qua điện thoại (bắt buộc)
          <input
            required
            maxLength={300}
            value={ghiHo}
            onChange={(e) => setGhiHo(e.target.value)}
          />
        </label>
        <Loi loi={loi} />
        <div className="nut">
          <button type="button" className="phu" onClick={() => setGhiHo(null)}>
            Hủy
          </button>
          <button disabled={dangGui || !ghiHo.trim()}>Ghi từ chối</button>
        </div>
      </form>
    )

  const khongAi = taiXe !== undefined && !taiXe.ds.some((t) => t.kha_dung)
  return (
    <div className="canh-bao tu-choi" role="region" aria-label="Tài xế từ chối chuyến">
      <p>
        <b>{tc.ten_tai_xe}</b> từ chối chuyến{tc.qua_dien_thoai && ' (qua điện thoại)'}: {tc.ly_do}
      </p>
      <ChonKhaDung
        nhan="Tài xế thay"
        kq={taiXe}
        gia_tri={taiXeId}
        onChon={setTaiXeId}
        ten={(t) => tenTaiXe(t)}
        canhBao={(t) => t.canh_bao}
      />
      {khongAi && (
        <p className="trong">
          Không tài xế nào đạt điều kiện: dời giờ hoặc hủy chuyến; xe đứng ở kho xem ở màn Xe chờ
          (BR-101).
        </p>
      )}
      <Loi loi={loi} />
      <div className="nut">
        <button className="phu" disabled={dangGui} onClick={() => lam(() => bacTuChoi(c.id))}>
          Không chấp nhận lý do
        </button>
        <button disabled={dangGui || !taiXeId} onClick={xacNhan}>
          Xác nhận, đổi tài xế
        </button>
      </div>
    </div>
  )
}

export function HangChieuVe({ c }: { c: Chuyen }) {
  if (!c.don_cho_chieu_ve) return null
  return (
    <p className="ghi-chu">
      Kho cuối đang có {c.don_cho_chieu_ve} đơn chờ ghép chở về theo tuyến về (BR-101): xếp chuyến
      về cho xe này để không chạy rỗng.
    </p>
  )
}
