
import axios from 'axios';

const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000/api/';

const resolveApiBaseUrl = (rawUrl) => {
  const trimmed = typeof rawUrl === 'string' ? rawUrl.trim() : '';
  if (!trimmed) return DEFAULT_API_BASE_URL;
  return `${trimmed.replace(/\/+$/, '')}/`;
};

const BASE_URL = resolveApiBaseUrl(import.meta.env.VITE_API_BASE_URL);
const PUBLIC_AUTH_ENDPOINTS = new Set(['login', 'register', 'token/refresh']);

const normalizeEndpointPath = (url = '') => {
  const withoutOrigin = url.startsWith(BASE_URL) ? url.slice(BASE_URL.length) : url;
  return withoutOrigin.split('?')[0].replace(/^\/+/, '').replace(/\/+$/, '');
};

const isPublicAuthRequest = (config) =>
  PUBLIC_AUTH_ENDPOINTS.has(normalizeEndpointPath(config?.url));

const getNormalizedBrowserPath = () => {
  const pathname = window.location.pathname || '/';
  const trimmed = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname;
  return trimmed || '/';
};

const api = axios.create({
  baseURL: BASE_URL,
});

const refreshClient = axios.create({
  baseURL: BASE_URL,
});

api.interceptors.request.use((config) => {
  if (isPublicAuthRequest(config)) {
    if (config.headers) {
      delete config.headers.Authorization;
    }
    return config;
  }

  const token = localStorage.getItem('access_token');

  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (
      error.response?.status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      isPublicAuthRequest(originalRequest)
    ) {
      return Promise.reject(error);
    }

    const refreshToken = localStorage.getItem('refresh_token');

    if (!refreshToken) {
      localStorage.removeItem('access_token');
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = refreshClient
          .post('token/refresh/', {
            refresh: refreshToken,
          })
          .then((response) => {
            const newAccessToken = response.data.access;
            localStorage.setItem('access_token', newAccessToken);

            if (response.data.refresh) {
              localStorage.setItem(
                'refresh_token',
                response.data.refresh
              );
            }

            return newAccessToken;
          })
          .finally(() => {
            refreshPromise = null;
          });
      }

      const newAccessToken = await refreshPromise;

      originalRequest.headers = originalRequest.headers || {};
      originalRequest.headers.Authorization =
        `Bearer ${newAccessToken}`;

      return api(originalRequest);
    } catch (refreshError) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');

      // Redirect only when on a protected route.
      if (!originalRequest._skipAuthRedirect && getNormalizedBrowserPath() === '/dashboard') {
        try {
          sessionStorage.setItem('hm_session_expired', '1');
        } catch {
          // Ignore storage unavailability
        }
        window.location.href = '/login';
      }

      return Promise.reject(refreshError);
    }
  }
);

export default api;