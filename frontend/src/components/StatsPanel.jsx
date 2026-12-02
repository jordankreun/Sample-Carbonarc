import { PRIORITIES } from '../priority.js';

export default function StatsPanel({ stats }) {
  const tiles = [
    ['Total', stats.total],
    ['Completed', stats.completed],
    ['Pending', stats.pending],
    ['Overdue', stats.overdue],
  ];
  return (
    <section className="stats-section" aria-label="Task statistics">
      <div className="stats">
        {tiles.map(([label, value]) => (
          <div key={label} className={label === 'Overdue' && value > 0 ? 'stat alert' : 'stat'}>
            <span className="stat-value">{value}</span>
            <span className="stat-label">{label}</span>
          </div>
        ))}
      </div>
      {stats.by_priority && (
        <table className="priority-table">
          <caption className="visually-hidden">Tasks by priority</caption>
          <thead>
            <tr><th scope="col">Priority</th><th scope="col">Pending</th><th scope="col">Overdue</th><th scope="col">Completed</th><th scope="col">Total</th></tr>
          </thead>
          <tbody>
            {PRIORITIES.map((p) => {
              const row = stats.by_priority[p.value] || {};
              return (
                <tr key={p.value}>
                  <th scope="row"><span className={`priority p${p.value}`}>{p.short}</span> {p.label}</th>
                  <td>{row.pending ?? 0}</td>
                  <td className={row.overdue ? 'overdue-text' : ''}>{row.overdue ?? 0}</td>
                  <td>{row.completed ?? 0}</td>
                  <td>{row.total ?? 0}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
