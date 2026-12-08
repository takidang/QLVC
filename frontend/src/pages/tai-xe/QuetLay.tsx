import QrScanner from 'qr-scanner'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { LoiApi } from '../../api/goi'
import { layGps, lyDo, quetMa, type KetQuaQuet, type LyDo } from '../../api/toi'
import ChonTep from '../../ChonTep'
import { TiaLaserPixel } from '../../HieuUngPixel'
import { dangHieuUngPixel } from '../../nen'
import { nenAnh } from '../../nenAnh'
import { KyTen } from './GiaoHang'

export const LOI_MANG = 'Không gửi được, kiểm tra mạng rồi thử lại'
export const SO_ANH_TOI_DA = 5 // máy chủ chặn > 5 ảnh (review PR #15)
// UC-19 luồng chính: camera đọc QR trên phiếu (qr-scanner); luồng 2a: gõ mã đơn. Cả hai gửi cùng một API.
// D3 (BR-39): đếm số kiện và chụp ít nhất 1 ảnh hàng rồi mới lấy; kho chưa ghi đã nhận hàng thì chọn lý do (BR-112)
export function QuetLay({ onXong }: { onXong: (kq: KetQuaQuet) => void }) {
  const [ma, setMa] = useState('')
  const [soKien, setSoKien] = useState('')
  const [anh, setAnh] = useState<File[]>([])
  const [dsLyDo, setDsLyDo] = useState<LyDo[]>([]) // chỉ tải khi máy chủ báo BR-112
  const [lyDoId, setLyDoId] = useState('')
  const [moCamera, setMoCamera] = useState(false)
  const [dangGui, setDangGui] = useState(false)
  const [loi, setLoi] = useState('')
  const [lanChon, setLanChon] = useState(0) // đổi key để ô chọn ảnh trống lại sau khi lấy xong

  async function gui(e: FormEvent) {
    e.preventDefault()
    if (!anh.length) return setLoi('Chụp ít nhất 1 ảnh hàng (BR-39)')
    if (anh.length > SO_ANH_TOI_DA) return setLoi(`Tối đa ${SO_ANH_TOI_DA} ảnh`)
    const gps = layGps() // xin vị trí ngay lúc bấm, trước khi nén ảnh (Safari iPhone)
    setLoi('')
    setDangGui(true)
    try {
      const daNen = await Promise.all(anh.map(nenAnh))
      onXong(
        await quetMa({
          ma_don: ma,
          loai: 'LAY',
          gps: await gps,
          anh: daNen,
          so_kien: Number(soKien),
          ly_do_id: lyDoId ? Number(lyDoId) : undefined,
        }),
      )
      setMa('')
      setSoKien('')
      setAnh([])
      setLyDoId('')
      setDsLyDo([])
      setLanChon((n) => n + 1)
    } catch (err) {
      if (err instanceof LoiApi && err.ma === 'BR-112' && !dsLyDo.length)
        lyDo('LAY_KHO')
          .then(setDsLyDo)
          .catch(() => setLoi('Không tải được danh mục lý do'))
      setLoi(err instanceof LoiApi ? err.message : err instanceof Error ? err.message : LOI_MANG)
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="the form-km">
      <strong>Lấy hàng</strong>
      {moCamera ? (
        <Camera
          onDoc={(m) => {
            setMoCamera(false)
            setMa(m)
          }}
          onLoi={(t) => {
            setMoCamera(false)
            setLoi(t)
          }}
          onDong={() => setMoCamera(false)}
        />
      ) : (
        <button type="button" className="phu" disabled={dangGui} onClick={() => setMoCamera(true)}>
          Quét mã QR
        </button>
      )}
      <form className="form-km" onSubmit={gui}>
        <label>
          Mã đơn (quét hoặc gõ)
          <input
            value={ma}
            maxLength={50}
            required
            autoCapitalize="characters"
            placeholder="DH-…"
            onChange={(e) => setMa(e.target.value)}
          />
        </label>
        <label>
          Số kiện đếm được
          <input
            type="number"
            inputMode="numeric"
            min={0}
            required
            value={soKien}
            onChange={(e) => setSoKien(e.target.value)}
          />
        </label>
        <ChonTep
          key={lanChon}
          nhan="Ảnh hàng"
          accept="image/jpeg,image/png"
          capture="environment"
          multiple
          required
          onChange={(e) => setAnh([...(e.target.files ?? [])])}
        />
        {dsLyDo.length > 0 && (
          <label>
            Kho chưa ghi đã nhận hàng – lý do
            <select required value={lyDoId} onChange={(e) => setLyDoId(e.target.value)}>
              <option value="">– Chọn lý do –</option>
              {dsLyDo.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.ten}
                </option>
              ))}
            </select>
          </label>
        )}
        <button disabled={dangGui || !ma.trim()}>{dangGui ? 'Đang gửi…' : 'Lấy hàng'}</button>
      </form>
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
    </div>
  )
}

export function Camera(p: {
  onDoc: (ma: string) => void
  onLoi: (t: string) => void
  onDong: () => void
}) {
  const video = useRef<HTMLVideoElement>(null)
  const goiLai = useRef(p)
  useEffect(() => {
    goiLai.current = p
  })

  useEffect(() => {
    let daDoc = false // một lần đọc là đủ: camera còn chạy thêm vài khung hình trước khi tắt
    const may = new QrScanner(
      video.current!,
      (r) => {
        if (daDoc) return
        daDoc = true
        goiLai.current.onDoc(r.data.trim())
      },
      { returnDetailedScanResult: true, highlightScanRegion: true, preferredCamera: 'environment' },
    )
    may
      .start()
      .catch(() =>
        goiLai.current.onLoi(
          'Không mở được camera (chưa cho phép, hoặc trang không chạy HTTPS). Gõ mã đơn bên dưới.',
        ),
      )
    return () => may.destroy()
  }, [])

  return (
    <div className="camera">
      <div className="px-camera-vung">
        <video ref={video} muted playsInline />
        {/* Hiệu ứng Pixel: tia laser quét trên khung camera khi đang quét mã QR */}
        {dangHieuUngPixel() && <TiaLaserPixel />}
      </div>
      <button type="button" className="phu" onClick={p.onDong}>
        Tắt camera
      </button>
    </div>
  )
}

// UC-19 luồng 1b / UC-20 luồng 3a: không lấy / giao được – lý do trong danh mục + ít nhất 1 ảnh (BR-42) → THAT_BAI.
// D6 (BR-88): giao không được thì dỡ hàng tại kho, ghi tình trạng hàng, người của kho ký giữ
export function KhongLay({
  maDon,
  viec = 'LAY',
  onXong,
}: {
  maDon: string
  viec?: 'LAY' | 'GIAO'
  onXong: (kq: KetQuaQuet) => void
}) {
  const ten = viec === 'LAY' ? 'không lấy được' : 'giao không được'
  const [mo, setMo] = useState(false)
  const [dsLyDo, setDsLyDo] = useState<LyDo[]>([])
  const [lyDoId, setLyDoId] = useState('')
  const [anh, setAnh] = useState<File[]>([])
  const [tinhTrang, setTinhTrang] = useState('')
  const [nguoiKy, setNguoiKy] = useState('')
  const [oKy, setOKy] = useState<HTMLCanvasElement | null>(null)
  const [dangGui, setDangGui] = useState(false)
  const [loi, setLoi] = useState('')
  const doTaiKho = viec === 'GIAO'

  useEffect(() => {
    if (!mo || dsLyDo.length) return
    lyDo(viec)
      .then(setDsLyDo)
      .catch(() => setLoi('Không tải được danh mục lý do'))
  }, [mo, dsLyDo.length, viec])

  async function gui(e: FormEvent) {
    e.preventDefault()
    if (!lyDoId || !anh.length) return setLoi('Chọn lý do và chụp ít nhất 1 ảnh (BR-42)')
    if (anh.length > SO_ANH_TOI_DA) return setLoi(`Tối đa ${SO_ANH_TOI_DA} ảnh`)
    if (doTaiKho && (!tinhTrang.trim() || !nguoiKy.trim() || !oKy))
      return setLoi('Dỡ hàng tại kho: ghi tình trạng hàng, tên và chữ ký người của kho (BR-88)')
    const gps = layGps() // xin vị trí ngay lúc bấm, trước khi nén ảnh (Safari)
    setLoi('')
    setDangGui(true)
    try {
      const daNen = await Promise.all(anh.map(nenAnh))
      const kyGiu = doTaiKho
        ? await new Promise<Blob | null>((xong) => oKy!.toBlob(xong, 'image/png'))
        : null
      if (doTaiKho && !kyGiu) throw new Error('Không đọc được chữ ký, vui lòng ký lại')
      onXong(
        await quetMa({
          ma_don: maDon,
          loai: viec === 'LAY' ? 'KHONG_LAY' : 'GIAO_THAT_BAI',
          gps: await gps,
          anh: daNen,
          ly_do_id: Number(lyDoId),
          ...(doTaiKho
            ? {
                tinh_trang_hang: tinhTrang.trim(),
                ten_nguoi_ky_giu: nguoiKy.trim(),
                chu_ky: kyGiu!,
              }
            : {}),
        }),
      )
    } catch (err) {
      setLoi(err instanceof LoiApi ? err.message : err instanceof Error ? err.message : LOI_MANG)
    } finally {
      setDangGui(false)
    }
  }

  if (!mo)
    return (
      <button type="button" className="phu" onClick={() => setMo(true)}>
        {viec === 'LAY' ? 'Không lấy được' : 'Giao không được'}
      </button>
    )
  return (
    <form className="form-km" onSubmit={gui}>
      <label>
        Lý do {ten} {maDon}
        <select required value={lyDoId} onChange={(e) => setLyDoId(e.target.value)}>
          <option value="">– Chọn lý do –</option>
          {dsLyDo.map((x) => (
            <option key={x.id} value={x.id}>
              {x.ten}
            </option>
          ))}
        </select>
      </label>
      <ChonTep
        nhan="Ảnh hiện trường"
        accept="image/jpeg,image/png"
        capture="environment"
        multiple
        required
        onChange={(e) => setAnh([...(e.target.files ?? [])])}
      />
      {doTaiKho && (
        <>
          <p className="ghi-chu">Dỡ hàng ngay tại kho này, người của kho ký giữ (BR-88).</p>
          <label>
            Tình trạng hàng
            <textarea
              required
              maxLength={300}
              value={tinhTrang}
              placeholder="VD: thùng móp, thiếu 1 kiện"
              onChange={(e) => setTinhTrang(e.target.value)}
            />
          </label>
          <label>
            Tên người của kho ký giữ
            <input
              required
              maxLength={100}
              value={nguoiKy}
              onChange={(e) => setNguoiKy(e.target.value)}
            />
          </label>
          <KyTen onKy={setOKy} nguoi="Người của kho" />
        </>
      )}
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
      <div className="hanh-dong">
        <button type="button" className="phu" disabled={dangGui} onClick={() => setMo(false)}>
          Thôi
        </button>
        <button disabled={dangGui}>{dangGui ? 'Đang gửi…' : `Báo ${ten}`}</button>
      </div>
    </form>
  )
}
