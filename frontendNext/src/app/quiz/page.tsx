"use client";

import { useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { useSettings } from "@/lib/settings";

type QuizQuestion = {
  id: number;
  type: "mcq" | "short_answer";
  question: string;
  options?: string[];
  correctAnswer: string;
  explanation: string;
};

const SAMPLE_QUESTIONS: QuizQuestion[] = [
  {
    id: 1,
    type: "mcq",
    question:
      "What is Retrieval-Augmented Generation (RAG)?",
    options: [
      "A method for training neural networks from scratch",
      "A technique that combines document retrieval with LLM generation",
      "A type of database indexing strategy",
      "A frontend rendering framework",
    ],
    correctAnswer:
      "A technique that combines document retrieval with LLM generation",
    explanation:
      "RAG retrieves relevant documents from a knowledge base and provides them as context to an LLM for generating accurate, grounded responses.",
  },
  {
    id: 2,
    type: "mcq",
    question: "Which embedding model is used in EduQuill for document vectorization?",
    options: [
      "GPT-4",
      "BERT-large",
      "all-MiniLM-L6-v2",
      "text-embedding-ada-002",
    ],
    correctAnswer: "all-MiniLM-L6-v2",
    explanation:
      "EduQuill uses the HuggingFace all-MiniLM-L6-v2 model to create dense vector embeddings of document chunks.",
  },
  {
    id: 3,
    type: "short_answer",
    question:
      "Explain how the auto-grader module provides feedback to students.",
    options: undefined,
    correctAnswer:
      "The auto-grader uses NLP-based analysis to evaluate short answers against a rubric, providing scores and personalized feedback.",
    explanation:
      "The module compares student responses to expected answers using semantic similarity and rubric criteria.",
  },
];

export default function QuizPage() {
  const { settings } = useSettings();
  const [topic, setTopic] = useState("");
  const [numQuestions, setNumQuestions] = useState(5);
  const [questionType, setQuestionType] = useState<"mcq" | "short_answer" | "mixed">("mixed");
  const [difficulty, setDifficulty] = useState<"easy" | "medium" | "hard">("medium");
  const [generating, setGenerating] = useState(false);
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [showPreview, setShowPreview] = useState(false);
  const [selectedAnswers, setSelectedAnswers] = useState<Record<number, string>>({});
  const [showResults, setShowResults] = useState(false);

  const handleGenerate = async () => {
    setGenerating(true);
    setShowResults(false);
    setSelectedAnswers({});

    // Simulate quiz generation (backend endpoint is not yet implemented)
    await new Promise((resolve) => setTimeout(resolve, 2000));
    setQuestions(SAMPLE_QUESTIONS);
    setShowPreview(true);
    setGenerating(false);
  };

  const handleSubmitQuiz = () => {
    setShowResults(true);
  };

  const score = showResults
    ? SAMPLE_QUESTIONS.filter(
        (q) => selectedAnswers[q.id] === q.correctAnswer
      ).length
    : 0;

  return (
    <TemplateShell title="Quiz Generator">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">📝 Quiz Generator</h1>
          <p className="eduquill-muted">
            Auto-generate MCQ and short-answer quizzes from your course
            materials. Teachers can review, edit, and publish assessments.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div className="eduquill-pill">
            Model: {settings.chatModel}
          </div>
        </div>
      </div>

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

          <div className="eduquill-action-row" style={{ marginTop: "18px" }}>
            <button
              className="btn btn-primary"
              onClick={handleGenerate}
              disabled={generating}
            >
              {generating ? "⏳ Generating..." : "🚀 Generate Quiz"}
            </button>
          </div>

          <div className="eduquill-muted" style={{ marginTop: "12px" }}>
            💡 Quiz generation uses your uploaded documents as the knowledge
            source. Upload materials in the Documents section first.
          </div>
        </div>

        {/* Workflow */}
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
            <div className={`eduquill-workflow-step ${questions.length > 0 ? "active" : ""}`}>
              <span className="eduquill-workflow-num">2</span>
              <div>
                <strong>Generate Questions</strong>
                <p className="eduquill-muted">
                  AI extracts objectives and creates questions
                </p>
              </div>
            </div>
            <div className={`eduquill-workflow-step ${showPreview ? "active" : ""}`}>
              <span className="eduquill-workflow-num">3</span>
              <div>
                <strong>Review &amp; Edit</strong>
                <p className="eduquill-muted">
                  Teachers review, modify, and approve questions
                </p>
              </div>
            </div>
            <div className="eduquill-workflow-step">
              <span className="eduquill-workflow-num">4</span>
              <div>
                <strong>Publish Quiz</strong>
                <p className="eduquill-muted">
                  Students access and complete the assessment
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Quiz Preview */}
      {showPreview && questions.length > 0 && (
        <div className="eduquill-card" style={{ marginTop: "18px" }}>
          <div className="eduquill-section-title" style={{ marginBottom: "16px" }}>
            📄 Quiz Preview {showResults && (
              <span className="eduquill-pill success" style={{ marginLeft: "12px" }}>
                Score: {score}/{questions.length}
              </span>
            )}
          </div>

          {questions.map((q, index) => (
            <div key={q.id} className="eduquill-quiz-question">
              <div className="eduquill-quiz-question-header">
                <span className="eduquill-pill">
                  {q.type === "mcq" ? "MCQ" : "Short Answer"}
                </span>
                <strong>Question {index + 1}</strong>
              </div>
              <p>{q.question}</p>

              {q.type === "mcq" && q.options ? (
                <div className="eduquill-quiz-options">
                  {q.options.map((option) => {
                    const isSelected = selectedAnswers[q.id] === option;
                    const isCorrect = showResults && option === q.correctAnswer;
                    const isWrong = showResults && isSelected && option !== q.correctAnswer;
                    return (
                      <label
                        key={option}
                        className={`eduquill-quiz-option ${isSelected ? "selected" : ""} ${isCorrect ? "correct" : ""} ${isWrong ? "wrong" : ""}`}
                      >
                        <input
                          type="radio"
                          name={`q-${q.id}`}
                          value={option}
                          checked={isSelected}
                          onChange={() =>
                            !showResults &&
                            setSelectedAnswers((prev) => ({ ...prev, [q.id]: option }))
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
                    setSelectedAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                  }
                  disabled={showResults}
                />
              )}

              {showResults && (
                <div className="eduquill-quiz-explanation">
                  <strong>✅ Correct Answer:</strong> {q.correctAnswer}
                  <br />
                  <strong>💡 Explanation:</strong> {q.explanation}
                </div>
              )}
            </div>
          ))}

          <div className="eduquill-action-row" style={{ marginTop: "18px" }}>
            {!showResults ? (
              <button className="btn btn-primary" onClick={handleSubmitQuiz}>
                📊 Submit &amp; Grade
              </button>
            ) : (
              <button
                className="btn btn-outline-secondary"
                onClick={() => {
                  setShowResults(false);
                  setSelectedAnswers({});
                  setShowPreview(false);
                  setQuestions([]);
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
