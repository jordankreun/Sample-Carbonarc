export default function TaskList({ tasks, busyIds, onComplete, onDelete }) {
  if (tasks.length === 0) {
    return <p className="muted">No tasks yet. Add one above.</p>;
  }
  return (
    <ul className="task-list">
      {tasks.map((task) => {
        const busy = busyIds.has(task.id);
        return (
          <li key={task.id} className={task.completed ? 'task done' : 'task'}>
            <span className="status" aria-hidden="true">{task.completed ? '✓' : '○'}</span>
            <span className="title">{task.title}</span>
            <span className="badge">{task.completed ? 'Completed' : 'Pending'}</span>
            <div className="actions">
              {!task.completed && (
                <button
                  onClick={() => onComplete(task.id)}
                  disabled={busy}
                  aria-label={`Complete "${task.title}"`}
                >
                  Complete
                </button>
              )}
              <button
                className="danger"
                onClick={() => onDelete(task.id)}
                disabled={busy}
                aria-label={`Delete "${task.title}"`}
              >
                Delete
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
