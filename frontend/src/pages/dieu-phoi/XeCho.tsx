import { useEffect, useState } from 'react'
import { xeCho, type XeCho as Xe } from '../../api/chuyen'
import { LoiApi } from '../../api/goi'

const dong = (n: number) => n.toLocaleString('vi-VN')
const thoiGian = (p: number) => (p >= 60 ? `${Math.floor(p / 60)} giờ ${p % 60}′` : `${p}′`)

// Story D4 PR B (BR-101): xe đứng ở kho không có chuyến kế. Chỉ số liệu để Điều phối tự quyết chờ thêm hay chạy rỗng
// về, không đặt mốc giờ.
export default function XeCho() {
  const [ds, setDs] = useState<Xe[] | null>(null)
  const [loi, setLoi] = useState('')

  useEffect(() => {
    let bo = false
    xeCho()
      .then((r) => !bo && setDs(r))
      .catch(
        (e) => !bo && setLoi(e instanceof LoiApi ? e.message : 'Không tải được danh sách xe chờ'),
      )
    return () => {
      bo = true
    }
  }, [])

  return (
    <section className="noi-dung">
      <h1>Xe chờ</h1>
      <p className="ghi-chu">
        Xe đang đứng ở kho, chưa có chuyến kế. So hàng đang chờ với chi phí chạy rỗng để quyết định
        chờ thêm đơn hay chạy về.
      </p>
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
      {ds === null && !loi && <p>Đang tải…</p>}
      {ds?.length === 0 && <p className="trong">Không có xe nào đang chờ</p>}
      {!!ds?.length && (
        <table className="xe-cho">
          <thead>
            <tr>
              <th>Xe</th>
              <th>Đang ở</th>
              <th>Đã chờ</th>
              <th>Đơn chờ ở kho này</th>
              <th>Kho gần (tuyến) · đơn chờ · chi phí chạy rỗng</th>
            </tr>
          </thead>
          <tbody>
            {ds.map((x) => (
              <tr key={x.xe_id}>
                <td>{x.bien_so}</td>
                <td>{x.kho}</td>
                <td>{x.phut_cho === null ? 'Chưa chạy chuyến nào' : thoiGian(x.phut_cho)}</td>
                <td>{x.don_cho_tai_kho}</td>
                <td>
                  {x.kho_gan.length === 0
                    ? 'Không có tuyến đi từ kho này'
                    : x.kho_gan.map((k) => (
                        <div key={k.tuyen}>
                          {k.kho} ({k.tuyen}) · {k.don_cho} đơn · {dong(k.chi_phi_chay_rong)} đ
                        </div>
                      ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
