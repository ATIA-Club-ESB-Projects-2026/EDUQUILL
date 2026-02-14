"use client";

import { useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";

type StudyTask = {
  id: number;
  title: string;
  duration: string;
  priority: "high" | "medium" | "low";
  completed: boolean;
  topic: string;
};

const SAMPLE_PLAN: StudyTask[] = [
  {
    id: 1,
    title: "Review Chapter 3: Neural Networks",
    duration: "45 min",
    priority: "high",
    completed: false,
    topic: "Deep Learning",
  },
  {
    id: 2,
    title: "Practice MCQ: Backpropagation",
    duration: "20 min",
    priority: "high",
    completed: false,
    topic: "Deep Learning",
  },
  {
    id: 3,
    title: "Read: Transformer Architecture",
    duration: "30 min",
    priority: "medium",
    completed: false,
    topic: "NLP",
  },
  {
    id: 4,
    title: "Complete Quiz: Attention Mechanisms",
    duration: "15 min",
    priority: "medium",
    completed: false,
    topic: "NLP",
  },
  {
    id: 5,
    title: "Review: Vector Databases & Embeddings",
    duration: "25 min",
    priority: "low",
    completed: false,
    topic: "RAG Systems",
  },
  {
    id: 6,
    title: "Hands-on: Build a Simple RAG Pipeline",
    duration: "60 min",
    priority: "low",
    completed: false,
    topic: "RAG Systems",
  },
];

export default function StudyPlanPage() {
  const [tasks, setTasks] = useState<StudyTask[]>(SAMPLE_PLAN);
  const [generating, setGenerating] = useState(false);
  const [subject, setSubject] = useState("");
  const [deadline, setDeadline] = useState("");
  const [hoursPerDay, setHoursPerDay] = useState(2);

  const completedCount = tasks.filter((t) => t.completed).length;
  const progress = tasks.length > 0 ? Math.round((completedCount / tasks.length) * 100) : 0;

  const toggleTask = (id: number) => {
    setTasks((prev) =>
      prev.map((t) => (t.id === id ? { ...t, completed: !t.completed } : t))
    );
  };

  const handleGenerate = async () => {
    setGenerating(true);
    await new Promise((resolve) => setTimeout(resolve, 2000));
    setTasks(SAMPLE_PLAN.map((t) => ({ ...t, completed: false })));
    setGenerating(false);
  };

  const priorityColor = (p: string) =>
    p === "high" ? "error" : p === "medium" ? "" : "success";

  return (
    <TemplateShell title="Study Plan">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">📚 Study Plan Generator</h1>
          <p className="eduquill-muted">
            Create personalized study plans based on course materials, learning
            pace, and upcoming deadlines.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div className="eduquill-pill">
            Progress: {progress}%
          </div>
          <div className="eduquill-pill success">
            {completedCount}/{tasks.length} Done
          </div>
        </div>
      </div>

      <div className="eduquill-grid two">
        {/* Generation Form */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">🎯 Plan Configuration</div>

          <label className="eduquill-form-label" htmlFor="study-subject">
            Subject / Course
          </label>
          <input
            id="study-subject"
            className="eduquill-form-control"
            type="text"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="e.g., Machine Learning, Data Structures..."
          />

          <label
            className="eduquill-form-label"
            htmlFor="study-deadline"
            style={{ marginTop: "12px" }}
          >
            Target Deadline
          </label>
          <input
            id="study-deadline"
            className="eduquill-form-control"
            type="date"
            value={deadline}
            onChange={(e) => setDeadline(e.target.value)}
          />

          <label
            className="eduquill-form-label"
            htmlFor="hours-per-day"
            style={{ marginTop: "12px" }}
          >
            Study Hours per Day: {hoursPerDay}h
          </label>
          <input
            id="hours-per-day"
            type="range"
            className="form-range"
            min={1}
            max={8}
            value={hoursPerDay}
            onChange={(e) => setHoursPerDay(Number(e.target.value))}
          />

          <div className="eduquill-action-row" style={{ marginTop: "18px" }}>
            <button
              className="btn btn-primary"
              onClick={handleGenerate}
              disabled={generating}
            >
              {generating ? "⏳ Generating..." : "🚀 Generate Study Plan"}
            </button>
          </div>

          <div className="eduquill-muted" style={{ marginTop: "12px" }}>
            💡 The AI analyzes your uploaded course materials to create an
            optimized study schedule tailored to your pace and goals.
          </div>
        </div>

        {/* Progress Overview */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">📊 Progress Overview</div>
          <div className="eduquill-progress-ring-container">
            <div className="eduquill-progress-ring">
              <svg viewBox="0 0 100 100">
                <circle
                  cx="50"
                  cy="50"
                  r="40"
                  fill="none"
                  stroke="var(--eduquill-border)"
                  strokeWidth="8"
                />
                <circle
                  cx="50"
                  cy="50"
                  r="40"
                  fill="none"
                  stroke="var(--eduquill-primary)"
                  strokeWidth="8"
                  strokeDasharray={`${progress * 2.51} 251`}
                  strokeLinecap="round"
                  transform="rotate(-90 50 50)"
                />
              </svg>
              <div className="eduquill-progress-text">{progress}%</div>
            </div>
            <div>
              <div><strong>{completedCount}</strong> tasks completed</div>
              <div><strong>{tasks.length - completedCount}</strong> remaining</div>
              <div className="eduquill-muted" style={{ marginTop: "8px" }}>
                Est. {tasks.filter(t => !t.completed).reduce((sum, t) => sum + parseInt(t.duration), 0)} min remaining
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Task List */}
      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">📋 Study Tasks</div>
        {tasks.map((task) => (
          <div
            key={task.id}
            className={`eduquill-study-task ${task.completed ? "completed" : ""}`}
            onClick={() => toggleTask(task.id)}
          >
            <div className="eduquill-study-task-check">
              {task.completed ? "✅" : "⬜"}
            </div>
            <div className="eduquill-study-task-content">
              <strong>{task.title}</strong>
              <div className="eduquill-muted">{task.topic}</div>
            </div>
            <div className="eduquill-action-row">
              <div className="eduquill-pill">{task.duration}</div>
              <div className={`eduquill-pill ${priorityColor(task.priority)}`}>
                {task.priority}
              </div>
            </div>
          </div>
        ))}
      </div>
    </TemplateShell>
  );
}
