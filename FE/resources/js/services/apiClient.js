import axios from 'axios';

const apiBaseUrl = (import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '');

const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 30000,
  headers: {
    'X-Requested-With': 'XMLHttpRequest',
  },
});

let sessionExpiredHandler = null;

export function setSessionExpiredHandler(handler) {
  sessionExpiredHandler = handler;
}

function isSessionExpiredResponse(error) {
  const detail = error?.response?.data?.detail;
  return (
    error?.response?.status === 401
    && typeof detail === 'string'
    && detail.toLowerCase().includes('session expired')
  );
}

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (isSessionExpiredResponse(error)) {
      sessionExpiredHandler?.();
    }
    return Promise.reject(error);
  },
);

export { apiBaseUrl, apiClient };
