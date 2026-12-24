import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const axiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
});

axiosInstance.interceptors.request.use(
  (config) => {
    const stored = localStorage.getItem('nilemart_tokens');
    if (stored) {
      try {
        const { access } = JSON.parse(stored);
        config.headers.Authorization = `Bearer ${access}`;
      } catch {
        // ignore malformed token storage
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Shared by all requests, so parallel 401s trigger only one refresh.
let refreshPromise = null;

function refreshTokens() {
  if (!refreshPromise) {
    const stored = JSON.parse(localStorage.getItem('nilemart_tokens'));
    refreshPromise = axios
      .post(`${API_BASE_URL}/auth/token/refresh/`, { refresh: stored.refresh })
      .then(({ data }) => {
        // data holds the new access AND the new refresh token.
        localStorage.setItem('nilemart_tokens', JSON.stringify({ ...stored, ...data }));
        return data.access;
      })
      .finally(() => { refreshPromise = null; });
  }
  return refreshPromise;
}

axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      if (localStorage.getItem('nilemart_tokens')) {
        try {
          const access = await refreshTokens();
          original.headers.Authorization = `Bearer ${access}`;
          return axiosInstance(original);
        } catch {
          localStorage.removeItem('nilemart_tokens');
          localStorage.removeItem('nilemart_user');
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export default axiosInstance;