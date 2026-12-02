// Date helpers. All dates are calendar dates ("YYYY-MM-DD") in the user's
// local time zone, because "today" and "tomorrow" depend on where you are (D-18).

const pad = (n) => String(n).padStart(2, '0');

export const toISODate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export const fromISODate = (s) => {
  const [y, m, d] = s.split('-').map(Number);
  return new Date(y, m - 1, d);
};

export const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);

export const todayISO = () => toISODate(new Date());

// Snooze presets (A7): tomorrow, and next Monday.
export const snoozePresets = () => {
  const today = new Date();
  const daysToMonday = ((8 - today.getDay()) % 7) || 7;
  return [
    { label: 'Tomorrow', date: toISODate(addDays(today, 1)) },
    { label: 'Next week', date: toISODate(addDays(today, daysToMonday)) },
  ];
};

const dayDiff = (iso) => Math.round((fromISODate(iso) - fromISODate(todayISO())) / 86_400_000);

// Urgent = overdue or due within 2 days (D-15).
export const URGENT_WITHIN_DAYS = 2;
export const isUrgent = (task) =>
  !task.completed && task.due_date !== null && dayDiff(task.due_date) < URGENT_WITHIN_DAYS;

export const dueLabel = (iso) => {
  const diff = dayDiff(iso);
  if (diff < 0) return `Overdue · ${-diff} day${diff === -1 ? '' : 's'}`;
  if (diff === 0) return 'Due today';
  if (diff === 1) return 'Due tomorrow';
  const opts = { weekday: 'short', month: 'short', day: 'numeric' };
  return `Due ${fromISODate(iso).toLocaleDateString(undefined, opts)}`;
};
