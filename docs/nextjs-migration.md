# EduQuill Streamlit -> Next.js Migration

## Overview
The Streamlit UI has been migrated to a Next.js App Router frontend that communicates with the existing FastAPI backend over REST. Core features (chat, documents, voice) match the current Streamlit behavior, while placeholder pages remain for features that are not implemented in the backend.

## Streamlit -> Next.js Mapping

| Streamlit Page | Purpose | Next.js Route | File |
| --- | --- | --- | --- |
| `frontend/app.py` | Home / overview | `/` | `frontendNext/src/app/page.tsx` |
| `frontend/pages/1_chat.py` | Chat with RAG | `/chat` | `frontendNext/src/app/chat/page.tsx` |
| `frontend/pages/7_documents.py` | Document upload / library | `/documents` | `frontendNext/src/app/documents/page.tsx` |
| `frontend/pages/6_voice_assistant.py` | Voice assistant | `/voice` | `frontendNext/src/app/voice/page.tsx` |
| `frontend/pages/8_settings.py` | Settings | `/settings` | `frontendNext/src/app/settings/page.tsx` |
| `frontend/pages/0_login.py` | Login placeholder | `/login` | `frontendNext/src/app/login/page.tsx` |
| `frontend/pages/2_quiz_generator.py` | Quiz placeholder | `/quiz` | `frontendNext/src/app/quiz/page.tsx` |
| `frontend/pages/3_assessment.py` | Assessment placeholder | `/assessment` | `frontendNext/src/app/assessment/page.tsx` |
| `frontend/pages/4_study_plan.py` | Study plan placeholder | `/study-plan` | `frontendNext/src/app/study-plan/page.tsx` |
| `frontend/pages/5_recommendations.py` | Recommendations placeholder | `/recommendations` | `frontendNext/src/app/recommendations/page.tsx` |

## Data Flow (Textual Diagram)

1. User interacts with Next.js UI (Chat, Documents, Voice).
2. UI uses `src/lib/apiClient.ts` to call FastAPI endpoints.
3. FastAPI executes services (RAG, document ingestion, voice pipeline).
4. API responds with JSON payloads (and base64 audio for voice).
5. UI updates React state and caches (SWR, localStorage settings).

## Architecture Notes

- Routing: Next.js App Router (`src/app/*`).
- State and persistence:
  - Session-like settings are stored in `localStorage` via `SettingsProvider` (`src/lib/settings.tsx`).
  - Data fetching uses SWR for cache and revalidation.
- API client:
  - `src/lib/apiClient.ts` wraps fetch calls, normalizes errors, and handles uploads.
- Voice:
  - Browser recording uses the MediaRecorder API.
  - Voice requests call `/api/v1/voice/converse` and play returned audio.

## Local Development

### Backend
```bash
cd EduQuill
uvicorn backend.main:app --reload --port 8000
```

### Frontend
```bash
cd EduQuill/frontendNext
npm install
npm run dev
```

Open `http://localhost:3000`.

## Environment Variables

Copy `frontendNext/.env.local.example` to `frontendNext/.env.local` and adjust if needed:

- `NEXT_PUBLIC_API_BASE_URL` (default: `http://localhost:8000/api/v1`)
- `NEXT_PUBLIC_API_ROOT` (default: `http://localhost:8000`)

## Deployment Notes

- Build the frontend:
  ```bash
  npm run build
  npm run start
  ```
- The FastAPI backend must allow the deployed frontend origin in CORS.
- Ensure the backend is reachable by the frontend base URL.

## Known Gaps / TODO

- Auth endpoints are stubs in FastAPI (`backend/api/routes/auth.py`). The login page is intentionally disabled.
- Quiz, assessment, study plan, and recommendations are placeholders because backend routes are not implemented.
- Streamlit Local (Hands-Free) voice mode is not supported in browser; the UI notes the limitation.
- The template includes additional routes from the original Next.js starter. They are not linked from the EduQuill sidebar.
