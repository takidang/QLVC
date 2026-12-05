// Story D2 (BR-63): mỗi kho có việc là một điểm dừng; máy chủ trả từng việc theo thứ tự, việc cùng kho đứng liền nhau
export type NhomKho<T> = { nut: string; viec: T[] }

export function theoKho<T extends { nut: string }>(ds: T[]): NhomKho<T>[] {
  const ra: NhomKho<T>[] = []
  for (const d of ds) {
    const cuoi = ra.at(-1)
    if (cuoi && cuoi.nut === d.nut) cuoi.viec.push(d)
    else ra.push({ nut: d.nut, viec: [d] })
  }
  return ra
}
