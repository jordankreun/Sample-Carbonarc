import { useState } from 'react';
import { todayISO } from '../dates.js';
import { RECURRENCES } from '../importance.js';
import CustomFieldsEditor, { rowsToCustom } from './CustomFieldsEditor.jsx';

const MAX_TITLE_LENGTH = 200; // mirrors the API's limits
const MAX_DESCRIPTION_LENGTH = 2000;

const EMPTY = { title: '', important: false, due_date: '', description: '', recurrence: '', customRows: [] };

export default function AddTaskForm({ onAdd }) {
  const [form, setForm] = useState(EMPTY);
  const [showDetails, setShowDetails] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const trimmed = form.title.trim();
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  // A repeating task needs a due date to repeat from; default it to today.
  const setRecurrence = (e) => {
    const recurrence = e.target.value;
    setForm((f) => ({ ...f, recurrence, due_date: recurrence && !f.due_date ? todayISO() : f.due_date }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!trimmed || submitting) return;
    setSubmitting(true);
    const ok = await onAdd({
      title: trimmed,
      important: form.important,
      due_date: form.due_date || null,
      description: form.description,
      recurrence: form.recurrence || null,
      custom: rowsToCustom(form.customRows),
    });
    setSubmitting(false);
    if (ok) setForm(EMPTY); // keep the input if the server rejected it
  };

  return (
    <form className="add-form" onSubmit={handleSubmit}>
      <div className="add-row">
        <label htmlFor="new-task" className="visually-hidden">New task</label>
        <input
          id="new-task"
          type="text"
          placeholder="What needs doing?"
          value={form.title}
          maxLength={MAX_TITLE_LENGTH}
          onChange={set('title')}
          autoFocus
        />
        <label className="check">
          <input
            type="checkbox"
            id="new-important"
            checked={form.important}
            onChange={(e) => setForm((f) => ({ ...f, important: e.target.checked }))}
          />
          ★ Important
        </label>
        <label htmlFor="new-due" className="visually-hidden">Due date</label>
        <input id="new-due" type="date" value={form.due_date} onChange={set('due_date')} />
        <button type="submit" disabled={!trimmed || submitting}>
          {submitting ? 'Adding…' : 'Add'}
        </button>
      </div>
      <button type="button" className="link" onClick={() => setShowDetails((s) => !s)} aria-expanded={showDetails}>
        {showDetails ? 'Hide details' : '+ Add details'}
      </button>
      {showDetails && (
        <>
          <label htmlFor="new-recurrence" className="inline-label">
            Repeat{' '}
            <select id="new-recurrence" value={form.recurrence} onChange={setRecurrence}>
              {RECURRENCES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
            </select>
          </label>
          <label htmlFor="new-description" className="visually-hidden">Description</label>
          <textarea
            id="new-description"
            placeholder="Description (Markdown supported: **bold**, - lists, [links](https://…))"
            rows={3}
            maxLength={MAX_DESCRIPTION_LENGTH}
            value={form.description}
            onChange={set('description')}
          />
          <CustomFieldsEditor
            idPrefix="new"
            rows={form.customRows}
            onChange={(customRows) => setForm((f) => ({ ...f, customRows }))}
          />
        </>
      )}
    </form>
  );
}
