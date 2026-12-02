import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import AddTaskForm from '../components/AddTaskForm.jsx';
import MatrixView from '../components/MatrixView.jsx';
import StatsPanel from '../components/StatsPanel.jsx';
import TaskItem from '../components/TaskItem.jsx';
import { normalizeKey, rowsToCustom } from '../components/CustomFieldsEditor.jsx';

const task = (over = {}) => ({
  id: 1, title: 'Write report', completed: false, description: '', important: false,
  due_date: null, created_at: '', completed_at: null, overdue: false, recurrence: null, custom: {}, ...over,
});

describe('AddTaskForm', () => {
  it('disables Add for blank input and sends trimmed fields with defaults', async () => {
    const onAdd = vi.fn().mockResolvedValue(true);
    render(<AddTaskForm onAdd={onAdd} />);
    const add = screen.getByRole('button', { name: 'Add' });
    expect(add).toBeDisabled();

    await userEvent.type(screen.getByLabelText('New task'), '  Write report  {Enter}');
    expect(onAdd).toHaveBeenCalledWith({
      title: 'Write report', important: false, due_date: null, description: '', recurrence: null, custom: {},
    });
    expect(screen.getByLabelText('New task')).toHaveValue(''); // cleared on success
  });

  it('keeps the text when the server rejects it', async () => {
    render(<AddTaskForm onAdd={vi.fn().mockResolvedValue(false)} />);
    await userEvent.type(screen.getByLabelText('New task'), 'Oops{Enter}');
    expect(screen.getByLabelText('New task')).toHaveValue('Oops');
  });
});

describe('TaskItem', () => {
  const handlers = () => ({
    onComplete: vi.fn().mockResolvedValue(true), onRestore: vi.fn(), onDelete: vi.fn(),
    onSnooze: vi.fn(), onSave: vi.fn(),
  });

  it('flags overdue tasks with text, not colour alone', () => {
    render(<ul><TaskItem task={task({ overdue: true, due_date: '2020-01-01' })} {...handlers()} /></ul>);
    expect(screen.getByText(/Overdue ·/)).toBeInTheDocument();
  });

  it('the star toggles importance with a PATCH', async () => {
    const h = handlers();
    render(<ul><TaskItem task={task()} {...h} /></ul>);
    await userEvent.click(screen.getByRole('button', { name: 'Mark "Write report" as important' }));
    expect(h.onSave).toHaveBeenCalledWith(1, { important: true });
  });

  it('archived tasks offer Restore instead of Complete', () => {
    render(<ul><TaskItem task={task({ completed: true, completed_at: '2026-12-02T10:00:00Z' })} {...handlers()} /></ul>);
    expect(screen.getByRole('button', { name: 'Restore "Write report"' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Complete/ })).not.toBeInTheDocument();
  });

  it('snooze "Tomorrow" sends a due-date change', async () => {
    const h = handlers();
    render(<ul><TaskItem task={task()} {...h} /></ul>);
    await userEvent.click(screen.getByRole('button', { name: 'Snooze "Write report"' }));
    await userEvent.click(screen.getByRole('menuitem', { name: 'Tomorrow' }));
    expect(h.onSnooze).toHaveBeenCalledWith(1, expect.stringMatching(/^\d{4}-\d{2}-\d{2}$/));
  });

  it('renders Markdown descriptions without executing raw HTML', () => {
    const { container } = render(
      <ul><TaskItem task={task({ description: '**bold** <img src=x onerror=alert(1)> [x](javascript:alert(1))' })} {...handlers()} /></ul>,
    );
    expect(container.querySelector('strong')).toHaveTextContent('bold');
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelector('a')?.getAttribute('href') || '').not.toMatch(/javascript/i);
  });
});

describe('StatsPanel', () => {
  it('shows totals and the important / not important breakdown', () => {
    const row = (n) => ({ total: n, completed: 0, pending: n, overdue: 0 });
    render(<StatsPanel stats={{ total: 3, completed: 1, pending: 2, overdue: 1,
      by_importance: { important: row(1), not_important: row(2) } }} />);
    expect(screen.getByText('Overdue', { selector: '.stat-label' }).previousSibling).toHaveTextContent('1');
    const important = screen.getByRole('row', { name: /^★ Important/ });
    expect(within(important).getAllByRole('cell')[0]).toHaveTextContent('1');
  });
});

describe('MatrixView', () => {
  it('places tasks by derived urgency and importance', () => {
    const today = new Date();
    const iso = today.toISOString().slice(0, 10);
    const tasks = [
      task({ id: 1, title: 'Urgent+Important', important: true, due_date: iso }),
      task({ id: 2, title: 'Important only', important: true }),
      task({ id: 3, title: 'Neither', important: false }),
    ];
    render(<MatrixView tasks={tasks} busyIds={new Set()} onComplete={vi.fn()} onRestore={vi.fn()}
      onDelete={vi.fn()} onSnooze={vi.fn()} onSave={vi.fn()} />);
    expect(within(screen.getByRole('region', { name: 'Do now' })).getByText('Urgent+Important')).toBeInTheDocument();
    expect(within(screen.getByRole('region', { name: 'Schedule' })).getByText('Important only')).toBeInTheDocument();
    expect(within(screen.getByRole('region', { name: 'Later' })).getByText('Neither')).toBeInTheDocument();
  });
});

describe('custom fields', () => {
  it('normalises keys to the API rule and drops empty keys', () => {
    expect(normalizeKey('Client Name!')).toBe('client_name');
    expect(rowsToCustom([{ key: 'client', value: ' Acme ' }, { key: '', value: 'x' }])).toEqual({ client: 'Acme' });
  });

  it('adds a field in the form and sends it', async () => {
    const onAdd = vi.fn().mockResolvedValue(true);
    render(<AddTaskForm onAdd={onAdd} />);
    await userEvent.type(screen.getByLabelText('New task'), 'Invoice');
    await userEvent.click(screen.getByRole('button', { name: '+ Add details' }));
    await userEvent.click(screen.getByRole('button', { name: '+ Add field' }));
    await userEvent.type(screen.getByLabelText('Field 1 name'), 'Client');
    await userEvent.type(screen.getByLabelText('Field 1 value'), 'Acme');
    await userEvent.click(screen.getByRole('button', { name: 'Add' }));
    expect(onAdd).toHaveBeenCalledWith(expect.objectContaining({ custom: { client: 'Acme' } }));
  });

  it('shows fields as chips on the task', () => {
    render(<ul><TaskItem task={task({ custom: { client: 'Acme', sprint: 4 } })} onComplete={vi.fn()}
      onRestore={vi.fn()} onDelete={vi.fn()} onSnooze={vi.fn()} onSave={vi.fn()} /></ul>);
    const chips = screen.getByRole('list', { name: 'Custom fields' });
    expect(within(chips).getAllByRole('listitem').map((li) => li.textContent)).toEqual(['client Acme', 'sprint 4']);
  });
});

describe('Toolbar custom fields', () => {
  it('offers custom fields for sorting and filtering', async () => {
    const { default: Toolbar } = await import('../components/Toolbar.jsx');
    const onChange = vi.fn();
    const view = { filter: 'all', sort: 'due_date', mode: 'list', customField: '', customValue: '' };
    render(<Toolbar view={view} onChange={onChange} customKeys={['client', 'estimate_hours']} />);
    expect(screen.getAllByRole('option', { name: 'estimate hours' })).toHaveLength(2); // sort + filter menus
    expect(document.querySelector('option[value="custom:estimate_hours"]')).not.toBeNull();
    await userEvent.selectOptions(screen.getByLabelText('Filter by custom field'), 'client');
    expect(onChange).toHaveBeenCalledWith({ ...view, customField: 'client', customValue: '' });
  });

  it('hides the custom controls when no task has custom fields', async () => {
    const { default: Toolbar } = await import('../components/Toolbar.jsx');
    render(<Toolbar view={{ filter: 'all', sort: 'due_date', customField: '', customValue: '' }} onChange={() => {}} />);
    expect(screen.queryByLabelText('Filter by custom field')).not.toBeInTheDocument();
  });
});

describe('snoozed recurring task', () => {
  it('shows the scheduled date it was snoozed from', () => {
    const task = { id: 9, title: 'Rent', completed: false, description: '', important: false, due_date: '2026-12-08',
      scheduled_date: '2026-12-01', overdue: false, recurrence: 'monthly', custom: {}, completed_at: null };
    render(<TaskItem task={task} busy={false} onComplete={() => {}} onRestore={() => {}} onDelete={() => {}}
      onSnooze={() => {}} onSave={() => {}} />);
    expect(screen.getByText(/snoozed from Dec 1/)).toBeInTheDocument();
  });
});

describe('Toolbar search', () => {
  it('sends the search after a pause in typing', async () => {
    const { default: Toolbar } = await import('../components/Toolbar.jsx');
    const onChange = vi.fn();
    const view = { filter: 'all', sort: 'due_date', customField: '', customValue: '', search: '' };
    render(<Toolbar view={view} onChange={onChange} />);
    await userEvent.type(screen.getByLabelText('Search tasks'), 'acme');
    await vi.waitFor(() => expect(onChange).toHaveBeenCalledWith({ ...view, search: 'acme' }));
    expect(onChange).toHaveBeenCalledTimes(1);
  });
});
