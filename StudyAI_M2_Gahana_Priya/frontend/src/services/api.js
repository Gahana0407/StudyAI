import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

// Attach Bearer token automatically on every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('studyai_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 token expiry globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (
      error.response?.status === 401 &&
      !error.config?.url?.includes('/auth/login') &&
      !error.config?.url?.includes('/auth/register')
    ) {
      localStorage.removeItem('studyai_token');
      localStorage.removeItem('studyai_user');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const extractApiError = (err, fallback = 'Something went wrong.') =>
  err?.response?.data?.error || err?.message || fallback;

export const healthApi = {
  check: () => api.get('/health'),
};

export const authApi = {
  register: (payload) => api.post('/auth/register', payload),
  login: (payload) => api.post('/auth/login', payload),
  logout: () => api.post('/auth/logout'),
  me: () => api.get('/auth/me'),
  updateProfile: (payload) => api.put('/auth/profile', payload),
};

export const materialsApi = {
  uploadFile: (formData, onUploadProgress) =>
    api.post('/materials/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress,
    }),
  uploadText: (payload) => api.post('/materials/upload', payload),
  list: () => api.get('/materials'),
  get: (id) => api.get(`/materials/${id}`),
  remove: (id) => api.delete(`/materials/${id}`),
};

export const summariesApi = {
  generate: (materialId) =>
    api.post('/summaries/generate', { material_id: materialId }),
  list: (materialId) =>
    api.get('/summaries', { params: materialId ? { material_id: materialId } : {} }),
  get: (id) => api.get(`/summaries/${id}`),
};

export const flashcardsApi = {
  generate: (payload) => api.post('/flashcards/generate', payload),
  list: (params = {}) => api.get('/flashcards', { params }),
  updateStatus: (id, status) => api.put(`/flashcards/${id}`, { status }),
};

export const quizzesApi = {
  generate: (payload) => api.post('/quizzes/generate', payload),
  get: (quizId) => api.get(`/quizzes/${quizId}`),
  submit: (quizId, answers) => api.post(`/quizzes/${quizId}/submit`, { answers }),
  history: () => api.get('/quizzes/history'),
  results: (quizId) => api.get(`/quizzes/${quizId}/results`),
};

export const scheduleApi = {
  generate: (payload) => api.post('/schedule/generate', payload),
  get: () => api.get('/schedule'),
  toggleTask: (scheduleId, taskId, completed) =>
    api.put(`/schedule/${scheduleId}/tasks/${taskId}`, { completed }),
};

export const analyticsApi = {
  overview: () => api.get('/analytics/overview'),
  performance: () => api.get('/analytics/performance'),
  weakTopics: () => api.get('/analytics/weak-topics'),
};

export default api;
