// Key/value editor for a task's custom fields (D-24). Works on an array of
// {key, value} rows so a half-typed key doesn't lose its value; the parent
// converts to an object with rowsToCustom() when saving.
export const MAX_FIELDS = 20;

// Keys follow the API rule: a-z, 0-9 and _, up to 40 characters.
export const normalizeKey = (key) => key.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9_]/g, '').slice(0, 40);

export const customToRows = (custom = {}) =>
  Object.entries(custom).map(([key, value]) => ({ key, value: String(value) }));

// The UI sends values as text; the API also accepts numbers and booleans from
// other clients. Rows with an empty key are dropped.
export const rowsToCustom = (rows) =>
  Object.fromEntries(rows.filter((r) => r.key).map((r) => [r.key, r.value.trim()]));

export default function CustomFieldsEditor({ rows, onChange, idPrefix }) {
  const update = (i, patch) => onChange(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  const remove = (i) => onChange(rows.filter((_, j) => j !== i));
  const keys = rows.map((r) => r.key).filter(Boolean);
  const duplicate = (key) => key && keys.indexOf(key) !== keys.lastIndexOf(key);

  return (
    <fieldset className="custom-fields">
      <legend>Custom fields</legend>
      {rows.map((row, i) => (
        <div className="custom-row" key={i}>
          <input
            aria-label={`Field ${i + 1} name`}
            id={`${idPrefix}-key-${i}`}
            placeholder="name (e.g. client)"
            value={row.key}
            maxLength={40}
            onChange={(e) => update(i, { key: normalizeKey(e.target.value) })}
            aria-invalid={duplicate(row.key)}
          />
          <input
            aria-label={`Field ${i + 1} value`}
            placeholder="value"
            value={row.value}
            maxLength={200}
            onChange={(e) => update(i, { value: e.target.value })}
          />
          <button type="button" className="secondary" onClick={() => remove(i)} aria-label={`Remove field ${i + 1}`}>
            ×
          </button>
          {duplicate(row.key) && <span className="overdue-text small">Duplicate name: the last one wins</span>}
        </div>
      ))}
      {rows.length < MAX_FIELDS && (
        <button type="button" className="link" onClick={() => onChange([...rows, { key: '', value: '' }])}>
          + Add field
        </button>
      )}
    </fieldset>
  );
}

export function CustomFieldChips({ custom }) {
  const entries = Object.entries(custom || {});
  if (entries.length === 0) return null;
  return (
    <ul className="chips-list" aria-label="Custom fields">
      {entries.map(([key, value]) => (
        <li key={key} className="field-chip">
          <span className="field-key">{key.replace(/_/g, ' ')}</span> {String(value)}
        </li>
      ))}
    </ul>
  );
}
