// Thin API client. Every call either resolves with JSON (or null for 204)
// or throws an Error whose message is the server's error.message.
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

export const api = {
  listTasks: () => request('/tasks'),
  getStats: () => request('/tasks/stats'),
  createTask: (title) => request('/tasks', { method: 'POST', body: JSON.stringify({ title }) }),
  completeTask: (id) => request(`/tasks/${id}/complete`, { method: 'PUT' }),
  deleteTask: (id) => request(`/tasks/${id}`, { method: 'DELETE' }),
};
