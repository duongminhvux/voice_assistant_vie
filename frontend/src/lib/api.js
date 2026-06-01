const API_BASE = import.meta.env.VITE_API_BASE || '/api';

class ApiClient {
  token = localStorage.getItem('token');

  setToken(token) { this.token = token; }

  async request(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (!(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
    if (this.token) headers.Authorization = `Bearer ${this.token}`;

    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch { data = text; }
    if (!res.ok) throw new Error(data?.detail || data?.message || res.statusText);
    return data;
  }

  get(path) { return this.request(path); }
  post(path, payload) { return this.request(path, { method: 'POST', body: JSON.stringify(payload) }); }
}

export const api = new ApiClient();
