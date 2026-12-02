import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api.js';
import { addDays, presetRange, toISODate } from './dates.js';
import DateRangeBar from './components/DateRangeBar.jsx';
import AddTaskForm from './components/AddTaskForm.jsx';
import ErrorBanner from './components/ErrorBanner.jsx';
import MatrixView from './components/MatrixView.jsx';
import Pager, { usePaged } from './components/Pager.jsx';
import StatsPanel from './components/StatsPanel.jsx';
import TaskList from './components/TaskList.jsx';
import Toolbar from './components/Toolbar.jsx';

const EMPTY_STATS = { total: 0, completed: 0, pending: 0, overdue: 0, by_importance: null };

// Turn the toolbar state into API query parameters (filtering and sorting
// happen on the server, so the UI and curl see the same results).
function activeQuery(view) {
  const params = {
    status: 'active',
    sort: view.sort,
    order: view.sort === 'created_at' ? 'desc' : 'asc',
  };
  if (view.filter === 'overdue') params.overdue = 'true';
  if (view.filter === 'important') params.important = 'true';
  if (view.filter === 'week') params.due_before = toISODate(addDays(new Date(), 6));
  if (view.search?.trim()) params.q = view.search.trim();
  if (view.customField) {
    params.custom_field = view.customField;
    if (view.customValue.trim()) params.custom_value = view.customValue.trim();
  }
  return params;
}

// The date range applies to both lists and the stats. Presets are computed in
// the browser's time zone; the offset lets the server turn created_at and
// completed_at (UTC) into local days.
function rangeQuery(range) {
  const { from, to } = range.preset === 'custom' ? range : presetRange(range.preset) || {};
  if (!from && !to) return {};
  return { date_field: range.field, date_from: from, date_to: to, utc_offset: -new Date().getTimezoneOffset() };
}

export default function App() {
  const [view, setView] = useState({ filter: 'all', sort: 'due_date', mode: 'list', customField: '', customValue: '', search: '' });
  const [showArchived, setShowArchived] = useState(false);
  const [range, setRange] = useState({ field: 'due_date', preset: 'all', from: '', to: '' });
  const [tasks, setTasks] = useState([]);
  const [archived, setArchived] = useState([]);
  const [stats, setStats] = useState(EMPTY_STATS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busyIds, setBusyIds] = useState(new Set());

  // The server is the source of truth: after every change, refetch the lists
  // and the stats together so they can never disagree (D-2).
  const refresh = useCallback(async () => {
    const dates = rangeQuery(range);
    const [active, done, nextStats] = await Promise.all([
      api.listTasks({ ...activeQuery(view), ...dates }),
      api.listTasks({ status: 'archived', ...dates }),
      api.getStats(dates),
    ]);
    done.sort((a, b) => (b.completed_at || '').localeCompare(a.completed_at || ''));
    setTasks(active);
    setArchived(done);
    setStats(nextStats);
  }, [view, range]);

  useEffect(() => {
    refresh()
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [refresh]);

  // Run a mutation, then refresh. Errors go to the banner; the UI stays usable.
  const mutate = async (action, id) => {
    setError(null);
    if (id !== undefined) setBusyIds((s) => new Set(s).add(id));
    try {
      await action();
      await refresh();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      if (id !== undefined) {
        setBusyIds((s) => {
          const next = new Set(s);
          next.delete(id);
          return next;
        });
      }
    }
  };

  const handlers = {
    busyIds,
    onComplete: (id) => mutate(() => api.completeTask(id), id),
    onRestore: (id) => mutate(() => api.restoreTask(id), id),
    onDelete: (id) => mutate(() => api.deleteTask(id), id),
    onSnooze: (id, date) => mutate(() => api.snoozeTask(id, date), id),
    onSave: (id, changes) => mutate(() => api.updateTask(id, changes), id),
  };

  // Custom field names seen so far, for the sort and filter menus. Kept across
  // refreshes so filtering by one field doesn't hide the others from the menu.
  const seenKeys = useRef(new Set());
  for (const t of [...tasks, ...archived]) Object.keys(t.custom || {}).forEach((k) => seenKeys.current.add(k));
  const customKeys = [...seenKeys.current].sort();

  const filtered = view.filter !== 'all' || Boolean(view.customField) || Boolean(view.search?.trim());
  // Any change to filters, sort or the date range starts again at page 1.
  const rangeKey = `${range.field}|${range.preset}|${range.from}|${range.to}`;
  const activePage = usePaged(tasks, `${view.filter}|${view.sort}|${view.customField}|${view.customValue}|${view.search}|${rangeKey}`);
  const archivePage = usePaged(archived, `${rangeKey}|${showArchived}`);
  const ranged = Object.keys(rangeQuery(range)).length > 0;

  return (
    <main className={view.mode === 'matrix' ? 'app wide' : 'app'}>
      <header className="page-header">
        <h1>Tasks</h1>
        <DateRangeBar range={range} onChange={setRange} />
      </header>
      <ErrorBanner message={error} onDismiss={() => setError(null)} />
      <StatsPanel stats={stats} />
      <AddTaskForm onAdd={(fields) => mutate(() => api.createTask(fields))} />
      <Toolbar view={view} onChange={setView} customKeys={customKeys} />
      {loading ? (
        <p className="muted" role="status">Loading tasks…</p>
      ) : view.mode === 'matrix' ? (
        <MatrixView tasks={tasks} {...handlers} />
      ) : (
        <>
          <TaskList
            tasks={activePage.items}
            empty={filtered || ranged ? 'No tasks match these filters.' : 'No open tasks. Add one above.'}
            {...handlers}
          />
          <Pager label="Tasks" {...activePage.pager} />
        </>
      )}

      <section className="archive">
        <label className="toggle">
          <input type="checkbox" checked={showArchived} onChange={(e) => setShowArchived(e.target.checked)} />
          Show completed ({archived.length})
        </label>
        {showArchived && (
          <>
            <TaskList tasks={archivePage.items}
              empty={ranged ? 'Nothing completed matches these dates.' : 'Nothing completed yet.'} {...handlers} />
            <Pager label="Completed" {...archivePage.pager} />
          </>
        )}
      </section>
    </main>
  );
}
