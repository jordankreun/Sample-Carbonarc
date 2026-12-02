// Importance is a yes/no flag set by the user; urgency is derived from the due
// date (see dates.js). Keeping one source for each axis means they can't
// contradict each other (DECISIONS D-15, D-23).
export const isImportant = (task) => Boolean(task.important);

export const RECURRENCES = [
  { value: '', label: 'Does not repeat' },
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
  { value: 'monthly', label: 'Monthly' },
];
