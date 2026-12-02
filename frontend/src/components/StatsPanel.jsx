const ROWS = [
  ['important', '★ Important'],
  ['not_important', 'Not important'],
];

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
      {stats.by_importance && (
        <table className="breakdown-table">
          <caption className="visually-hidden">Tasks by importance</caption>
          <thead>
            <tr><th scope="col">Importance</th><th scope="col">Pending</th><th scope="col">Overdue</th><th scope="col">Completed</th><th scope="col">Total</th></tr>
          </thead>
          <tbody>
            {ROWS.map(([key, label]) => {
              const row = stats.by_importance[key] || {};
              return (
                <tr key={key}>
                  <th scope="row">{label}</th>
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
