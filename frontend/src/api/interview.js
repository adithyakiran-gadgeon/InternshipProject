import api from './axios'

export const interviewApi = {
  // multipart: doc_type + resume_file/jd_file
  upload: (formData) =>
    api.post('/interview/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  // trigger the LangGraph agent (async, poll status afterwards)
  generate: (sessionId, count = 9) =>
    api.post(`/interview/generate/${sessionId}?count=${count}`),

  status: (sessionId) => api.get(`/interview/status/${sessionId}`),

  questions: (sessionId) => api.get(`/interview/questions/${sessionId}`),

  // answers: [{ question_id, user_answer }]
  submit: (sessionId, answers) =>
    api.post(`/interview/submit/${sessionId}`, { answers }),

  results: (attemptId) => api.get(`/interview/results/${attemptId}`),

  dashboard: () => api.get('/interview/dashboard'),

  // join an employer assessment by share token or join code
  join: ({ code, token }) => api.post('/interview/join', { code, token }),
}
