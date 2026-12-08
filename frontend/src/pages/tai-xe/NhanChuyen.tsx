import { useEffect, useState } from 'react'
import { LoiApi } from '../../api/goi'
import { ngayGio, nhanChuyen, sanSang, traLoi, type TrangThaiNhan } from '../../api/toi'

const loiCua = (e: unknown) => (e instanceof LoiApi ? e.message : 'Không gửi được, thử lại')

// Story D4 PR B (BR-85): sau chuyến vừa xong hỏi "chạy tiếp hay nghỉ" trong CFG-20 phút; đang nghỉ thì nút
// "Sẵn sàng nhận chuyến". Đang chạy / sẵn sàng không hiện gì.
export default function NhanChuyen() {
  const [tt, setTt] = useState<TrangThaiNhan | null>(null)
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)

  useEffect(() => {
    let bo = false
    nhanChuyen()
      .then((r) => !bo && setTt(r))
      .catch(() => {}) // khối phụ: lỗi tải thì không hiện, danh sách chuyến vẫn dùng được
    return () => {
      bo = true
    }
  }, [])

  const gui = (viec: () => Promise<TrangThaiNhan>) => {
    setDangGui(true)
    viec()
      .then((r) => {
        setTt(r)
        setLoi('')
      })
      .catch((e) => setLoi(loiCua(e)))
      .finally(() => setDangGui(false))
  }

  if (!tt || (tt.trang_thai !== 'CHO_TRA_LOI' && tt.trang_thai !== 'NGHI')) return null
  return (
    <div className="the nhan-chuyen" role="region" aria-label="Nhận chuyến">
      {tt.hoi ? (
        <>
          <p>
            Xong chuyến <b>{tt.hoi.ma_chuyen}</b>. Bạn chạy tiếp hay nghỉ? Trả lời trước{' '}
            {ngayGio(tt.hoi.han)}, quá hạn coi như nghỉ.
          </p>
          <div className="nut">
            <button disabled={dangGui} onClick={() => gui(() => traLoi(tt.hoi!.chuyen_id, true))}>
              Chạy tiếp
            </button>
            <button
              className="phu"
              disabled={dangGui}
              onClick={() => gui(() => traLoi(tt.hoi!.chuyen_id, false))}
            >
              Nghỉ
            </button>
          </div>
        </>
      ) : (
        <>
          <p>
            Bạn đang nghỉ{tt.nghi_den ? `, tự hết lúc ${ngayGio(tt.nghi_den)}` : ''}. Khỏe rồi thì
            bấm để nhận chuyến.
          </p>
          <button disabled={dangGui} onClick={() => gui(sanSang)}>
            Sẵn sàng nhận chuyến
          </button>
        </>
      )}
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
    </div>
  )
}
