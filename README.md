# EduQuill — AI-Powered Adaptive Study Planner 📅🤖

> An intelligent study planning system that reads course documents, extracts chapters via LLM, scans school timetables with OCR, links chapters to exams, and generates optimized study schedules using **Google OR-Tools constraint programming**. When a student misses a session, the entire future schedule is **automatically rebuilt** to recover lost study time.

EduQuill ships with **two frontends**: the original **Streamlit** prototype and a production-ready **Next.js 16** web application (Bootstrap 5). Both consume the same FastAPI backend.

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Proposed Solution](#proposed-solution)
- [System Architecture](#system-architecture)
- [Technologies & Tools](#technologies--tools)
- [Methodology](#methodology)
  - [1. Document Ingestion Pipeline](#1-document-ingestion-pipeline)
  - [2. Chapter & Section Extraction](#2-chapter--section-extraction)
  - [3. School Schedule OCR Extraction](#3-school-schedule-ocr-extraction)
  - [4. Exam–Chapter Linking](#4-examchapter-linking)
  - [5. OR-Tools Constraint-Based Scheduling](#5-or-tools-constraint-based-scheduling)
  - [6. Adaptive Rescheduling on Missed Sessions](#6-adaptive-rescheduling-on-missed-sessions)
  - [7. RAG-Powered Conversational Chat](#7-rag-powered-conversational-chat)
- [Project Structure](#project-structure)
- [Installation & Setup](#installation--setup)
- [Usage Workflow](#usage-workflow)
- [API Reference](#api-reference)
- [Screenshots](#screenshots)
- [License](#license)

---

## Problem Statement

Students face several challenges when organizing their study time:

1. **Manual planning is error-prone** — students estimate study durations poorly and fail to account for difficulty variations across chapters.
2. **School schedules create complex constraints** — available study windows depend on blocked school hours that vary daily.
3. **Exam priorities shift over time** — chapters linked to imminent exams should be prioritized, but students rarely re-order their plans.
4. **Missed sessions cascade** — when a student skips a session, the rest of the plan becomes misaligned, and catching up requires complete reorganization.
5. **Course material is unstructured** — PDFs and textbooks don't come with built-in time estimates or difficulty ratings.

---

## Proposed Solution

EduQuill addresses each problem with a specific technical solution:

| Problem | Solution | Technology |
|---------|----------|------------|
| Poor time estimation | LLM-based section extraction with realistic minute-level estimates | Groq (Llama 3.1) |
| Complex schedule constraints | Constraint programming solver | Google OR-Tools CP-SAT |
| Shifting exam priorities | Dynamic priority calculation based on exam proximity | Custom priority engine |
| Missed session cascading | Full future schedule rebuild when sessions are missed | OR-Tools re-solve |
| Unstructured course material | Automated document processing with OCR + chunking + embeddings | PaddleOCR + LangChain + ChromaDB |

---

## System Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│                    FRONTEND — Next.js 16 (primary)                         │
│                    http://localhost:3000                                    │
│                                                                            │
│  ┌────────────────┐ ┌──────────────┐ ┌─────────────────┐ ┌─────────────┐  │
│  │ Study Planner  │ │ Dashboard    │ │ Document Mgmt   │ │ RAG Chat    │  │
│  │ chat + calendar│ │ analytics,   │ │ upload, list,   │ │ ask questions│  │
│  │ day selector,  │ │ progress ring│ │ multi-format    │ │ over docs   │  │
│  │ ✅/❌ buttons  │ │ subject bars │ │ PDF/TXT/PNG     │ │             │  │
│  └───────┬────────┘ └──────┬───────┘ └────────┬────────┘ └──────┬──────┘  │
│          │                 │                   │                 │         │
│          └─────────── fetch() → apiClient.ts ──┘─────────────────┘         │
│                       (typed helpers, field mapping)                        │
│  Tech: React 18 · Bootstrap 5 · SCSS · SWR                                │
└──────────────────────────────┬─────────────────────────────────────────────┘
                               │
┌──────────────────────────────┼─────────────────────────────────────────────┐
│                    FRONTEND — Streamlit (legacy prototype)                  │
│                    http://localhost:8501                                    │
│  Same feature set (study plan, RAG chat, documents, quiz, assessment)      │
│  Tech: Streamlit 1.29 · Plotly · Pandas                                    │
└──────────────────────────────┼─────────────────────────────────────────────┘
                               │  HTTP REST / JSON
┌──────────────────────────────▼─────────────────────────────────────────────┐
│                        BACKEND (FastAPI)                                    │
│                        http://localhost:8000                                │
│                                                                            │
│  ┌──── API Layer (FastAPI Routes) ──────────────────────────────────┐      │
│  │ POST /extract-chapters    POST /extract-schedule                  │      │
│  │ POST /generate            POST /mark-session                      │      │
│  │ POST /reschedule          POST /chat                              │      │
│  │ POST /documents/upload    GET  /documents/list                    │      │
│  │ GET  /plans               GET  /plan/{id}                         │      │
│  └──────────────┬───────────────────────────────┬───────────────────┘      │
│                 │                               │                          │
│  ┌──── Agent Layer ────────┐    ┌──── Service Layer ─────────────────┐     │
│  │                         │    │                                     │     │
│  │  StudyPlanAgent         │    │  DocumentProcessor                  │     │
│  │  ├─ extract chapters    │    │  ├─ PaddleOCR (primary, table-aware)│     │
│  │  ├─ extract schedule    │    │  ├─ Tesseract (fallback)            │     │
│  │  ├─ generate plan       │    │  └─ PyPDF / PyMuPDF                 │     │
│  │  ├─ mark session        │    │                                     │     │
│  │  └─ reschedule (OR-Tools│    │  ChunkingService                    │     │
│  │     full rebuild)       │    │  └─ RecursiveCharacterTextSplit     │     │
│  │                         │    │                                     │     │
│  │  RAGAgent               │    │  EmbeddingService                   │     │
│  │  └─ vector search + LLM │    │  └─ all-MiniLM-L6-v2               │     │
│  │                         │    │                                     │     │
│  └─────────────────────────┘    │  VectorStore (ChromaDB)             │     │
│                                 │  RetrievalService (RAG)             │     │
│  ┌──── Core Layer ──────────┐   │  StudyScheduler (OR-Tools CP-SAT)   │     │
│  │ LLMManager (Groq/Ollama) │   │                                     │     │
│  │ ConversationMemory       │   └─────────────────────────────────────┘     │
│  │ Prompt Templates         │                                               │
│  └──────────────────────────┘                                               │
└────────────────────────────────────────────────────────────────────────────┘
                               │
┌──────────────────────────────▼─────────────────────────────────────────────┐
│                         DATA LAYER                                         │
│  ┌──────────────┐  ┌────────────────┐  ┌───────────────────────────────┐   │
│  │ ChromaDB     │  │ File System    │  │ In-Memory State               │   │
│  │ (vectors,    │  │ (data/uploads/ │  │ (_active_plans,               │   │
│  │  embeddings) │  │  PDF/TXT/PNG)  │  │  _conversation_states)        │   │
│  └──────────────┘  └────────────────┘  └───────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## Technologies & Tools

### Backend Stack

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **Python** | 3.10+ | Primary language for backend and frontend |
| **FastAPI** | ≥ 0.109 | Asynchronous REST API framework, handles all HTTP endpoints |
| **Uvicorn** | ≥ 0.24 | ASGI server running FastAPI with hot-reload |
| **Pydantic** | ≥ 2.7 | Request/response data validation and serialization |
| **python-dotenv** | ≥ 1.0 | Environment variable management (.env files) |

### AI & LLM

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **LangChain** | ≥ 0.3 | LLM orchestration framework — prompt chaining, document loaders, text splitters, vector store integration |
| **LangChain-Groq** | ≥ 0.2 | Groq cloud LLM provider integration |
| **LangChain-Ollama** | ≥ 0.2 | Local Ollama LLM provider integration |
| **LangChain-Chroma** | ≥ 0.2 | ChromaDB vector store integration via LangChain |
| **LangChain-HuggingFace** | ≥ 0.1 | HuggingFace embedding model integration |
| **Groq SDK** | ≥ 0.4 | Cloud API for **Llama 3.1 8B Instant** — used for chapter extraction, schedule parsing, and chat |
| **Ollama** | ≥ 0.1 | Alternative local LLM inference (no API key, runs on user's machine) |

### Embeddings & Vector Store

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **sentence-transformers** | ≥ 2.2 | Provides the **all-MiniLM-L6-v2** model for generating 384-dimensional sentence embeddings |
| **ChromaDB** | ≥ 0.4 | Persistent vector database — stores document chunks as embeddings for similarity search |
| **huggingface-hub** | Latest | Model downloading and caching |

### OCR & Document Processing

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **PaddleOCR** | ≥ 3.4 | **Primary OCR engine** — extracts text from school timetable images (PNG/JPG), with **spatial table reconstruction** (bounding box row/column grouping), multi-language (French/English), angle correction |
| **PaddlePaddle** | ≥ 3.3 | Deep learning framework required by PaddleOCR |
| **Tesseract (pytesseract)** | ≥ 0.3 | **Fallback OCR engine** — used when PaddleOCR is unavailable |
| **PyMuPDF (fitz)** | ≥ 1.24 | PDF page rendering to image for OCR processing |
| **PyPDF2 / pypdf** | ≥ 3.0 | Standard PDF text extraction (non-scanned PDFs) |
| **python-docx** | ≥ 1.1 | Word document processing |

### Scheduling & Optimization

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **Google OR-Tools** | Latest | **Constraint Programming (CP-SAT)** solver — generates optimal study schedules respecting availability, school blocks, exam priorities, and break requirements. Also used for full schedule rebuilds on missed sessions |

### Frontend Stack — Next.js (primary)

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **Next.js** | 16.1 | React-based production frontend — App Router, server components |
| **React** | 18 | Component-based UI (study plan page, dashboard, document manager, chat) |
| **TypeScript** | 5 | Static typing for all frontend code |
| **Bootstrap** | 5.3 | Responsive layout and component library (cards, buttons, modals) |
| **SCSS** | — | Custom theming via `eduquill.scss` (dark/light mode support) |
| **SWR** | — | Data fetching & caching for dashboard analytics |
| **Vitest** | — | Unit testing framework |

### Frontend Stack — Streamlit (legacy prototype)

| Technology | Version | Role in Project |
|------------|---------|-----------------|
| **Streamlit** | 1.29 | Multi-page interactive web application — sidebar controls, session cards, progress tracking |
| **Pandas** | 2.1 | Data manipulation for analytics and schedule display |
| **Plotly** | 5.18 | Interactive charts for progress analytics (subject distribution, completion rate) |
| **Matplotlib** | 3.8 | Additional visualization support |
| **Requests** | 2.31 | HTTP client for communicating with Backend API |

### Development Tools

| Tool | Purpose |
|------|---------|
| **VS Code** | Primary IDE with task definitions for backend/frontend launch |
| **pytest** | Unit testing framework |
| **black** | Code formatting |
| **flake8** | Linting |
| **mypy** | Static type checking |
| **loguru** | Structured logging |

---

## Methodology

### 1. Document Ingestion Pipeline

**Goal:** Transform raw course files (PDF, TXT, images) into searchable vector embeddings.

```
Input: PDF / TXT / PNG / JPG file
         │
         ▼
┌─────────────────────────┐
│ File Type Detection      │
│ (extension-based)        │
└────┬───────────┬────────┘
     │           │
   Text        Image / Scanned PDF
     │                │
     │         ┌──────▼──────────┐
     │         │ PaddleOCR       │
     │         │ • use_angle_cls │  Corrects tilted photos
     │         │ • lang='fr'     │  French + English support
     │         │ • Table-aware   │  Spatial row/col grouping
     │         └──────┬──────────┘
     │                │
     │         (Fallback: Tesseract via PyMuPDF)
     │                │
     └───────┬────────┘
             ▼
┌─────────────────────────┐
│ RecursiveCharacterText   │
│ Splitter                 │
│ • chunk_size = 400       │  Characters per chunk
│ • chunk_overlap = 50     │  Overlap for context continuity
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ all-MiniLM-L6-v2        │
│ HuggingFace Embeddings  │
│ • 384 dimensions         │  Cached with @lru_cache
│ • Sentence-level         │
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ ChromaDB                 │
│ • Collection:            │
│   eduquill_knowledge_base│
│ • Persist: data/chroma/  │
└─────────────────────────┘
```

**Why these choices:**
- **PaddleOCR over Tesseract** as primary: better accuracy on tabular layouts (school timetables are tables), built-in angle detection, native multi-language support
- **400-char chunks with 50-char overlap**: small enough for precise retrieval, large enough to retain context
- **all-MiniLM-L6-v2**: fast, lightweight (22M params), strong performance on semantic similarity benchmarks, runs on CPU

---

### 2. Chapter & Section Extraction

**Goal:** From a course document, extract a structured list of sections with study time estimates and difficulty ratings.

**Approach:** Send the document text to the LLM with a carefully engineered prompt that enforces:

- **1 document = 1 chapter** (the filename/title is the parent chapter)
- The LLM identifies **sections/parts** within the chapter
- For each section:
  - `name` — descriptive section title
  - `estimated_minutes` — realistic study time (range: 3–60 minutes)
  - `difficulty` — 1 (trivial) to 5 (very advanced)
  - `key_concepts` — main ideas to master

**Prompt engineering rules:**
- Time guidelines embedded in prompt: introduction = 5–10 min, theorem = 15–30 min, exercises = 20–45 min
- Output format: strict JSON array
- The LLM is instructed to **never** assign 1+ hours to a single section
- Difficulty rating considers: number of new concepts, mathematical complexity, prerequisite requirements

**Output example:**
```json
[
  {
    "name": "Définition et propriétés des intégrales",
    "estimated_minutes": 25,
    "difficulty": 3,
    "key_concepts": ["intégrale définie", "théorème fondamental", "aire sous la courbe"]
  },
  {
    "name": "Exercices d'application",
    "estimated_minutes": 40,
    "difficulty": 4,
    "key_concepts": ["calcul d'intégrales", "changement de variable"]
  }
]
```

---

### 3. School Schedule OCR Extraction

**Goal:** Extract blocked time slots from a photo of a school timetable.

**Pipeline:**

```
School Timetable (PNG/JPG/PDF)
         │
         ▼
┌─────────────────────────┐
│ PaddleOCR               │
│ • Detects text regions   │
│ • Reads bounding boxes   │
│ • Groups by Y → rows     │  (same vertical position = same row)
│ • Sorts by X → columns   │  (left-to-right within each row)
│ • Tab-separated output   │  (preserves table structure)
└────────────┬────────────┘
         │
         ▼  (table-structured OCR text, up to 8000 chars)
┌─────────────────────────┐
│ LLM Schedule Parser      │
│ (Groq Llama 3.1)         │
│                           │
│ Prompt instructs:         │
│ • Identify day columns    │
│ • Extract time slots      │
│ • Map subjects to hours   │
│ • Output structured JSON  │
└────────────┬────────────┘
         │
         ▼
{
  "school_start": "08:00",
  "school_end": "17:00",
  "blocked_slots": [
    {"day": "monday", "start_hour": 8, "start_minute": 0,
     "end_hour": 10, "end_minute": 0, "subject": "Mathématiques"},
    {"day": "monday", "start_hour": 10, "start_minute": 0,
     "end_hour": 12, "end_minute": 0, "subject": "Physique"},
    ...
  ],
  "available_times": ["18:00-21:00"]
}
```

**Why send full text to LLM (not vector search):** Schedule images are small, structured data. Vector similarity search would fragment the table across unrelated chunks. Sending the full OCR text (truncated at 8000 chars) ensures the LLM sees the complete timetable for accurate parsing.

**Table reconstruction algorithm (PaddleOCR):**
PaddleOCR returns bounding box coordinates for each detected text block. The `_reconstruct_table_from_ocr()` method:
1. Computes the center (Y, X) of each bounding box
2. Sorts all blocks by Y-coordinate
3. Groups blocks into rows using a threshold: blocks within `0.6 × avg_height` of each other = same row
4. Within each row, sorts blocks by X-coordinate (left → right)
5. Joins columns with tab characters (`\t`), rows with newlines

This produces output like:
```
Lundi\tMardi\tMercredi\tJeudi\tVendredi
09:00 - 12:15\t09:00 - 12:15\t09:00 - 12:15\t09:00 - 12:15\t09:00 - 12:15
INITIATION AUX ERP&CRM\tBUSINESS INTELLIGENCE\tSÉRIES TEMPORELLES\tDATA MARKETING\tADMINISTRATION DES RÉSEAUX
```
which the LLM can parse as a proper table.

---

### 4. Exam–Chapter Linking

**Goal:** Associate exams with specific chapters so the scheduler can prioritize revision.

**Frontend implementation:**
- Two selection modes via `st.radio`:
  - **📖 Chapitres entiers** — select parent chapters (e.g., "Récursivité") and all their sections are automatically included
  - **📄 Sections individuelles** — select specific sections (e.g., "Récursivité → Définition")
- Students pick whichever granularity suits their exam scope
- Each exam stores: `subject`, `date`, `chapters[]` (list of linked section names resolved from selection)

**Backend priority calculation:**

The scheduler computes chapter priority dynamically based on exam dates:

```
For each exam:
    days_until_exam = exam.date - today

    For each chapter:
        if chapter is linked to exam (by name, partial match, or subject match):
            if days_until_exam ≤ 7:   → priority = CRITICAL (5)
            if days_until_exam ≤ 14:  → priority = HIGH     (4)
            if days_until_exam ≤ 21:  → priority = MEDIUM   (3)
```

**Matching strategies:**
1. Exact name match (`chapter.name == exam_chapter`)
2. Partial/substring match (`exam_chapter_name in chapter.name` or vice versa)
3. Subject match (`chapter.subject == exam.subject`) — catches all chapters of a subject for that exam

---

### 5. OR-Tools Constraint-Based Scheduling

**Goal:** Generate an optimal study schedule that respects all constraints.

**Engine:** Google OR-Tools **CP-SAT** (Constraint Programming — Satisfiability)

**Data Model:**

```python
@dataclass
class Chapter:
    id: str
    name: str
    subject: str
    estimated_hours: float      # Total study time needed
    difficulty: int             # 1-5
    priority: Priority          # LOW, MEDIUM, HIGH, CRITICAL
    color: str                  # For UI display

@dataclass
class ExamInfo:
    subject: str
    date: date
    chapters: List[str]         # Linked chapter names
    weight: float               # Exam importance

@dataclass
class ScheduledSession:
    id: str
    date: date
    start_time: str             # "HH:MM"
    end_time: str               # "HH:MM"
    chapter: Optional[Chapter]
    session_type: SessionType   # STUDY, BREAK, REVIEW, EXAM
    subject: str
    topic: str
```

**Algorithm:**

```
INPUT:
  chapters[]          — with hours, difficulty, priority
  availability{}      — day_of_week → list of "HH:MM-HH:MM" ranges
  blocked_slots[]     — from school schedule OCR
  exams[]             — with dates and linked chapters
  session_duration    — default 60 minutes
  break_rules         — short break every session, long break every N sessions

PROCESS:
  1. Parse availability strings → TimeSlot objects
  2. Calculate chapter priorities from exam dates
  3. Sort chapters by (priority DESC, difficulty DESC)
  4. For each day in [start_date, end_date]:
       For each available time slot on this day:
         Skip if blocked by school schedule
         While slot has enough time for a session:
           a. Pick next chapter (highest priority with remaining hours)
           b. Create study session
           c. Deduct session_duration from chapter's remaining hours
           d. Add break (short or long depending on count)
  5. Add review sessions 1 day before each exam
  6. Sort all sessions by (date, start_time)

OUTPUT:
  List[ScheduledSession] — complete calendar with study + break + review sessions
```

**Break scheduling:**
- Short break (15 min) after every study session
- Long break (30 min) after every N consecutive sessions (configurable, default N=3)
- Lunch breaks respected via school schedule blocked slots

---

### 6. Adaptive Rescheduling on Missed Sessions

**Goal:** When a student misses a session, rebuild the entire future schedule to compensate — no manual replanning needed.

**This is the core innovation of EduQuill.** Instead of simply appending makeup sessions (which risk overlaps and priority drift), the system performs a **full OR-Tools re-solve**.

**Algorithm:**

```
TRIGGER: Student clicks ❌ on a session

STEP 1 — Classify sessions:
  past_sessions[]     ← completed + missed + today's sessions  (FROZEN)
  future_sessions[]   ← all scheduled study sessions after today (TO REPLAN)
  missed_topic        ← the missed session's topic, duration, objectives

STEP 2 — Build combined topic list:
  all_topics = []
  all_topics += missed_topic    (priority BOOSTED, difficulty +1)
  all_topics += future_topics   (keep original priority)

STEP 3 — Re-solve with OR-Tools:
  new_schedule = create_schedule_from_input(
      topics = all_topics,
      availability = original_availability,
      start_date = tomorrow,
      end_date = original_end_date,
      school_schedule = original_school_schedule,
      exams = original_exams         ← priorities recalculated
  )

STEP 4 — Rebuild plan:
  final_sessions = past_sessions + new_schedule
  Sort by (date, start_time)
  Mark makeup sessions with 🔄 badge and #FF6B6B color

STEP 5 — Update frontend:
  Replace entire plan in session state
  Reset session status tracking
  Show toast: "🔄 Schedule reorganized: X makeup + Y future sessions replanned"
```

**Why full rebuild instead of append:**
- **No overlaps:** Future slots are freed and re-assigned optimally
- **Priority recalculation:** Exam-linked chapters may have shifted priority since the original plan was made
- **Load balancing:** Missed content is distributed evenly across remaining days, not crammed into the next available slot

---

### 7. RAG-Powered Conversational Chat

**Goal:** Let students ask questions about their uploaded course materials and get accurate, sourced answers.

**Pipeline:**

```
User Question: "What is the fundamental theorem of calculus?"
         │
         ▼
┌──────────────────────────┐
│ ChromaDB Similarity Search│
│ • Query embedding via     │
│   all-MiniLM-L6-v2        │
│ • Top-k relevant chunks   │
└────────────┬─────────────┘
             ▼
┌──────────────────────────┐
│ Context Assembly          │
│ • Retrieved chunks        │
│ • Conversation history    │
│   (ConversationMemory)    │
│ • System prompt           │
│   (EduQuill persona)      │
└────────────┬─────────────┘
             ▼
┌──────────────────────────┐
│ LLM Generation            │
│ • Groq: llama-3.1-8b      │
│   -instant                 │
│ • Temperature: 0.7         │
│ • Grounded in context      │
└────────────┬─────────────┘
             ▼
Answer with source attribution
```

---

## Project Structure

```
EduQuill/
├── backend/
│   ├── main.py                          # FastAPI app, CORS, router registration
│   ├── requirements.txt                 # Backend Python dependencies
│   │
│   ├── agents/                          # AI Agent layer (BaseAgent → specialized)
│   │   ├── base_agent.py                # Abstract base class: async process()
│   │   ├── study_plan_agent.py          # ★ Core: chapter extraction, schedule parsing,
│   │   │                                #   plan generation, mark-session, reschedule
│   │   ├── rag_agent.py                 # RAG chatbot: vector search + LLM response
│   │   ├── quiz_agent.py                # Quiz generation agent
│   │   ├── assessment_agent.py          # Knowledge assessment agent
│   │   ├── recommendation_agent.py      # Study recommendations agent
│   │   ├── translation_agent.py         # Multi-language translation agent
│   │   └── voice_agent.py               # Voice assistant agent
│   │
│   ├── api/routes/                      # REST API endpoint definitions
│   │   ├── study_plan.py                # /study-plan/* routes (generate, reschedule, etc.)
│   │   ├── documents.py                 # /documents/upload, /documents/list
│   │   ├── chat.py                      # /chat RAG endpoint
│   │   ├── auth.py                      # User authentication routes
│   │   └── assessment.py                # Assessment endpoints
│   │
│   ├── core/                            # Infrastructure
│   │   ├── llm_manager.py               # get_llm() factory → Groq or Ollama
│   │   ├── memory.py                    # ConversationMemory for multi-turn chat
│   │   ├── config.py                    # App configuration & settings
│   │   ├── auth.py                      # Authentication logic
│   │   └── prompts.py                   # System prompts (EDUQUILL_SYSTEM_PROMPT)
│   │
│   ├── services/                        # Business logic
│   │   ├── document_processor.py        # ★ File processing: PaddleOCR (table-aware) + Tesseract + PyPDF
│   │   ├── chunking.py                  # RecursiveCharacterTextSplitter (400/50)
│   │   ├── embeddings.py                # all-MiniLM-L6-v2 embeddings (@lru_cache)
│   │   ├── vector_store.py              # ChromaDB CRUD operations
│   │   ├── retrieval.py                 # RAG retrieval: vector search + context formatting
│   │   ├── scheduler.py                 # ★ OR-Tools CP-SAT study scheduler
│   │   ├── audio_pipeline.py            # Voice audio processing pipeline
│   │   ├── vad.py                       # Voice activity detection
│   │   └── voice_utils.py               # Voice assistant utilities
│   │
│   ├── schemas/                         # Pydantic models (StudyPlan, StudySession, etc.)
│   └── models/                          # Database models
│
├── frontendNext/                        # ★ Next.js 16 frontend (primary)
│   ├── package.json                     # Node.js dependencies
│   ├── tsconfig.json                    # TypeScript configuration
│   ├── next.config.js                   # Next.js settings (API proxy, etc.)
│   ├── vitest.config.ts                 # Vitest test configuration
│   │
│   └── src/
│       ├── app/                         # Next.js App Router pages
│       │   ├── study-plan/page.tsx       # ★ Study planner: chat + calendar + ✅/❌
│       │   ├── dashboard/page.tsx        # Analytics: progress ring, subject bars, daily load
│       │   ├── documents/page.tsx        # Document upload & management
│       │   └── ...                      # Other routes (login, quiz, assessment, etc.)
│       │
│       ├── components/                  # Reusable React components
│       ├── lib/
│       │   └── apiClient.ts             # Typed API helpers (field mapping backend → frontend)
│       └── helper/                      # Utility functions
│
├── frontend/                            # Streamlit frontend (legacy prototype)
│   ├── app.py                           # Streamlit main entry point
│   ├── requirements.txt                 # Frontend Python dependencies
│   ├── pages/
│   │   ├── 4a_enhanced_study_plan.py    # ★ Main study planner page
│   │   ├── 1_chat.py                    # RAG chat interface
│   │   ├── 7_documents.py               # Document management UI
│   │   └── ...                          # Other pages (quiz, assessment, voice, etc.)
│   ├── components/                      # Reusable Streamlit components
│   └── utils/                           # API client, auth, formatting helpers
│
├── data/
│   ├── chroma/                          # ChromaDB persistent vector storage
│   ├── uploads/                         # Uploaded documents (PDF/TXT/PNG)
│   └── models/                          # Local model cache
│
├── tests/                               # Test suite
│   └── test_voice_pipeline.py           # Voice pipeline tests
│
├── docs/                                # Development guides
├── .vscode/tasks.json                   # VS Code tasks (run backend, run frontend)
└── LICENSE                              # MIT License
```

---

## Installation & Setup

### Prerequisites

| Requirement | Minimum Version |
|-------------|----------------|
| Python | 3.10+ |
| pip | Latest |
| Git | Any |
| Groq API key | Free at [console.groq.com](https://console.groq.com) |

### Step-by-Step Installation

```bash
# 1. Clone repository
git clone https://github.com/your-repo/EduQuill.git
cd EduQuill

# 2. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/Mac:
source .venv/bin/activate

# 3. Install backend dependencies
pip install -r backend/requirements.txt

# 4. Install Streamlit frontend dependencies (optional — legacy UI)
pip install -r frontend/requirements.txt

# 5. Install PaddleOCR (schedule image extraction)
pip install paddlepaddle paddleocr

# 6. Install OR-Tools (schedule optimization)
pip install ortools

# 7. Install Next.js frontend dependencies
cd frontendNext
npm install
cd ..

# 8. Configure environment variables
# Create .env file at project root:
```

**.env file:**
```env
GROQ_API_KEY=gsk_your_key_here
LLM_PROVIDER=groq
```

### Running the Application

```bash
# Terminal 1 — Backend (FastAPI)
uvicorn backend.main:app --reload
# → Running on http://127.0.0.1:8000
# → Swagger docs at http://127.0.0.1:8000/docs

# Terminal 2 — Next.js frontend (recommended)
cd frontendNext
npm run dev
# → Running on http://localhost:3000

# Terminal 3 — Streamlit frontend (optional — legacy prototype)
streamlit run frontend/app.py
# → Running on http://localhost:8501
```

Or use VS Code tasks: `Ctrl+Shift+P` → "Run Task" → select "Run backend FastAPI server" / "Run Streamlit frontend".

---

## Usage Workflow

> The workflow below applies to **both** the Next.js and Streamlit frontends.

### 1. Upload Course Documents
- Navigate to **Study Planner** (Next.js) or **📅 Study Planner** (Streamlit)
- Upload one or more PDFs/TXT files via the chat sidebar or file upload area
- Each file is processed: `upload → extract text → LLM extracts sections`
- Extracted chapters, sections, time estimates, and difficulty ratings appear in the sidebar
- If AI extraction fails, the system falls back to raw topics from the upload

### 2. Upload School Timetable
- Upload a PNG/JPG photo of your school timetable
- PaddleOCR extracts text with **spatial table reconstruction** → LLM parses into structured blocked slots
- Available study windows are computed automatically

### 3. Link Exams to Chapters
- Enter subject name and exam date
- Select linked chapters/sections (auto-populated from uploaded documents)
- Exam priorities are calculated dynamically based on date proximity

### 4. Generate Plan
- Tell the assistant your availability via the chat interface
- The system generates an optimized schedule using OR-Tools CP-SAT
- Plan is displayed as a **day-by-day calendar** with session cards showing:
  - Subject & topic
  - Time slot (start → end)
  - 🎯 **Objectives** (what to study — always visible)
  - 📖 Chapter content / notes
  - Color-coded by subject

### 5. Track & Adapt
- Click ✅ (completed) or ❌ (missed) on each session
- On ❌: the system **automatically reschedules** — OR-Tools rebuilds the entire future schedule with makeup sessions (🔄 badge)
- A confirmation message appears in the chat: "🔄 Schedule reorganized…"

### 6. Dashboard Analytics (Next.js)
- Navigate to **Dashboard** at `/dashboard`
- View: progress ring (completion %), subject distribution bars, daily study load chart
- Data updates automatically via SWR caching

---

## API Reference

### Study Plan Endpoints

| Method | Path | Description | Key Parameters |
|--------|------|-------------|----------------|
| `POST` | `/api/v1/study-plan/extract-chapters` | Extract sections from a document | `doc_id`, `text_content`, `model` |
| `POST` | `/api/v1/study-plan/extract-schedule` | Extract school schedule from image | `doc_id`, `text_content`, `model` |
| `POST` | `/api/v1/study-plan/generate` | Generate optimized study plan | `topics[]`, `availability{}`, `exams[]`, `school_schedule` |
| `POST` | `/api/v1/study-plan/mark-session` | Mark session done/missed (triggers reschedule if missed) | `plan_id`, `session_id`, `status` |
| `POST` | `/api/v1/study-plan/reschedule` | Manually trigger full schedule rebuild | `plan_id`, `missed_session_ids[]` |
| `POST` | `/api/v1/study-plan/chat` | Chat with the planner assistant | `message`, `session_id`, `uploaded_resources` |
| `GET` | `/api/v1/study-plan/plans` | List all active plans | — |
| `GET` | `/api/v1/study-plan/plan/{id}` | Get a specific plan | `plan_id` |

### Document Endpoints

| Method | Path | Description | Key Parameters |
|--------|------|-------------|----------------|
| `POST` | `/api/v1/documents/upload` | Upload a file (PDF, TXT, PNG, JPG) | `file` (multipart) |
| `GET` | `/api/v1/documents/list` | List all uploaded documents | — |

### Chat Endpoint

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/chat/` | RAG-powered Q&A over uploaded documents |

Interactive API docs available at: **http://localhost:8000/docs** (Swagger UI)

---

## Screenshots

> _Coming soon — screenshots of the Next.js study planner, dashboard analytics, and chat interface._

---

## Key Features & Recent Improvements

### Plan Persistence Across Navigation

When a study plan is generated, the Next.js frontend **automatically persists** it so it survives page navigation:

- **localStorage caching** — `planId`, `planTitle`, `planSessions`, and `sessionStatuses` are saved to `localStorage` on every state change
- **Backend-first reload** — when the user returns to the Study Plan page, the app calls `GET /plan/{id}` to fetch the latest data (including any server-side reschedules)
- **Offline fallback** — if the backend is unreachable, the cached localStorage copy is used so the plan is never lost
- Session statuses (`completed` / `missed`) are rebuilt from the fresh backend response, ensuring the UI always shows accurate progress

### Live Dashboard Analytics

The `/dashboard` page provides real-time analytics computed from the latest plan:

| Metric | Description |
|--------|-------------|
| **Progress ring** | Completion percentage (completed / total study sessions) |
| **Completed / Missed / Remaining** | Session counts with color-coded cards |
| **Makeup sessions** | Count of auto-rescheduled sessions (🔄 badge) |
| **Subject distribution** | Horizontal bar chart showing study hours per subject |
| **Daily study load** | Bar chart of sessions per day |
| **Total study hours** | Summed from session start/end times |

The dashboard polls the backend every 30 seconds via **SWR** and updates automatically when sessions are marked completed or missed.

### Adaptive Rescheduling (Missed Sessions)

When a session is marked ❌ missed:

1. The backend **rebuilds the entire future schedule** using OR-Tools CP-SAT
2. Makeup sessions are created with boosted priority and 🔄 visual indicator
3. The frontend **maps all backend fields** (`session_id` → `id`, `scheduled_date` → `date`, etc.) to prevent render crashes
4. A chat message confirms: _"🔄 Schedule reorganized: X makeup + Y future sessions replanned"_

### Always-Visible Study Objectives

Each study session card displays:

- 🎯 **What to study** — objectives listed directly (not hidden behind a `<details>` toggle)
- 📖 **Chapter content / notes** — from the backend `notes` or `chapter_content` field
- Color-coded subject, time slot, and makeup badge when applicable

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
