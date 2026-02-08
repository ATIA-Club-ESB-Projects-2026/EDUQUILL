import AppShell from "@/components/eduquill/AppShell";
import PageHeader from "@/components/eduquill/PageHeader";

export default function HomePage() {
  return (
    <AppShell>
      <PageHeader
        title="Welcome to EduQuill"
        subtitle="Your AI-powered learning companion for tutoring, quizzes, and study planning."
      />

      <div className="eduquill-grid two">
        <div className="eduquill-card">
          <div className="eduquill-section-title">Getting Started</div>
          <ol className="eduquill-muted" style={{ paddingLeft: "18px" }}>
            <li>Upload documents on the Documents page.</li>
            <li>Ask questions on the Chat page.</li>
            <li>Explore voice workflows on the Voice page.</li>
          </ol>
          <div className="eduquill-action-row" style={{ marginTop: "16px" }}>
            <div className="eduquill-pill">Backend: http://localhost:8000</div>
            <div className="eduquill-pill">LLM: Ollama or Groq</div>
          </div>
        </div>
        <div className="eduquill-card">
          <div className="eduquill-section-title">Quick Setup</div>
          <pre className="eduquill-mono" style={{ whiteSpace: "pre-wrap" }}>
{`cd EduQuill
uvicorn backend.main:app --reload --port 8000

# Optional local LLM
ollama serve
ollama pull llama3`}
          </pre>
        </div>
      </div>

      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">Feature Status</div>
        <table className="eduquill-table">
          <thead>
            <tr>
              <th>Feature</th>
              <th>Description</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>AI Chat</td>
              <td>Ask questions about uploaded documents</td>
              <td>Ready</td>
            </tr>
            <tr>
              <td>Document Upload</td>
              <td>Upload and index PDF files</td>
              <td>Ready</td>
            </tr>
            <tr>
              <td>RAG Pipeline</td>
              <td>Context-aware answers from materials</td>
              <td>Ready</td>
            </tr>
            <tr>
              <td>Quiz Generator</td>
              <td>Auto-generate quizzes</td>
              <td>Coming Soon</td>
            </tr>
            <tr>
              <td>Study Plans</td>
              <td>Personalized study schedules</td>
              <td>Coming Soon</td>
            </tr>
            <tr>
              <td>Voice Assistant</td>
              <td>Speech-to-text interaction</td>
              <td>Ready</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">Navigation Tips</div>
        <div className="eduquill-muted">
          Use the sidebar to access Chat, Documents, Voice, and Settings. The
          remaining pages are placeholders mirroring the Streamlit roadmap.
        </div>
      </div>
    </AppShell>
  );
}
