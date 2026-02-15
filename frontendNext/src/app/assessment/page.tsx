"use client";

import { useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { useSettings } from "@/lib/settings";
import { gradeAnswer, GradeResult } from "@/lib/apiClient";

type GradedSubmission = {
  id: number;
  question: string;
  answer: string;
  score: number;
  maxScore: number;
  gradeLetter: string;
  feedback: string;
  strengths: string[];
  improvements: string[];
  keyConceptsCovered: string[];
  keyConceptsMissing: string[];
  gradedAt: string;
};

export default function AssessmentPage() {
  const { settings } = useSettings();
  const [submissions, setSubmissions] = useState<GradedSubmission[]>([]);
  const [question, setQuestion] = useState("");
  const [studentAnswer, setStudentAnswer] = useState("");
  const [correctAnswer, setCorrectAnswer] = useState("");
  const [rubric, setRubric] = useState<
    "accuracy" | "critical_thinking" | "technical" | "conciseness" | "comprehensive"
  >("comprehensive");
  const [questionType, setQuestionType] = useState<
    "short_answer" | "mcq" | "true_false"
  >("short_answer");
  const [grading, setGrading] = useState(false);
  const [error, setError] = useState("");
  const [lastResult, setLastResult] = useState<GradeResult | null>(null);

  const avgScore =
    submissions.length > 0
      ? (
          submissions.reduce(
            (sum, s) => sum + (s.score / s.maxScore) * 100,
            0
          ) / submissions.length
        ).toFixed(1)
      : "0";

  const handleGrade = async () => {
    if (!question.trim() || !studentAnswer.trim()) {
      setError("Please enter both a question and a student answer.");
      return;
    }
    setGrading(true);
    setError("");
    setLastResult(null);

    try {
      const result = await gradeAnswer({
        question: question.trim(),
        student_answer: studentAnswer.trim(),
        correct_answer: correctAnswer.trim() || undefined,
        question_type: questionType,
        rubric,
      });

      setLastResult(result);

      const newSubmission: GradedSubmission = {
        id: submissions.length + 1,
        question: question.trim(),
        answer: studentAnswer.trim(),
        score: result.score,
        maxScore: result.max_score,
        gradeLetter: result.grade_letter,
        feedback: result.feedback,
        strengths: result.strengths,
        improvements: result.improvements,
        keyConceptsCovered: result.key_concepts_covered,
        keyConceptsMissing: result.key_concepts_missing,
        gradedAt: "Just now",
      };

      setSubmissions((prev) => [newSubmission, ...prev]);
      // Clear inputs for next grading
      setStudentAnswer("");
    } catch (err: any) {
      setError(err?.message || "Grading failed. Please try again.");
    } finally {
      setGrading(false);
    }
  };

  return (
    <TemplateShell title="Auto-Grader">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">
            ✅ Auto-Grader &amp; Feedback
          </h1>
          <p className="eduquill-muted">
            AI-powered grading with detailed feedback. MCQ instant scoring, short
            answer LLM evaluation with rubric-based analysis.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div className="eduquill-pill">Model: {settings.chatModel}</div>
          {submissions.length > 0 && (
            <>
              <div className="eduquill-pill success">
                Avg Score: {avgScore}%
              </div>
              <div className="eduquill-pill">
                {submissions.length} Graded
              </div>
            </>
          )}
        </div>
      </div>

      {error && (
        <div
          className="eduquill-card"
          style={{
            marginBottom: "16px",
            background: "rgba(220,53,69,0.08)",
            border: "1px solid rgba(220,53,69,0.3)",
          }}
        >
          <span style={{ color: "#dc3545" }}>⚠️ {error}</span>
        </div>
      )}

      <div className="eduquill-grid two">
        {/* Submit for Grading */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">
            📤 Submit Answer for Grading
          </div>

          <label className="eduquill-form-label" htmlFor="grade-question">
            Question
          </label>
          <textarea
            id="grade-question"
            className="eduquill-form-control"
            rows={2}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Enter the question being answered..."
          />

          <label
            className="eduquill-form-label"
            htmlFor="correct-answer"
            style={{ marginTop: "12px" }}
          >
            Model / Expected Answer{" "}
            <span className="eduquill-muted">(optional — helps grading)</span>
          </label>
          <textarea
            id="correct-answer"
            className="eduquill-form-control"
            rows={2}
            value={correctAnswer}
            onChange={(e) => setCorrectAnswer(e.target.value)}
            placeholder="Provide the expected correct answer (optional)..."
          />

          <label
            className="eduquill-form-label"
            htmlFor="question-type"
            style={{ marginTop: "12px" }}
          >
            Answer Type
          </label>
          <select
            id="question-type"
            className="eduquill-form-control"
            value={questionType}
            onChange={(e) => setQuestionType(e.target.value as any)}
          >
            <option value="short_answer">Short Answer / Essay</option>
            <option value="mcq">Multiple Choice</option>
            <option value="true_false">True / False</option>
          </select>

          <label
            className="eduquill-form-label"
            htmlFor="rubric"
            style={{ marginTop: "12px" }}
          >
            Grading Rubric
          </label>
          <select
            id="rubric"
            className="eduquill-form-control"
            value={rubric}
            onChange={(e) => setRubric(e.target.value as any)}
          >
            <option value="comprehensive">📊 Comprehensive (Balanced)</option>
            <option value="accuracy">🎯 Accuracy &amp; Completeness</option>
            <option value="critical_thinking">🧠 Critical Thinking</option>
            <option value="technical">⚙️ Technical Depth</option>
            <option value="conciseness">✍️ Conciseness &amp; Clarity</option>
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
            value={studentAnswer}
            onChange={(e) => setStudentAnswer(e.target.value)}
            placeholder="Paste or type the student's answer here..."
          />

          <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
            <button
              className="btn btn-primary"
              onClick={handleGrade}
              disabled={
                grading || !question.trim() || !studentAnswer.trim()
              }
            >
              {grading ? "⏳ Grading..." : "📊 Grade Answer"}
            </button>
          </div>
        </div>

        {/* Stats + Latest Result */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">📊 Grading Overview</div>
          <div className="eduquill-stats-grid">
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">
                {submissions.length}
              </div>
              <div className="eduquill-muted">Total Graded</div>
            </div>
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">{avgScore}%</div>
              <div className="eduquill-muted">Average Score</div>
            </div>
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">
                {
                  submissions.filter((s) => s.score / s.maxScore >= 0.7)
                    .length
                }
              </div>
              <div className="eduquill-muted">Passing (≥70%)</div>
            </div>
            <div className="eduquill-stat-mini">
              <div className="eduquill-stat-mini-value">
                {submissions.length > 0
                  ? (["A", "B"].includes(
                      submissions[0].gradeLetter
                    )
                      ? "✅"
                      : "📈")
                  : "—"}
              </div>
              <div className="eduquill-muted">Latest Grade</div>
            </div>
          </div>

          {/* Last result detail */}
          {lastResult && (
            <div style={{ marginTop: "18px" }}>
              <div className="eduquill-section-title">
                🎯 Latest Result
              </div>
              <div
                className="eduquill-grid two"
                style={{ gap: "8px", marginBottom: "12px" }}
              >
                <div className="eduquill-stat-card">
                  <div className="eduquill-stat-value">
                    {lastResult.score}/{lastResult.max_score}
                  </div>
                  <div className="eduquill-stat-label">Score</div>
                </div>
                <div className="eduquill-stat-card">
                  <div className="eduquill-stat-value">
                    {lastResult.grade_letter}
                  </div>
                  <div className="eduquill-stat-label">Grade</div>
                </div>
              </div>
              <div className="eduquill-feedback-box">
                <strong>📝 Feedback:</strong> {lastResult.feedback}
              </div>
              {lastResult.strengths.length > 0 && (
                <div
                  className="eduquill-feedback-box"
                  style={{ marginTop: "8px" }}
                >
                  <strong>💪 Strengths:</strong>{" "}
                  {lastResult.strengths.join(" • ")}
                </div>
              )}
              {lastResult.improvements.length > 0 && (
                <div
                  className="eduquill-feedback-box"
                  style={{ marginTop: "8px" }}
                >
                  <strong>📈 To Improve:</strong>{" "}
                  {lastResult.improvements.join(" • ")}
                </div>
              )}
            </div>
          )}

          {!lastResult && (
            <div style={{ marginTop: "18px" }}>
              <div className="eduquill-section-title">How It Works</div>
              <div className="eduquill-workflow">
                <div className="eduquill-workflow-step active">
                  <span className="eduquill-workflow-num">1</span>
                  <div>
                    <strong>MCQ Auto-Grading</strong>
                    <p className="eduquill-muted">
                      Instant scoring against answer key
                    </p>
                  </div>
                </div>
                <div className="eduquill-workflow-step active">
                  <span className="eduquill-workflow-num">2</span>
                  <div>
                    <strong>Short Answer Analysis</strong>
                    <p className="eduquill-muted">
                      LLM evaluates against rubric criteria
                    </p>
                  </div>
                </div>
                <div className="eduquill-workflow-step active">
                  <span className="eduquill-workflow-num">3</span>
                  <div>
                    <strong>Personalized Feedback</strong>
                    <p className="eduquill-muted">
                      Strengths, improvements, and concept coverage
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Graded Submissions History */}
      {submissions.length > 0 && (
        <div className="eduquill-card" style={{ marginTop: "18px" }}>
          <div className="eduquill-section-title">
            📋 Graded Submissions ({submissions.length})
          </div>
          {submissions.map((sub) => (
            <div key={sub.id} className="eduquill-graded-item">
              <div className="eduquill-graded-header">
                <div>
                  <strong>Submission #{sub.id}</strong>
                  <span
                    className="eduquill-muted"
                    style={{ marginLeft: "12px" }}
                  >
                    {sub.gradedAt}
                  </span>
                </div>
                <div style={{ display: "flex", gap: "8px" }}>
                  <span
                    className={`eduquill-pill ${
                      sub.score / sub.maxScore >= 0.7
                        ? "success"
                        : sub.score / sub.maxScore >= 0.5
                        ? ""
                        : "error"
                    }`}
                  >
                    {sub.score}/{sub.maxScore}
                  </span>
                  <span className="eduquill-pill">
                    {sub.gradeLetter}
                  </span>
                </div>
              </div>
              <div
                className="eduquill-muted"
                style={{ marginBottom: "8px" }}
              >
                <strong>Q:</strong> {sub.question}
              </div>
              <div style={{ marginBottom: "8px" }}>
                <strong>A:</strong> {sub.answer}
              </div>
              <div className="eduquill-feedback-box">
                <strong>💬 Feedback:</strong> {sub.feedback}
              </div>
              {sub.strengths.length > 0 && (
                <div
                  className="eduquill-feedback-box"
                  style={{ marginTop: "6px" }}
                >
                  <strong>💪 Strengths:</strong>{" "}
                  {sub.strengths.join(" • ")}
                </div>
              )}
              {sub.improvements.length > 0 && (
                <div
                  className="eduquill-feedback-box"
                  style={{ marginTop: "6px" }}
                >
                  <strong>📈 To Improve:</strong>{" "}
                  {sub.improvements.join(" • ")}
                </div>
              )}
              {sub.keyConceptsMissing.length > 0 && (
                <div
                  className="eduquill-feedback-box"
                  style={{ marginTop: "6px" }}
                >
                  <strong>❌ Missing Concepts:</strong>{" "}
                  {sub.keyConceptsMissing.join(" • ")}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </TemplateShell>
  );
}
