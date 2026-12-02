import { useState } from 'react';
import { dueLabel, fromISODate, snoozePresets } from '../dates.js';
import { RECURRENCES } from '../importance.js';
import CustomFieldsEditor, { CustomFieldChips, customToRows, rowsToCustom } from './CustomFieldsEditor.jsx';
import Markdown from './Markdown.jsx';

function SnoozeMenu({ task, onSnooze, disabled }) {
  const [open, setOpen] = useState(false);
  const [custom, setCustom] = useState(task.due_date || '');
  const pick = (date) => {
    setOpen(false);
    onSnooze(task.id, date);
  };
  return (
    <div className="snooze">
      <button className="secondary" disabled={disabled} onClick={() => setOpen((o) => !o)}
        aria-expanded={open} aria-label={`Snooze "${task.title}"`}>
        Snooze
      </button>
      {open && (
        <div className="menu" role="menu">
          {snoozePresets().map((p) => (
            <button key={p.label} role="menuitem" className="secondary" onClick={() => pick(p.date)}>
              {p.label}
            </button>
          ))}
          <div className="custom">
            <label htmlFor={`snooze-${task.id}`} className="visually-hidden">Snooze until</label>
            <input id={`snooze-${task.id}`} type="date" value={custom} onChange={(e) => setCustom(e.target.value)} />
            <button className="secondary" disabled={!custom} onClick={() => pick(custom)}>Set</button>
          </div>
        </div>
      )}
    </div>
  );
}

function EditForm({ task, onSave, onCancel }) {
  const [form, setForm] = useState({
    title: task.title,
    important: task.important,
    due_date: task.due_date || '',
    description: task.description,
    recurrence: task.recurrence || '',
    customRows: customToRows(task.custom),
  });
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  const submit = async (e) => {
    e.preventDefault();
    const ok = await onSave(task.id, {
      title: form.title.trim(),
      important: form.important,
      due_date: form.due_date || null,
      description: form.description,
      recurrence: form.recurrence || null,
      custom: rowsToCustom(form.customRows),
    });
    if (ok) onCancel();
  };
  return (
    <form className="edit-form" onSubmit={submit}>
      <input aria-label="Title" value={form.title} maxLength={200} onChange={set('title')} autoFocus />
      <div className="add-row">
        <label className="check">
          <input type="checkbox" checked={form.important}
            onChange={(e) => setForm((f) => ({ ...f, important: e.target.checked }))} />
          ★ Important
        </label>
        <input aria-label="Due date" type="date" value={form.due_date} onChange={set('due_date')} />
        <select aria-label="Repeat" value={form.recurrence} onChange={set('recurrence')}>
          {RECURRENCES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
        </select>
      </div>
      <textarea aria-label="Description" rows={3} maxLength={2000} value={form.description} onChange={set('description')} />
      <CustomFieldsEditor
        idPrefix={`edit-${task.id}`}
        rows={form.customRows}
        onChange={(customRows) => setForm((f) => ({ ...f, customRows }))}
      />
      <div className="actions">
        <button type="submit" disabled={!form.title.trim()}>Save</button>
        <button type="button" className="secondary" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export default function TaskItem({ task, busy, onComplete, onRestore, onDelete, onSnooze, onSave }) {
  const toggleImportant = () => onSave(task.id, { important: !task.important });
  const [editing, setEditing] = useState(false);
  const [leaving, setLeaving] = useState(false);

  if (editing) {
    return (
      <li className="task">
        <EditForm task={task} onSave={onSave} onCancel={() => setEditing(false)} />
      </li>
    );
  }

  // Fade the row out, then complete it (it moves to the archive).
  const complete = () => {
    setLeaving(true);
    setTimeout(() => onComplete(task.id).then((ok) => !ok && setLeaving(false)), 250);
  };

  const classes = ['task', task.completed && 'done', task.overdue && 'overdue', leaving && 'leaving']
    .filter(Boolean).join(' ');

  return (
    <li className={classes}>
      <div className="task-main">
        <button
          className={task.important ? 'star on' : 'star'}
          onClick={toggleImportant}
          disabled={busy || task.completed}
          aria-pressed={task.important}
          aria-label={`${task.important ? 'Unmark' : 'Mark'} "${task.title}" as important`}
          title={task.important ? 'Important' : 'Not important'}
        >
          {task.important ? '★' : '☆'}
        </button>
        <div className="task-body">
          <span className="title">{task.title}</span>
          <div className="meta">
            {task.due_date && !task.completed && (
              <span className={task.overdue ? 'due overdue-text' : 'due'}>
                {task.overdue && <span aria-hidden="true">⚠ </span>}
                {dueLabel(task.due_date)}
              </span>
            )}
            {task.recurrence && (
              <span className="repeat" title="Completing this creates the next one">
                ↻ {RECURRENCES.find((r) => r.value === task.recurrence)?.label}
              </span>
            )}
            {task.recurrence && !task.completed && task.scheduled_date && task.scheduled_date !== task.due_date && (
              <span className="repeat" title="Snoozed; the series stays on its schedule">
                snoozed from {fromISODate(task.scheduled_date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
              </span>
            )}
            {task.completed && task.completed_at && (
              <span className="due">Completed {new Date(task.completed_at).toLocaleDateString()}</span>
            )}
          </div>
          <CustomFieldChips custom={task.custom} />
          {task.description && <Markdown>{task.description}</Markdown>}
        </div>
      </div>
      <div className="actions">
        {task.completed ? (
          <button className="secondary" onClick={() => onRestore(task.id)} disabled={busy}
            aria-label={`Restore "${task.title}"`}>Restore</button>
        ) : (
          <>
            <button onClick={complete} disabled={busy || leaving} aria-label={`Complete "${task.title}"`}>
              Complete
            </button>
            <SnoozeMenu task={task} onSnooze={onSnooze} disabled={busy} />
            <button className="secondary" onClick={() => setEditing(true)} disabled={busy}
              aria-label={`Edit "${task.title}"`}>Edit</button>
          </>
        )}
        <button className="danger" onClick={() => onDelete(task.id)} disabled={busy}
          aria-label={`Delete "${task.title}"`}>Delete</button>
      </div>
    </li>
  );
}
