import type { LineItemOut } from '../lib/api'
import { formatMoney } from '../lib/format'

interface Props {
  items: LineItemOut[]
  currency?: string | null
}

export default function LineItemsTable({ items, currency }: Props) {
  if (!items || items.length === 0) {
    return (
      <p className="px-1 py-3 text-sm text-slate-400">
        No line items extracted.
      </p>
    )
  }

  return (
    <div className="overflow-x-auto scroll-thin">
      <table className="w-full min-w-[460px] text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-400">
            <th className="py-2 pr-3 font-semibold">Description</th>
            <th className="py-2 px-3 text-right font-semibold">Qty</th>
            <th className="py-2 px-3 text-right font-semibold">Unit</th>
            <th className="py-2 pl-3 text-right font-semibold">Amount</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr
              key={item.idx}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="py-2.5 pr-3 text-navy-900">
                {item.description || '—'}
              </td>
              <td className="tnum py-2.5 px-3 text-right text-slate-600">
                {item.qty ?? '—'}
              </td>
              <td className="tnum py-2.5 px-3 text-right text-slate-600">
                {formatMoney(item.unit_price, currency)}
              </td>
              <td className="tnum py-2.5 pl-3 text-right font-semibold text-navy-900">
                {formatMoney(item.amount, currency)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
