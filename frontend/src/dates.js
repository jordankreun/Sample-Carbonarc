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

// Date-range presets for the list and stats (D-26), in the user's time zone.
// Weeks start on Monday, matching the "Next week" snooze.
export const RANGE_PRESETS = [
  { value: 'all', label: 'All time' },
  { value: 'this_week', label: 'This week' },
  { value: 'last_week', label: 'Last week' },
  { value: 'this_month', label: 'This month' },
  { value: 'last_month', label: 'Last month' },
  { value: 'custom', label: 'Custom…' },
];

export const presetRange = (preset, now = new Date()) => {
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const monday = addDays(today, -((today.getDay() + 6) % 7));
  const month = (offset) => [
    new Date(today.getFullYear(), today.getMonth() + offset, 1),
    new Date(today.getFullYear(), today.getMonth() + offset + 1, 0),
  ];
  const ranges = {
    this_week: [monday, addDays(monday, 6)],
    last_week: [addDays(monday, -7), addDays(monday, -1)],
    this_month: month(0),
    last_month: month(-1),
  };
  const r = ranges[preset];
  return r ? { from: toISODate(r[0]), to: toISODate(r[1]) } : null;
};
