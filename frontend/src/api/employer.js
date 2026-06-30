import api from './axios'

export const employerApi = {
  // multipart: title, count, jd_file
  createTest: (formData) =>
    api.post('/employer/tests', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  listTests: () => api.get('/employer/tests'),

  testResults: (sessionId) => api.get(`/employer/tests/${sessionId}/results`),

  attemptDetail: (attemptId) => api.get(`/employer/attempts/${attemptId}`),
}
