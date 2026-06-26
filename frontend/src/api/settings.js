import api from './axios'

export const settingsApi = {
  getVectorStore: () => api.get('/settings/vector-store'),
  setVectorStore: (mode) => api.post(`/settings/vector-store/${mode}`),
}
