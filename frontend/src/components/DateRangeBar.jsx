import { RANGE_PRESETS } from '../dates.js';

export const DATE_FIELDS = [
  { value: 'due_date', label: 'Due' },
  { value: 'created_at', label: 'Created' },
  { value: 'completed_at', label: 'Completed' },
];

// One date range for the open list, the completed list and the stats (D-26).
export default function DateRangeBar({ range, onChange }) {
  const set = (changes) => onChange({ ...range, ...changes });
  return (
    <div className="range" role="group" aria-label="Date range">
      <label>
        Date{' '}
        <select aria-label="Date field" value={range.field} onChange={(e) => set({ field: e.target.value })}>
          {DATE_FIELDS.map((f) => <option key={f.value} value={f.value}>{f.label}</option>)}
        </select>
      </label>
      <select aria-label="Date range" value={range.preset} onChange={(e) => set({ preset: e.target.value })}>
        {RANGE_PRESETS.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
      </select>
      {range.preset === 'custom' && (
        <>
          <label>
            From{' '}
            <input type="date" value={range.from} max={range.to || undefined}
              onChange={(e) => set({ from: e.target.value })} />
          </label>
          <label>
            to{' '}
            <input type="date" value={range.to} min={range.from || undefined}
              onChange={(e) => set({ to: e.target.value })} />
          </label>
        </>
      )}
    </div>
  );
}
