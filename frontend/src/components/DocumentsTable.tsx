import { useNavigate } from 'react-router-dom'
import type { DocumentSummary } from '../lib/api'
import { formatDateTime, formatMoney } from '../lib/format'
import { DocStatusChip } from './StatusChip'
import { FlagIcon } from './Icons'

interface Props {
  documents: DocumentSummary[]
  emptyLabel?: string
}

export default function DocumentsTable({
  documents,
  emptyLabel = 'No documents yet.',
}: Props) {
  const navigate = useNavigate()

  if (documents.length === 0) {
    return (
      <div className="px-5 py-10 text-center text-sm text-slate-400">
        {emptyLabel}
      </div>
    )
  }

  return (
    <div className="overflow-x-auto scroll-thin">
      <table className="w-full min-w-[680px] text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-400">
            <th className="px-5 py-3 font-semibold">Vendor / File</th>
            <th className="px-5 py-3 font-semibold">Status</th>
            <th className="px-5 py-3 text-right font-semibold">Total</th>
            <th className="px-5 py-3 text-center font-semibold">Flags</th>
            <th className="px-5 py-3 font-semibold">Created</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((doc) => (
            <tr
              key={doc.id}
              onClick={() => navigate(`/documents/${doc.id}`)}
              className="group cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-slate-50"
            >
              <td className="px-5 py-3.5">
                <div className="font-semibold text-navy-900 group-hover:text-navy-700">
                  {doc.vendor_name || 'Unknown vendor'}
                </div>
                <div className="truncate text-xs text-slate-400">
                  {doc.filename}
                </div>
              </td>
              <td className="px-5 py-3.5">
                <DocStatusChip status={doc.status} />
              </td>
              <td className="tnum px-5 py-3.5 text-right font-semibold text-navy-900">
                {formatMoney(doc.total_amount, doc.currency)}
              </td>
              <td className="px-5 py-3.5 text-center">
                {doc.flag_count > 0 ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2 py-0.5 text-xs font-semibold text-red-600">
                    <FlagIcon className="h-3 w-3" />
                    {doc.flag_count}
                  </span>
                ) : (
                  <span className="text-xs text-slate-300">—</span>
                )}
              </td>
              <td className="px-5 py-3.5 text-xs text-slate-500">
                {formatDateTime(doc.created_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
