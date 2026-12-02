export const PRIORITIES = [
  { value: 0, short: 'P0', label: 'Immediate' },
  { value: 1, short: 'P1', label: 'High' },
  { value: 2, short: 'P2', label: 'Medium' },
  { value: 3, short: 'P3', label: 'Low' },
];
export const DEFAULT_PRIORITY = 2;
export const priorityShort = (p) => PRIORITIES[p]?.short ?? `P${p}`;
export const priorityLabel = (p) => PRIORITIES[p]?.label ?? '';
// Important = P0 or P1 (D-15).
export const isImportant = (task) => task.priority <= 1;

export const RECURRENCES = [
  { value: '', label: 'Does not repeat' },
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
  { value: 'monthly', label: 'Monthly' },
];
