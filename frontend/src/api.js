// Thin API client. Every call either resolves with JSON (or null for 204)
// or throws an Error whose message is the server's error.message.
import { todayISO } from './dates.js';

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '');

async function request(path, options = {}) {
  let resp;
  try {
    resp = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    });
  } catch {
    throw new Error(`Can't reach the API at ${API_URL}. Is the backend running?`);
  }
  if (resp.status === 204) return null;
  const body = await resp.json().catch(() => null);
  if (!resp.ok) {
    throw new Error(body?.error?.message || `Request failed (${resp.status})`);
  }
  return body;
}

// Every read sends the user's local date so "overdue" matches their calendar.
const withToday = (params = {}) => {
  const qs = new URLSearchParams({ today: todayISO() });
  for (const [key, value] of Object.entries(params)) {
    if (Array.isArray(value)) value.forEach((v) => qs.append(key, v));
    else if (value !== undefined && value !== null && value !== '') qs.set(key, value);
  }
  return `?${qs}`;
};

const send = (method, body) => ({ method, body: body ? JSON.stringify(body) : undefined });

export const api = {
  listTasks: (params) => request(`/tasks${withToday(params)}`),
  getStats: (params) => request(`/tasks/stats${withToday(params)}`),
  createTask: (fields) => request(`/tasks${withToday()}`, send('POST', fields)),
  updateTask: (id, changes) => request(`/tasks/${id}${withToday()}`, send('PATCH', changes)),
  // Snooze moves only this occurrence; a recurring series keeps its schedule (D-28).
  snoozeTask: (id, date) => request(`/tasks/${id}/snooze${withToday()}`, send('PUT', { due_date: date })),
  completeTask: (id) => request(`/tasks/${id}/complete`, send('PUT')),
  restoreTask: (id) => request(`/tasks/${id}/incomplete`, send('PUT')),
  deleteTask: (id) => request(`/tasks/${id}`, send('DELETE')),
};
