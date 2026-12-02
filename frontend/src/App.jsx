import { useCallback, useEffect, useState } from 'react';
import { api } from './api.js';
import AddTaskForm from './components/AddTaskForm.jsx';
import ErrorBanner from './components/ErrorBanner.jsx';
import StatsPanel from './components/StatsPanel.jsx';
import TaskList from './components/TaskList.jsx';

export default function App() {
  const [tasks, setTasks] = useState([]);
  const [stats, setStats] = useState({ total: 0, completed: 0, pending: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busyIds, setBusyIds] = useState(new Set());

  // The server is the source of truth: after every change, refetch the list
  // and the stats together so the two can never disagree (DECISIONS D-2).
  const refresh = useCallback(async () => {
    const [nextTasks, nextStats] = await Promise.all([api.listTasks(), api.getStats()]);
    setTasks(nextTasks);
    setStats(nextStats);
  }, []);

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

  return (
    <main className="app">
      <h1>Tasks</h1>
      <ErrorBanner message={error} onDismiss={() => setError(null)} />
      <StatsPanel stats={stats} />
      <AddTaskForm onAdd={(title) => mutate(() => api.createTask(title))} />
      {loading ? (
        <p className="muted" role="status">Loading tasks…</p>
      ) : (
        <TaskList
          tasks={tasks}
          busyIds={busyIds}
          onComplete={(id) => mutate(() => api.completeTask(id), id)}
          onDelete={(id) => mutate(() => api.deleteTask(id), id)}
        />
      )}
    </main>
  );
}
