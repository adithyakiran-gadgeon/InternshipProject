import api from './axios'
import { useAuthStore } from '../store/authStore'

export const authApi = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  logout: () => {
    const refreshToken = useAuthStore.getState().refreshToken
    return api.post('/auth/logout', { refresh_token: refreshToken })
  },
  me: () => api.get('/auth/me'),
  refresh: (refreshToken) => api.post('/auth/refresh', { refresh_token: refreshToken }),
}
