import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { dueLabel, isUrgent, snoozePresets } from '../dates.js';

describe('date helpers (local calendar days)', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('snooze presets: tomorrow and next Monday, across a year end', () => {
    vi.setSystemTime(new Date(2026, 11, 31, 22, 0)); // Thu 31 Dec 2026, 10pm local
    expect(snoozePresets()).toEqual([
      { label: 'Tomorrow', date: '2027-01-01' },
      { label: 'Next week', date: '2027-01-04' },
    ]);
  });

  it('"next week" from a Monday is the following Monday, not today', () => {
    vi.setSystemTime(new Date(2026, 11, 7, 9, 0)); // Mon 7 Dec 2026
    expect(snoozePresets()[1].date).toBe('2026-12-14');
  });

  it('due labels', () => {
    vi.setSystemTime(new Date(2026, 11, 2, 12, 0));
    expect(dueLabel('2026-11-30')).toBe('Overdue · 2 days');
    expect(dueLabel('2026-12-01')).toBe('Overdue · 1 day');
    expect(dueLabel('2026-12-02')).toBe('Due today');
    expect(dueLabel('2026-12-03')).toBe('Due tomorrow');
  });

  it('urgent = overdue or due within 2 days, and never when completed', () => {
    vi.setSystemTime(new Date(2026, 11, 2, 12, 0));
    const t = (due_date, completed = false) => ({ due_date, completed });
    expect(isUrgent(t('2026-12-01'))).toBe(true);
    expect(isUrgent(t('2026-12-03'))).toBe(true);
    expect(isUrgent(t('2026-12-04'))).toBe(false);
    expect(isUrgent(t(null))).toBe(false);
    expect(isUrgent(t('2026-12-01', true))).toBe(false);
  });
});
