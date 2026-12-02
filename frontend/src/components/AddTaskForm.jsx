import { useState } from 'react';

const MAX_TITLE_LENGTH = 200; // mirrors the API's limit

export default function AddTaskForm({ onAdd }) {
  const [title, setTitle] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const trimmed = title.trim();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!trimmed || submitting) return;
    setSubmitting(true);
    const ok = await onAdd(trimmed);
    setSubmitting(false);
    if (ok) setTitle(''); // keep the text if the server rejected it
  };

  return (
    <form className="add-form" onSubmit={handleSubmit}>
      <label htmlFor="new-task" className="visually-hidden">New task</label>
      <input
        id="new-task"
        type="text"
        placeholder="What needs doing?"
        value={title}
        maxLength={MAX_TITLE_LENGTH}
        onChange={(e) => setTitle(e.target.value)}
        autoFocus
      />
      <button type="submit" disabled={!trimmed || submitting}>
        {submitting ? 'Adding…' : 'Add'}
      </button>
    </form>
  );
}
