import axios from 'axios';

const apiBaseUrl = (import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '');

const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 30000,
  headers: {
    'X-Requested-With': 'XMLHttpRequest',
  },
});

export { apiBaseUrl, apiClient };
