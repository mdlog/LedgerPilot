import { CheckIcon } from './Icons'

export default function PostedBanner({
  transactionId,
}: {
  transactionId: string
}) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-teal-300 bg-teal-50 p-4">
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-teal-500 text-white">
        <CheckIcon className="h-5 w-5" />
      </div>
      <div className="min-w-0">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-700">
          Posted to ERP
        </p>
        <p className="truncate font-mono text-lg font-bold text-teal-900">
          {transactionId}
        </p>
      </div>
    </div>
  )
}
