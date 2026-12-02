export const FILTERS = [
  { value: 'all', label: 'All' },
  { value: 'overdue', label: 'Overdue' },
  { value: 'important', label: '★ Important' },
  { value: 'week', label: 'Due this week' },
];

export const SORTS = [
  { value: 'due_date', label: 'Due date' },
  { value: 'important', label: 'Important first' },
  { value: 'created_at', label: 'Newest first' },
  { value: 'title', label: 'Title' },
];

// Custom field names are shown as typed ("estimate_hours" -> "estimate hours").
const fieldLabel = (key) => key.replace(/_/g, ' ');

export default function Toolbar({ view, onChange, customKeys = [] }) {
  const set = (key) => (e) => onChange({ ...view, [key]: e.target.value });
  return (
    <div className="toolbar">
      <div className="chips" role="group" aria-label="Filter">
        {FILTERS.map((f) => (
          <button key={f.value} className={view.filter === f.value ? 'chip active' : 'chip'}
            aria-pressed={view.filter === f.value} onClick={() => onChange({ ...view, filter: f.value })}>
            {f.label}
          </button>
        ))}
      </div>
      <label>
        Sort{' '}
        <select value={view.sort} onChange={set('sort')}>
          {SORTS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          {customKeys.length > 0 && (
            <optgroup label="Custom field">
              {customKeys.map((k) => <option key={k} value={`custom:${k}`}>{fieldLabel(k)}</option>)}
            </optgroup>
          )}
        </select>
      </label>
      {customKeys.length > 0 && (
        <span className="custom-filter">
          <label>
            Field{' '}
            <select aria-label="Filter by custom field" value={view.customField}
              onChange={(e) => onChange({ ...view, customField: e.target.value, customValue: '' })}>
              <option value="">Any</option>
              {customKeys.map((k) => <option key={k} value={k}>{fieldLabel(k)}</option>)}
            </select>
          </label>
          {view.customField && (
            <input aria-label="Custom field value" placeholder="any value" value={view.customValue}
              onChange={set('customValue')} size={10} />
          )}
        </span>
      )}
      {view.mode !== undefined && (
        <div className="chips" role="group" aria-label="View">
          {['list', 'matrix'].map((m) => (
            <button key={m} className={view.mode === m ? 'chip active' : 'chip'} aria-pressed={view.mode === m}
              onClick={() => onChange({ ...view, mode: m })}>
              {m === 'list' ? 'List' : 'Matrix'}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
