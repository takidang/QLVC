import { useEffect, useState, type FormEvent } from 'react'
import type { Chuyen, LyDo } from '../../api/chuyen'
import { kemMaBr, LoiApi } from '../../api/goi'
import { danhSachNut, type Nut } from '../../api/tuyen'
import { danhSachTaiXe, type TaiXe } from '../../api/taiXe'
import { chinhViTri, dieuXe, xemViTri, type DoiTuong, type ViTri } from '../../api/viTri'
import { danhSachXe, type Xe } from '../../api/xe'

// Story D1: hai hộp thoại của Điều phối ở màn Chuyến: lập chuyến điều xe (xe rỗng đổi chỗ) và chỉnh vị trí tay.
// Danh sách nhỏ (nhà xe vài chục xe, tài xế) nên tải một lần, tối đa 100 dòng.

const coMuiGio = (v: string) => `${v}:00+07:00` // ô datetime-local không có múi giờ, nhà xe ở Việt Nam

function cauLoi(err: unknown, mac_dinh: string): string[] {
  if (err instanceof LoiApi && err.chiTiet.length)
    return (err.chiTiet as LyDo[]).map((v) => kemMaBr(v.thong_diep, v.ma))
  return [err instanceof LoiApi ? err.message : mac_dinh]
}

function useDanhMuc() {
  const [xe, setXe] = useState<Xe[]>([])
  const [taiXe, setTaiXe] = useState<TaiXe[]>([])
  const [kho, setKho] = useState<Nut[]>([])
  const [loi, setLoi] = useState('')
  useEffect(() => {
    Promise.all([
      danhSachXe({ trang_thai: 'HOAT_DONG', so_dong: 100 }),
      danhSachTaiXe({ trang_thai: 'HOAT_DONG', so_dong: 100 }),
      danhSachNut({ so_dong: 100 }),
    ])
      .then(([x, t, k]) => {
        setXe(x.du_lieu)
        setTaiXe(t.du_lieu)
        setKho(k.du_lieu.filter((n) => n.trang_thai !== 'NGUNG'))
      })
      .catch(() => setLoi('Không tải được danh sách xe, tài xế, kho'))
  }, [])
  return { xe, taiXe, kho, loi }
}

function DsLoi({ ds }: { ds: string[] }) {
  if (ds.length === 0) return null
  return (
    <ul role="alert" className="loi">
      {ds.map((x) => (
        <li key={x}>{x}</li>
      ))}
    </ul>
  )
}

// Nơi đang đứng của xe / người vừa chọn, để điều phối thấy trước khi điều hay chỉnh
function NoiDangDung({ doiTuong, id }: { doiTuong: DoiTuong; id: string }) {
  const [vt, setVt] = useState<{ id: string; v: ViTri | null }>()
  useEffect(() => {
    if (!id) return
    let bo = false
    xemViTri(doiTuong, Number(id))
      .then((v) => !bo && setVt({ id, v }))
      .catch(() => !bo && setVt({ id, v: null }))
    return () => {
      bo = true
    }
  }, [doiTuong, id])
  if (!id) return null
  const v = vt?.id === id ? vt.v : undefined
  return (
    <span className="ghi-chu">
      Đang ở: {v === undefined ? 'đang tải…' : v ? v.noi : 'không xem được'}
    </span>
  )
}

export function FormDieuXe({ onDong, onLuu }: { onDong: () => void; onLuu: (c: Chuyen) => void }) {
  const dm = useDanhMuc()
  const [f, setF] = useState({
    xe_id: '',
    tai_xe_id: '',
    khoi_hanh: '',
    den_nut_id: '', // '' = về bãi
    phut: '',
    km: '',
    ly_do: '',
  })
  const [loi, setLoi] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)
  const dat = (k: keyof typeof f) => (e: { target: { value: string } }) =>
    setF({ ...f, [k]: e.target.value })

  async function gui(e: FormEvent) {
    e.preventDefault()
    setLoi([])
    setDangGui(true)
    try {
      onLuu(
        await dieuXe({
          xe_id: Number(f.xe_id),
          tai_xe_id: Number(f.tai_xe_id),
          khoi_hanh_du_kien: coMuiGio(f.khoi_hanh),
          den_nut_id: f.den_nut_id ? Number(f.den_nut_id) : null,
          phut_du_kien: Number(f.phut),
          km_du_kien: Number(f.km),
          ly_do: f.ly_do,
        }),
      )
    } catch (err) {
      setLoi(cauLoi(err, 'Không lập được chuyến điều xe, vui lòng thử lại'))
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai rong" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>Điều xe</h2>
        <p className="ghi-chu">
          Đưa xe rỗng từ nơi đang đứng tới kho khác hoặc về bãi. Chuyến điều xe đã chốt sẵn, không
          ghép đơn, không tính định mức và lương.
        </p>
        <div className="hai-cot">
          <label>
            Xe
            <select value={f.xe_id} onChange={dat('xe_id')} required>
              <option value="">– Chọn xe –</option>
              {dm.xe.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.bien_so}
                </option>
              ))}
            </select>
            <NoiDangDung doiTuong="XE" id={f.xe_id} />
          </label>
          <label>
            Tài xế
            <select value={f.tai_xe_id} onChange={dat('tai_xe_id')} required>
              <option value="">– Chọn tài xế –</option>
              {dm.taiXe.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.ho_ten}
                </option>
              ))}
            </select>
            <NoiDangDung doiTuong="TAI_XE" id={f.tai_xe_id} />
          </label>
          <label>
            Đến
            <select value={f.den_nut_id} onChange={dat('den_nut_id')}>
              <option value="">Bãi xe</option>
              {dm.kho.map((k) => (
                <option key={k.id} value={k.id}>
                  Kho {k.ten}
                </option>
              ))}
            </select>
          </label>
          <label>
            Giờ khởi hành
            <input type="datetime-local" value={f.khoi_hanh} onChange={dat('khoi_hanh')} required />
          </label>
          <label>
            Thời gian dự kiến (phút)
            <input type="number" min={1} max={600} value={f.phut} onChange={dat('phut')} required />
          </label>
          <label>
            Quãng đường dự kiến (km)
            <input type="number" min={0} max={1000} value={f.km} onChange={dat('km')} required />
          </label>
        </div>
        <label>
          Lý do
          <input value={f.ly_do} onChange={dat('ly_do')} required maxLength={300} />
        </label>
        {dm.loi && <p className="loi">{dm.loi}</p>}
        <DsLoi ds={loi} />
        <div className="nut">
          <button type="button" className="phu" onClick={onDong}>
            Hủy
          </button>
          <button disabled={dangGui}>{dangGui ? 'Đang lưu…' : 'Lập chuyến điều xe'}</button>
        </div>
      </form>
    </div>
  )
}

export function FormChinhViTri({ onDong }: { onDong: () => void }) {
  const dm = useDanhMuc()
  const [doiTuong, setDoiTuong] = useState<DoiTuong>('XE')
  const [id, setId] = useState('')
  const [nutId, setNutId] = useState('') // '' = bãi
  const [lyDo, setLyDo] = useState('')
  const [loi, setLoi] = useState<string[]>([])
  const [xong, setXong] = useState('')
  const [dangGui, setDangGui] = useState(false)

  async function gui(e: FormEvent) {
    e.preventDefault()
    setLoi([])
    setXong('')
    setDangGui(true)
    try {
      const v = await chinhViTri({
        doi_tuong: doiTuong,
        doi_tuong_id: Number(id),
        nut_id: nutId ? Number(nutId) : null,
        ly_do: lyDo,
      })
      setXong(`Đã ghi: ${doiTuong === 'XE' ? 'xe' : 'tài xế'} đang ở ${v.noi}`)
      setLyDo('')
    } catch (err) {
      setLoi(cauLoi(err, 'Không ghi được vị trí, vui lòng thử lại'))
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>Chỉnh vị trí</h2>
        <p className="ghi-chu">
          Dùng khi thực tế khác hệ thống (tài xế đi xe khách về, xe kéo về bãi). Không chỉnh được
          khi đang chạy chuyến. Lần chỉnh được lưu lại kèm lý do.
        </p>
        <div className="hai-cot">
          <label>
            Chỉnh cho
            <select
              value={doiTuong}
              onChange={(e) => {
                setDoiTuong(e.target.value as DoiTuong)
                setId('')
              }}
            >
              <option value="XE">Xe</option>
              <option value="TAI_XE">Tài xế</option>
            </select>
          </label>
          <label>
            {doiTuong === 'XE' ? 'Xe' : 'Tài xế'}
            <select value={id} onChange={(e) => setId(e.target.value)} required>
              <option value="">– Chọn –</option>
              {doiTuong === 'XE'
                ? dm.xe.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.bien_so}
                    </option>
                  ))
                : dm.taiXe.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.ho_ten}
                    </option>
                  ))}
            </select>
            <NoiDangDung key={xong} doiTuong={doiTuong} id={id} />
          </label>
          <label>
            Đang ở
            <select value={nutId} onChange={(e) => setNutId(e.target.value)}>
              <option value="">Bãi xe</option>
              {dm.kho.map((k) => (
                <option key={k.id} value={k.id}>
                  Kho {k.ten}
                </option>
              ))}
            </select>
          </label>
          <label>
            Lý do
            <input
              value={lyDo}
              onChange={(e) => setLyDo(e.target.value)}
              required
              maxLength={300}
            />
          </label>
        </div>
        {dm.loi && <p className="loi">{dm.loi}</p>}
        <DsLoi ds={loi} />
        {xong && (
          <p role="status" className="ghi-chu">
            {xong}
          </p>
        )}
        <div className="nut">
          <button type="button" className="phu" onClick={onDong}>
            Đóng
          </button>
          <button disabled={dangGui}>{dangGui ? 'Đang lưu…' : 'Ghi vị trí'}</button>
        </div>
      </form>
    </div>
  )
}
