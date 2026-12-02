import TaskItem from './TaskItem.jsx';

export default function TaskList({ tasks, busyIds, empty, ...handlers }) {
  if (tasks.length === 0) return <p className="muted">{empty}</p>;
  return (
    <ul className="task-list">
      {tasks.map((task) => (
        <TaskItem key={task.id} task={task} busy={busyIds.has(task.id)} {...handlers} />
      ))}
    </ul>
  );
}
