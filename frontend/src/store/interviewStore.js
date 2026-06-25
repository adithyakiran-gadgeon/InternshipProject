import { create } from 'zustand'

// Holds the active mock-interview session: questions, the candidate's answers,
// and which question is on screen. Reset when starting a new session.
export const useInterviewStore = create((set, get) => ({
  sessionId: null,
  questions: [],
  answers: {},          // { question_id: text }
  currentIndex: 0,

  setSession: (sessionId) => set({ sessionId }),

  setQuestions: (questions) =>
    set({ questions, currentIndex: 0, answers: {} }),

  setAnswer: (questionId, text) =>
    set((s) => ({ answers: { ...s.answers, [questionId]: text } })),

  next: () =>
    set((s) => ({ currentIndex: Math.min(s.currentIndex + 1, s.questions.length - 1) })),

  prev: () =>
    set((s) => ({ currentIndex: Math.max(s.currentIndex - 1, 0) })),

  goTo: (i) => set({ currentIndex: i }),

  reset: () => set({ sessionId: null, questions: [], answers: {}, currentIndex: 0 }),

  // answers array shaped for the submit endpoint
  answersPayload: () => {
    const { questions, answers } = get()
    return questions.map((q) => ({
      question_id: q.id,
      user_answer: answers[q.id] || '',
    }))
  },
}))
