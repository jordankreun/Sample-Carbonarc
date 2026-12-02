export default function StatsPanel({ stats }) {
  const items = [
    ['Total', stats.total],
    ['Completed', stats.completed],
    ['Pending', stats.pending],
  ];
  return (
    <section className="stats" aria-label="Task statistics">
      {items.map(([label, value]) => (
        <div key={label} className="stat">
          <span className="stat-value">{value}</span>
          <span className="stat-label">{label}</span>
        </div>
      ))}
    </section>
  );
}
