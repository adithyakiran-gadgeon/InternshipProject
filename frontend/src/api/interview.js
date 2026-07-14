import api from './axios'

export const interviewApi = {
  // multipart: doc_type + resume_file/jd_file
  upload: (formData) =>
    api.post('/interview/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  // trigger the LangGraph agent (async, poll status afterwards)
  generate: (sessionId, count = 9, timeLimitMinutes = null) => {
    const params = new URLSearchParams({ count })
    if (timeLimitMinutes) params.set('time_limit_minutes', timeLimitMinutes)
    return api.post(`/interview/generate/${sessionId}?${params.toString()}`)
  },

  status: (sessionId) => api.get(`/interview/status/${sessionId}`),

  questions: (sessionId) => api.get(`/interview/questions/${sessionId}`),

  // answers: [{ question_id, user_answer }]
  submit: (sessionId, answers) =>
    api.post(`/interview/submit/${sessionId}`, { answers }),

  results: (attemptId) => api.get(`/interview/results/${attemptId}`),

  dashboard: () => api.get('/interview/dashboard'),

  // join an employer assessment by share token or join code, plus any
  // profile fields the test requires (age / dob / education)
  join: ({ code, token, age, dob, education }) =>
    api.post('/interview/join', { code, token, age, dob, education }),
}
