"use client";

import TemplateShell from "@/components/eduquill/TemplateShell";
import useSWR from "swr";
import { healthCheck, listDocuments } from "@/lib/apiClient";

export default function DashboardPage() {
  const { data: backendHealthy } = useSWR("health-check", healthCheck, {
    refreshInterval: 30000,
  });
  const isBackendHealthy = backendHealthy?.status === "healthy";
  const { data: docsData } = useSWR("docs-dash", listDocuments);

  const docCount = docsData?.total ?? 0;

  return (
    <TemplateShell title="Dashboard">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">📊 Analytics Dashboard</h1>
          <p className="eduquill-muted">
            Track quiz performance, learning trends, and feedback summaries.
            Visual insights for students and teachers.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div
            className={`eduquill-pill ${
              isBackendHealthy ? "success" : isBackendHealthy === false ? "error" : ""
            }`}
          >
            {isBackendHealthy ? "● System Online" : isBackendHealthy === false ? "● Offline" : "Checking..."}
          </div>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="eduquill-grid four">
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">📄</div>
          <div className="eduquill-metric-value">{docCount}</div>
          <div className="eduquill-metric-label">Documents Indexed</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">📝</div>
          <div className="eduquill-metric-value">—</div>
          <div className="eduquill-metric-label">Quizzes Generated</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">✅</div>
          <div className="eduquill-metric-value">—</div>
          <div className="eduquill-metric-label">Answers Graded</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">💬</div>
          <div className="eduquill-metric-value">—</div>
          <div className="eduquill-metric-label">Chat Sessions</div>
        </div>
      </div>

      <div className="eduquill-grid two" style={{ marginTop: "18px" }}>
        {/* Performance Chart Placeholder */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">📈 Quiz Performance Trends</div>
          <div className="eduquill-chart-placeholder">
            <div className="eduquill-chart-bar-group">
              <div className="eduquill-chart-bar" style={{ height: "60%" }}>
                <span>60%</span>
              </div>
              <div className="eduquill-chart-bar" style={{ height: "75%" }}>
                <span>75%</span>
              </div>
              <div className="eduquill-chart-bar" style={{ height: "85%" }}>
                <span>85%</span>
              </div>
              <div className="eduquill-chart-bar" style={{ height: "70%" }}>
                <span>70%</span>
              </div>
              <div className="eduquill-chart-bar" style={{ height: "90%" }}>
                <span>90%</span>
              </div>
              <div className="eduquill-chart-bar" style={{ height: "80%" }}>
                <span>80%</span>
              </div>
            </div>
            <div className="eduquill-chart-labels">
              <span>Week 1</span>
              <span>Week 2</span>
              <span>Week 3</span>
              <span>Week 4</span>
              <span>Week 5</span>
              <span>Week 6</span>
            </div>
          </div>
          <div className="eduquill-muted" style={{ marginTop: "8px" }}>
            Sample data shown. Real data will populate when quiz and grading
            endpoints are active.
          </div>
        </div>

        {/* Activity Feed */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">🕐 Recent Activity</div>
          <div className="eduquill-activity-feed">
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">📄</span>
              <div>
                <strong>Document uploaded</strong>
                <p className="eduquill-muted">
                  Course syllabus PDF was indexed into the knowledge base
                </p>
              </div>
              <span className="eduquill-muted">Just now</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">💬</span>
              <div>
                <strong>Chat session started</strong>
                <p className="eduquill-muted">
                  Student asked 5 questions about Chapter 3
                </p>
              </div>
              <span className="eduquill-muted">2 min ago</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">📝</span>
              <div>
                <strong>Quiz generated</strong>
                <p className="eduquill-muted">
                  10 MCQ questions created from ML Fundamentals
                </p>
              </div>
              <span className="eduquill-muted">15 min ago</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">✅</span>
              <div>
                <strong>Submissions graded</strong>
                <p className="eduquill-muted">
                  3 student answers auto-graded with feedback
                </p>
              </div>
              <span className="eduquill-muted">30 min ago</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">🎤</span>
              <div>
                <strong>Voice session completed</strong>
                <p className="eduquill-muted">
                  Hands-free conversation about NLP concepts
                </p>
              </div>
              <span className="eduquill-muted">1 hour ago</span>
            </div>
          </div>
        </div>
      </div>

      {/* KPIs */}
      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">🎯 Key Performance Indicators</div>
        <div className="eduquill-grid four">
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">&lt;2s</div>
            <div className="eduquill-kpi-label">Q&A Response Time</div>
            <div className="eduquill-kpi-bar">
              <div className="eduquill-kpi-fill" style={{ width: "85%" }} />
            </div>
          </div>
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">&lt;10min</div>
            <div className="eduquill-kpi-label">Quiz Creation Time</div>
            <div className="eduquill-kpi-bar">
              <div className="eduquill-kpi-fill" style={{ width: "90%" }} />
            </div>
          </div>
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">90%+</div>
            <div className="eduquill-kpi-label">Grading Accuracy</div>
            <div className="eduquill-kpi-bar">
              <div className="eduquill-kpi-fill" style={{ width: "92%" }} />
            </div>
          </div>
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">20%+</div>
            <div className="eduquill-kpi-label">Accessibility Usage</div>
            <div className="eduquill-kpi-bar">
              <div className="eduquill-kpi-fill" style={{ width: "25%" }} />
            </div>
          </div>
        </div>
      </div>
    </TemplateShell>
  );
}
