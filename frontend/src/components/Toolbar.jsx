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

export default function Toolbar({ view, onChange }) {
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
        </select>
      </label>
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
