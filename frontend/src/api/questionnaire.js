import api from './axios'

export const questionnaireApi = {
  // POST /questionnaires/generate/{doc_id}?count=N
  generate: (documentId, count = 10) =>
    api.post(`/questionnaires/generate/${documentId}?count=${count}`),

  // GET /questionnaires/document/{doc_id}
  listForDocument: (documentId) =>
    api.get(`/questionnaires/document/${documentId}`),

  // GET /questionnaires/{qid}
  get: (id) => api.get(`/questionnaires/${id}`),

  // POST /questionnaires/{qid}/submit  — body: { answers: {question_id: answer} }
  submit: (id, answers) => api.post(`/questionnaires/${id}/submit`, { answers }),

  // GET /questionnaires/attempts/history
  listAttempts: () => api.get('/questionnaires/attempts/history'),

  // GET /questionnaires/attempts/{attempt_id}
  getAttempt: (attemptId) => api.get(`/questionnaires/attempts/${attemptId}`),
}
