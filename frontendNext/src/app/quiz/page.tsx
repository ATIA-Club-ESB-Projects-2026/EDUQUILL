"use client";

import { useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { useSettings } from "@/lib/settings";
import {
  generateQuiz,
  gradeQuiz,
  QuizQuestion,
  QuizGradeResponse,
} from "@/lib/apiClient";

export default function QuizPage() {
  const { settings } = useSettings();
  const [topic, setTopic] = useState("");
  const [numQuestions, setNumQuestions] = useState(5);
  const [questionType, setQuestionType] = useState<
    "mcq" | "short_answer" | "mixed"
  >("mixed");
  const [difficulty, setDifficulty] = useState<"easy" | "medium" | "hard">(
    "medium"
  );
  const [useDocuments, setUseDocuments] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [grading, setGrading] = useState(false);
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [showPreview, setShowPreview] = useState(false);
  const [selectedAnswers, setSelectedAnswers] = useState<
    Record<number, string>
  >({});
  const [showResults, setShowResults] = useState(false);
  const [gradeResults, setGradeResults] = useState<QuizGradeResponse | null>(
    null
  );
  const [contextUsed, setContextUsed] = useState(false);
  const [sourceCount, setSourceCount] = useState(0);
  const [error, setError] = useState("");

  const handleGenerate = async () => {
    if (!topic.trim()) {
      setError("Please enter a topic or chapter name.");
      return;
    }
    setGenerating(true);
    setShowResults(false);
    setSelectedAnswers({});
    setGradeResults(null);
    setError("");

    try {
      const result = await generateQuiz({
        topic: topic.trim(),
        num_questions: numQuestions,
        question_type: questionType,
        difficulty,
        use_documents: useDocuments,
      });
      setQuestions(result.questions);
      setContextUsed(result.context_used);
      setSourceCount(result.source_count);
      setShowPreview(true);
    } catch (err: any) {
      setError(err?.message || "Quiz generation failed. Please try again.");
    } finally {
      setGenerating(false);
    }
  };

  const handleSubmitQuiz = async () => {
    setGrading(true);
    setError("");

    try {
      const answers = questions
        .filter((q) => selectedAnswers[q.id])
        .map((q) => ({
          question_id: q.id,
          answer: selectedAnswers[q.id],
        }));

      const result = await gradeQuiz(
        questions.map((q) => ({
          id: q.id,
          type: q.type,
          question: q.question,
          options: q.options,
          correct_answer: q.correct_answer,
        })),
        answers,
        "comprehensive"
      );

      setGradeResults(result);
      setShowResults(true);
    } catch (err: any) {
      setError(err?.message || "Grading failed. Please try again.");
    } finally {
      setGrading(false);
    }
  };

  const getResultForQuestion = (qid: number) =>
    gradeResults?.results.find((r) => r.question_id === qid);

  return (
    <TemplateShell title="Quiz Generator">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">📝 Quiz Generator</h1>
          <p className="eduquill-muted">
            Auto-generate MCQ and short-answer quizzes from your course
            materials. AI-powered with real grading and feedback.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div className="eduquill-pill">Model: {settings.chatModel}</div>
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
        {/* Generation Settings */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">📋 Quiz Configuration</div>

          <label className="eduquill-form-label" htmlFor="quiz-topic">
            Topic / Chapter
          </label>
          <input
            id="quiz-topic"
            className="eduquill-form-control"
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g., Machine Learning Fundamentals, Chapter 3..."
          />

          <label
            className="eduquill-form-label"
            htmlFor="num-questions"
            style={{ marginTop: "12px" }}
          >
            Number of Questions: {numQuestions}
          </label>
          <input
            id="num-questions"
            type="range"
            className="form-range"
            min={3}
            max={20}
            value={numQuestions}
            onChange={(e) => setNumQuestions(Number(e.target.value))}
          />

          <label
            className="eduquill-form-label"
            htmlFor="question-type"
            style={{ marginTop: "12px" }}
          >
            Question Type
          </label>
          <select
            id="question-type"
            className="eduquill-form-control"
            value={questionType}
            onChange={(e) => setQuestionType(e.target.value as any)}
          >
            <option value="mcq">Multiple Choice Only</option>
            <option value="short_answer">Short Answer Only</option>
            <option value="mixed">Mixed (MCQ + Short Answer)</option>
          </select>

          <label
            className="eduquill-form-label"
            htmlFor="difficulty"
            style={{ marginTop: "12px" }}
          >
            Difficulty Level
          </label>
          <select
            id="difficulty"
            className="eduquill-form-control"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as any)}
          >
            <option value="easy">🟢 Easy</option>
            <option value="medium">🟡 Medium</option>
            <option value="hard">🔴 Hard</option>
          </select>

          <label
            className="eduquill-form-label"
            style={{ marginTop: "12px", display: "flex", alignItems: "center", gap: "8px" }}
          >
            <input
              type="checkbox"
              checked={useDocuments}
              onChange={(e) => setUseDocuments(e.target.checked)}
            />
            Use uploaded documents as knowledge source
          </label>

          <div className="eduquill-action-row" style={{ marginTop: "18px" }}>
            <button
              className="btn btn-primary"
              onClick={handleGenerate}
              disabled={generating || !topic.trim()}
            >
              {generating ? "⏳ Generating..." : "🚀 Generate Quiz"}
            </button>
          </div>

          {contextUsed && showPreview && (
            <div
              className="eduquill-muted"
              style={{
                marginTop: "12px",
                color: "var(--primary)",
                fontWeight: 500,
              }}
            >
              📚 Generated from {sourceCount} document chunk
              {sourceCount !== 1 ? "s" : ""}
            </div>
          )}

          {!contextUsed && showPreview && (
            <div className="eduquill-muted" style={{ marginTop: "12px" }}>
              💡 Generated from general knowledge. Upload documents in the
              Documents section for topic-specific quizzes.
            </div>
          )}
        </div>

        {/* Workflow + Stats */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">🔄 Quiz Workflow</div>
          <div className="eduquill-workflow">
            <div className="eduquill-workflow-step active">
              <span className="eduquill-workflow-num">1</span>
              <div>
                <strong>Upload Syllabus</strong>
                <p className="eduquill-muted">
                  Upload PDF course materials in the Documents section
                </p>
              </div>
            </div>
            <div
              className={`eduquill-workflow-step ${
                questions.length > 0 ? "active" : ""
              }`}
            >
              <span className="eduquill-workflow-num">2</span>
              <div>
                <strong>Generate Questions</strong>
                <p className="eduquill-muted">
                  AI generates questions from your topic &amp; documents
                </p>
              </div>
            </div>
            <div
              className={`eduquill-workflow-step ${showPreview ? "active" : ""}`}
            >
              <span className="eduquill-workflow-num">3</span>
              <div>
                <strong>Take the Quiz</strong>
                <p className="eduquill-muted">
                  Answer the questions — MCQ picks and short answers
                </p>
              </div>
            </div>
            <div
              className={`eduquill-workflow-step ${showResults ? "active" : ""}`}
            >
              <span className="eduquill-workflow-num">4</span>
              <div>
                <strong>AI Grading &amp; Feedback</strong>
                <p className="eduquill-muted">
                  Get instant scores, feedback, and explanations
                </p>
              </div>
            </div>
          </div>

          {/* Grade summary */}
          {showResults && gradeResults && (
            <div style={{ marginTop: "16px" }}>
              <div className="eduquill-section-title">📊 Results Summary</div>
              <div className="eduquill-grid two" style={{ gap: "8px" }}>
                <div className="eduquill-stat-card">
                  <div className="eduquill-stat-value">
                    {gradeResults.percentage}%
                  </div>
                  <div className="eduquill-stat-label">Score</div>
                </div>
                <div className="eduquill-stat-card">
                  <div className="eduquill-stat-value">
                    {gradeResults.grade_letter}
                  </div>
                  <div className="eduquill-stat-label">Grade</div>
                </div>
                <div className="eduquill-stat-card">
                  <div className="eduquill-stat-value">
                    {gradeResults.total_score}/{gradeResults.total_possible}
                  </div>
                  <div className="eduquill-stat-label">Points</div>
                </div>
                <div className="eduquill-stat-card">
                  <div className="eduquill-stat-value">
                    {gradeResults.questions_graded}
                  </div>
                  <div className="eduquill-stat-label">Graded</div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Quiz Preview / Take Quiz */}
      {showPreview && questions.length > 0 && (
        <div className="eduquill-card" style={{ marginTop: "18px" }}>
          <div
            className="eduquill-section-title"
            style={{ marginBottom: "16px" }}
          >
            📄 {showResults ? "Quiz Results" : "Take the Quiz"}
            {showResults && gradeResults && (
              <span
                className={`eduquill-pill ${
                  gradeResults.percentage >= 70 ? "success" : "warning"
                }`}
                style={{ marginLeft: "12px" }}
              >
                {gradeResults.percentage}% — Grade {gradeResults.grade_letter}
              </span>
            )}
          </div>

          {questions.map((q, index) => {
            const result = showResults ? getResultForQuestion(q.id) : null;
            return (
              <div key={q.id} className="eduquill-quiz-question">
                <div className="eduquill-quiz-question-header">
                  <span className="eduquill-pill">
                    {q.type === "mcq"
                      ? "MCQ"
                      : q.type === "true_false"
                      ? "True/False"
                      : "Short Answer"}
                  </span>
                  <span className="eduquill-pill">{q.difficulty}</span>
                  <strong>Question {index + 1}</strong>
                  {result && (
                    <span
                      className={`eduquill-pill ${
                        result.score >= 7
                          ? "success"
                          : result.score >= 5
                          ? "warning"
                          : ""
                      }`}
                      style={{
                        marginLeft: "auto",
                        background:
                          result.score < 5
                            ? "rgba(220,53,69,0.15)"
                            : undefined,
                        color: result.score < 5 ? "#dc3545" : undefined,
                      }}
                    >
                      {result.score}/{result.max_score}
                    </span>
                  )}
                </div>
                <p>{q.question}</p>

                {(q.type === "mcq" || q.type === "true_false") && q.options ? (
                  <div className="eduquill-quiz-options">
                    {q.options.map((option) => {
                      const isSelected = selectedAnswers[q.id] === option;
                      const isCorrect =
                        showResults && option === q.correct_answer;
                      const isWrong =
                        showResults &&
                        isSelected &&
                        option !== q.correct_answer;
                      return (
                        <label
                          key={option}
                          className={`eduquill-quiz-option ${
                            isSelected ? "selected" : ""
                          } ${isCorrect ? "correct" : ""} ${
                            isWrong ? "wrong" : ""
                          }`}
                        >
                          <input
                            type="radio"
                            name={`q-${q.id}`}
                            value={option}
                            checked={isSelected}
                            onChange={() =>
                              !showResults &&
                              setSelectedAnswers((prev) => ({
                                ...prev,
                                [q.id]: option,
                              }))
                            }
                            disabled={showResults}
                          />
                          {option}
                        </label>
                      );
                    })}
                  </div>
                ) : (
                  <textarea
                    className="eduquill-form-control"
                    rows={3}
                    placeholder="Write your answer..."
                    value={selectedAnswers[q.id] || ""}
                    onChange={(e) =>
                      !showResults &&
                      setSelectedAnswers((prev) => ({
                        ...prev,
                        [q.id]: e.target.value,
                      }))
                    }
                    disabled={showResults}
                  />
                )}

                {showResults && (
                  <div className="eduquill-quiz-explanation">
                    <strong>✅ Correct Answer:</strong> {q.correct_answer}
                    <br />
                    <strong>💡 Explanation:</strong> {q.explanation}
                    {result?.feedback && (
                      <>
                        <br />
                        <strong>📝 Feedback:</strong> {result.feedback}
                      </>
                    )}
                    {result?.strengths && result.strengths.length > 0 && (
                      <div style={{ marginTop: "6px" }}>
                        <strong>💪 Strengths:</strong>{" "}
                        {result.strengths.join(", ")}
                      </div>
                    )}
                    {result?.improvements && result.improvements.length > 0 && (
                      <div style={{ marginTop: "4px" }}>
                        <strong>📈 To improve:</strong>{" "}
                        {result.improvements.join(", ")}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}

          <div className="eduquill-action-row" style={{ marginTop: "18px" }}>
            {!showResults ? (
              <button
                className="btn btn-primary"
                onClick={handleSubmitQuiz}
                disabled={
                  grading || Object.keys(selectedAnswers).length === 0
                }
              >
                {grading ? "⏳ Grading..." : "📊 Submit & Grade"}
              </button>
            ) : (
              <button
                className="btn btn-outline-secondary"
                onClick={() => {
                  setShowResults(false);
                  setSelectedAnswers({});
                  setShowPreview(false);
                  setQuestions([]);
                  setGradeResults(null);
                  setContextUsed(false);
                  setSourceCount(0);
                  setError("");
                }}
              >
                🔄 Generate New Quiz
              </button>
            )}
          </div>
        </div>
      )}
    </TemplateShell>
  );
}
