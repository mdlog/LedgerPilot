import type { DecisionAction } from '../lib/api'
import { Spinner } from './Feedback'
import { CheckIcon, EditIcon, XIcon } from './Icons'

interface Props {
  hasEdits: boolean
  busy: DecisionAction | null
  disabled?: boolean
  onDecision: (action: DecisionAction) => void
}

/**
 * Action bar for a document that needs review.
 * Approve / Edit & Approve / Reject.
 */
export default function ActionBar({
  hasEdits,
  busy,
  disabled,
  onDecision,
}: Props) {
  const anyBusy = busy !== null

  return (
    <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
      {hasEdits ? (
        <button
          className="btn-emerald flex-1"
          disabled={anyBusy || disabled}
          onClick={() => onDecision('edit_approve')}
        >
          {busy === 'edit_approve' ? (
            <Spinner className="h-4 w-4" />
          ) : (
            <EditIcon className="h-4 w-4" />
          )}
          Edit &amp; Approve
        </button>
      ) : (
        <button
          className="btn-emerald flex-1"
          disabled={anyBusy || disabled}
          onClick={() => onDecision('approve')}
        >
          {busy === 'approve' ? (
            <Spinner className="h-4 w-4" />
          ) : (
            <CheckIcon className="h-4 w-4" />
          )}
          Approve
        </button>
      )}

      <button
        className="btn-danger flex-1 sm:flex-none"
        disabled={anyBusy || disabled}
        onClick={() => onDecision('reject')}
      >
        {busy === 'reject' ? (
          <Spinner className="h-4 w-4" />
        ) : (
          <XIcon className="h-4 w-4" />
        )}
        Reject
      </button>
    </div>
  )
}
