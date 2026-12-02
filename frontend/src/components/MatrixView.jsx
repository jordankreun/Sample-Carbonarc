import { isUrgent, URGENT_WITHIN_DAYS } from '../dates.js';
import { isImportant } from '../importance.js';
import TaskList from './TaskList.jsx';

// Eisenhower matrix (N-1). Axes are derived, not stored (D-15):
// important = the user's flag, urgent = overdue or due within URGENT_WITHIN_DAYS days.
const QUADRANTS = [
  { key: 'do', title: 'Do now', hint: 'Urgent · Important', urgent: true, important: true },
  { key: 'schedule', title: 'Schedule', hint: 'Not urgent · Important', urgent: false, important: true },
  { key: 'delegate', title: 'Delegate', hint: 'Urgent · Not important', urgent: true, important: false },
  { key: 'later', title: 'Later', hint: 'Not urgent · Not important', urgent: false, important: false },
];

export default function MatrixView({ tasks, ...listProps }) {
  return (
    <>
      <p className="muted small">
        Important = starred. Urgent = overdue or due within {URGENT_WITHIN_DAYS} days.
      </p>
      <div className="matrix">
        {QUADRANTS.map((q) => {
          const items = tasks.filter((t) => isUrgent(t) === q.urgent && isImportant(t) === q.important);
          return (
            <section key={q.key} className={`quadrant q-${q.key}`} aria-label={q.title}>
              <h2>{q.title} <span className="count">{items.length}</span></h2>
              <p className="muted small">{q.hint}</p>
              <TaskList tasks={items} empty="Nothing here." {...listProps} />
            </section>
          );
        })}
      </div>
    </>
  );
}
