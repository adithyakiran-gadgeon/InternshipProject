# DocQA Frontend

React + Vite + Tailwind frontend for the DocQA Agentic Document Q&A system.

## Tech stack

| Layer | Library |
|---|---|
| Framework | React 18 + Vite |
| Routing | React Router v6 |
| State | Zustand (persisted auth, chat store) |
| Forms | React Hook Form + Zod validation |
| HTTP | Axios with JWT interceptors + silent refresh |
| Styling | Tailwind CSS v3 |
| File upload | React Dropzone |
| Markdown | React Markdown |
| Toasts | React Hot Toast |

## Project structure

```
src/
├── api/          # Axios instance + per-domain API modules
├── components/
│   ├── auth/     # Auth-related components
│   ├── chat/     # ChatSidebar, ChatWindow, MessageBubble
│   ├── documents/# DocumentCard, DocumentUpload
│   ├── layout/   # Navbar, ProtectedRoute
│   ├── questionnaire/ # QuestionRenderer, GenerateConfig, AttemptHistory
│   └── ui/       # Shared: Spinner, EmptyState, ConfirmModal, etc.
├── hooks/        # useStreamingChat, useDocumentStatus
├── pages/        # Login, Register, Dashboard, Chat, Questionnaire, Results
├── store/        # Zustand stores (authStore, chatStore)
└── utils/        # formatters, score helpers, error extractors
```

## Local dev

```bash
cp .env.example .env
npm install
npm run dev        # http://localhost:5173
```

Backend must be running at `http://localhost:8000` (proxied via Vite).

## Docker

```bash
# Build image
docker build -t docqa-frontend .

# Or use compose (starts frontend + backend together)
docker-compose up --build
```

## Environment variables

| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Backend base URL (dev only; in prod the nginx proxy handles it) |

## Pages

| Route | Description |
|---|---|
| `/login` | JWT sign-in with form validation |
| `/register` | Account creation with password rules |
| `/dashboard` | Document grid with upload, search, delete |
| `/chat/:documentId` | Agentic Q&A with streaming SSE, session history |
| `/questionnaire/:documentId` | Configure + take AI-generated quiz |
| `/results/:questionnaireId/:attemptId` | Score ring, per-question breakdown, history |

## Key features

- **JWT auth** with silent refresh (queued retry on 401)
- **SSE streaming** chat — token-by-token response rendering
- **Drag-and-drop upload** with per-file progress bars
- **Session management** — rename, delete, switch conversations
- **4 question types** — multiple choice, checkbox, short answer, long answer
- **Results page** — animated score ring, expandable per-question review
- **Attempt history** — retake and compare past scores
- **Fully responsive** — works on mobile and desktop
