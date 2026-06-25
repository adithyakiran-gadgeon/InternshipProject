import api from './axios'

export const settingsApi = {
  getStorageMode: () => api.get('/settings/storage-mode'),
  setStorageMode: (mode) => api.post(`/settings/storage-mode/${mode}`),
}
