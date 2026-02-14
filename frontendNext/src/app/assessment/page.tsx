"use client";

import { useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";

type GradedSubmission = {
  id: number;
  studentName: string;
  question: string;
  answer: string;
  score: number;
  maxScore: number;
  feedback: string;
  gradedAt: string;
};

const SAMPLE_SUBMISSIONS: GradedSubmission[] = [
  {
    id: 1,
    studentName: "Ahmed B.",
    question: "Explain how RAG improves LLM accuracy.",
    answer:
      "RAG uses vector search to find relevant documents and provides them as context to the LLM, reducing hallucinations and grounding answers in actual source material.",
    score: 9,
    maxScore: 10,
    feedback:
      "Excellent answer! You correctly identified the key mechanism of RAG. Consider also mentioning embedding models used for vectorization.",
    gradedAt: "2 min ago",
  },
  {
    id: 2,
    studentName: "Maria L.",
    question: "Explain how RAG improves LLM accuracy.",
    answer:
      "RAG helps the AI be more accurate by looking up information before answering.",
    score: 6,
    maxScore: 10,
    feedback:
      "Good basic understanding, but lacks specificity. Mention vector databases, document chunking, and how retrieved context is injected into the prompt.",
    gradedAt: "5 min ago",
  },
  {
    id: 3,
    studentName: "David K.",
    question: "What is the role of embeddings in a RAG pipeline?",
    answer:
      "Embeddings convert text into numerical vectors that capture semantic meaning. In RAG, both the query and document chunks are embedded, and cosine similarity is used to find the most relevant chunks.",
    score: 10,
    maxScore: 10,
    feedback:
      "Perfect answer! You demonstrated a clear understanding of embeddings and their role in semantic search within RAG.",
    gradedAt: "8 min ago",
  },
];

export default function AssessmentPage() {
  const [submissions] = useState<GradedSubmission[]>(SAMPLE_SUBMISSIONS);
  const [pasteText, setPasteText] = useState("");
  const [grading, setGrading] = useState(false);
  const [rubric, setRubric] = useState("accuracy");

  const avgScore =
    submissions.length > 0
      ? (
          submissions.reduce((sum, s) => sum + (s.score / s.maxScore) * 100, 0) /
          submissions.length
        ).toFixed(1)
      : "0";

  const handleGrade = async () => {
    setGrading(true);
    // Simulated grading delay
    await new Promise((resolve) => setTimeout(resolve, 2000));
    setGrading(false);
    setPasteText("");
  };

  return (
    <TemplateShell title="Auto-Grader">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">✅ Auto-Grader &amp; Feedback</h1>
          <p className="eduquill-muted">
            Auto-grade MCQ responses and use LLM-powered evaluation for short
            answers. Get personalized feedback and scoring rubrics.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div className="eduquill-pill success">
            Avg Score: {avgScore}%
          </div>
          <div className="eduquill-pill">
            {submissions.length} Submissions
          </div>
        </div>
      </div>

      <div className="eduquill-grid two">
        {/* Submit for Grading */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">📤 Submit Answer for Grading</div>

          <label className="eduquill-form-label" htmlFor="rubric">
            Grading Rubric
          </label>
          <select
            id="rubric"
            className="eduquill-form-control"
            value={rubric}
            onChange={(e) => setRubric(e.target.value)}
          >
            <option value="accuracy">Accuracy &amp; Completeness</option>
            <option value="critical">Critical Thinking</option>
            <option value="technical">Technical Depth</option>
            <option value="conciseness">Conciseness &amp; Clarity</option>
          </select>

          <label
            className="eduquill-form-label"
            htmlFor="student-answer"
            style={{ marginTop: "12px" }}
          >
            Student Answer
          </label>
          <textarea
            id="student-answer"
            className="eduquill-form-control"
            rows={5}
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            placeholder="Paste or type the student's answer here..."
          />

          <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
            <button
              className="btn btn-primary"
              onClick={handleGrade}
              disabled={grading || !pasteText.trim()}
            >
              {grading ? "⏳ Grading..." : "📊 Grade Answer"}
            </button>
          </div>

          <div className="eduquill-muted" style={{ marginTop: "12px" }}>
            💡 The auto-grader compares answers against course materials using
            NLP semantic similarity and rubric-based evaluation.
          </div>
        </div>

        {/* Grading Stats */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">📊 Grading Overview</div>
          <div className="eduquill-stats-grid">
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">{submissions.length}</div>
              <div className="eduquill-muted">Total Graded</div>
            </div>
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">{avgScore}%</div>
              <div className="eduquill-muted">Average Score</div>
            </div>
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">
                {submissions.filter((s) => s.score / s.maxScore >= 0.8).length}
              </div>
              <div className="eduquill-muted">Passing (≥80%)</div>
            </div>
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">&lt;2s</div>
              <div className="eduquill-muted">Avg Grade Time</div>
            </div>
          </div>

          <div style={{ marginTop: "18px" }}>
            <div className="eduquill-section-title">How It Works</div>
            <div className="eduquill-workflow">
              <div className="eduquill-workflow-step active">
                <span className="eduquill-workflow-num">1</span>
                <div>
                  <strong>MCQ Auto-Grading</strong>
                  <p className="eduquill-muted">Instant scoring against answer key</p>
                </div>
              </div>
              <div className="eduquill-workflow-step active">
                <span className="eduquill-workflow-num">2</span>
                <div>
                  <strong>Short Answer Analysis</strong>
                  <p className="eduquill-muted">LLM evaluates against rubric criteria</p>
                </div>
              </div>
              <div className="eduquill-workflow-step active">
                <span className="eduquill-workflow-num">3</span>
                <div>
                  <strong>Personalized Feedback</strong>
                  <p className="eduquill-muted">Detailed feedback per student</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Graded Submissions */}
      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">📋 Recent Graded Submissions</div>
        {submissions.map((sub) => (
          <div key={sub.id} className="eduquill-graded-item">
            <div className="eduquill-graded-header">
              <div>
                <strong>{sub.studentName}</strong>
                <span className="eduquill-muted" style={{ marginLeft: "12px" }}>
                  {sub.gradedAt}
                </span>
              </div>
              <div
                className={`eduquill-pill ${
                  sub.score / sub.maxScore >= 0.8
                    ? "success"
                    : sub.score / sub.maxScore >= 0.6
                    ? ""
                    : "error"
                }`}
              >
                {sub.score}/{sub.maxScore}
              </div>
            </div>
            <div className="eduquill-muted" style={{ marginBottom: "8px" }}>
              <strong>Q:</strong> {sub.question}
            </div>
            <div style={{ marginBottom: "8px" }}>
              <strong>A:</strong> {sub.answer}
            </div>
            <div className="eduquill-feedback-box">
              <strong>💬 Feedback:</strong> {sub.feedback}
            </div>
          </div>
        ))}
      </div>
    </TemplateShell>
  );
}
