"use client";

import { useMemo } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import useSWR from "swr";
import {
  healthCheck,
  listDocuments,
  studyPlanList,
  studyPlanGet,
  type StudyPlanSession,
} from "@/lib/apiClient";

/* ── helpers ── */
function computeHours(sessions: StudyPlanSession[]): number {
  let total = 0;
  for (const s of sessions) {
    try {
      const sp = (s.start_time || "0:0").split(":");
      const ep = (s.end_time || "0:0").split(":");
      total +=
        (parseInt(ep[0]) * 60 +
          parseInt(ep[1]) -
          (parseInt(sp[0]) * 60 + parseInt(sp[1]))) /
        60;
    } catch {
      /* skip */
    }
  }
  return total;
}

const SUBJECT_COLORS = [
  "#667eea",
  "#764ba2",
  "#f093fb",
  "#4facfe",
  "#43e97b",
  "#fa709a",
  "#fee140",
  "#30cfd0",
  "#a18cd1",
  "#fbc2eb",
];

export default function DashboardPage() {
  const { data: backendHealthy } = useSWR("health-check", healthCheck, {
    refreshInterval: 30000,
  });
  const { data: docsData } = useSWR("docs-dash", listDocuments);
  const { data: plansData } = useSWR("plans-dash", studyPlanList, {
    refreshInterval: 30000,
  });

  // Fetch the first (most recent) plan's sessions for analytics
  const latestPlanId =
    plansData?.plans && plansData.plans.length > 0
      ? (plansData.plans[0] as Record<string, unknown>).plan_id as string | undefined
      : undefined;

  const { data: latestPlan } = useSWR(
    latestPlanId ? `plan-detail-${latestPlanId}` : null,
    () => (latestPlanId ? studyPlanGet(latestPlanId) : null),
    { refreshInterval: 30000 }
  );

  const docCount = docsData?.total ?? 0;
  const planCount = plansData?.total ?? 0;

  // Compute analytics from latest plan
  const planAnalytics = useMemo(() => {
    if (!latestPlan) return null;
    const sessions = (latestPlan.sessions ?? []) as StudyPlanSession[];
    const studySessions = sessions.filter((s) => s.type === "study");
    const breakSessions = sessions.filter(
      (s) => s.type === "break" || s.type === "long_break"
    );
    const completed = studySessions.filter(
      (s) => s.status === "completed"
    ).length;
    const missed = studySessions.filter((s) => s.status === "missed").length;
    const makeups = studySessions.filter((s) => s.is_makeup_session).length;
    const remaining = studySessions.length - completed - missed;
    const progress =
      studySessions.length > 0
        ? Math.round((completed / studySessions.length) * 100)
        : 0;
    const totalHours = computeHours(studySessions);
    const uniqueDays = new Set(sessions.map((s) => s.date)).size;

    // Subject distribution
    const subjectMap = new Map<string, number>();
    for (const s of studySessions) {
      const subj = s.subject || "Other";
      try {
        const sp = (s.start_time || "0:0").split(":");
        const ep = (s.end_time || "0:0").split(":");
        const hrs =
          (parseInt(ep[0]) * 60 +
            parseInt(ep[1]) -
            (parseInt(sp[0]) * 60 + parseInt(sp[1]))) /
          60;
        subjectMap.set(subj, (subjectMap.get(subj) || 0) + hrs);
      } catch {
        /* skip */
      }
    }
    const subjectHours = [...subjectMap.entries()].sort(([, a], [, b]) => b - a);
    const maxSubjectHours =
      subjectHours.length > 0 ? subjectHours[0][1] : 1;

    // Daily load
    const dailyMap = new Map<string, number>();
    for (const s of studySessions) {
      dailyMap.set(s.date, (dailyMap.get(s.date) || 0) + 1);
    }
    const dailyLoad = [...dailyMap.entries()].sort(([a], [b]) =>
      a.localeCompare(b)
    );
    const maxDailyLoad = Math.max(...dailyLoad.map(([, v]) => v), 1);

    // Difficulty distribution
    const diffMap = new Map<number, number>();
    for (const s of studySessions) {
      const d = (s as Record<string, unknown>).difficulty as number || 3;
      diffMap.set(d, (diffMap.get(d) || 0) + 1);
    }
    const diffDist = [...diffMap.entries()].sort(([a], [b]) => a - b);

    return {
      title: (latestPlan.title as string) || "Study Plan",
      totalSessions: sessions.length,
      studyCount: studySessions.length,
      breakCount: breakSessions.length,
      completed,
      missed,
      remaining,
      makeups,
      progress,
      totalHours,
      uniqueDays,
      subjectHours,
      maxSubjectHours,
      dailyLoad,
      maxDailyLoad,
      diffDist,
      avgPerDay:
        uniqueDays > 0
          ? (studySessions.length / uniqueDays).toFixed(1)
          : "0",
    };
  }, [latestPlan]);

  return (
    <TemplateShell title="Dashboard">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">{"\ud83d\udcca"} Analytics Dashboard</h1>
          <p className="eduquill-muted">
            Track quiz performance, study plan progress, learning trends, and
            feedback summaries. Visual insights for students and teachers.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div
            className={`eduquill-pill ${
              backendHealthy
                ? "success"
                : backendHealthy === false
                  ? "error"
                  : ""
            }`}
          >
            {backendHealthy
              ? "\u25cf System Online"
              : backendHealthy === false
                ? "\u25cf Offline"
                : "Checking..."}
          </div>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="eduquill-grid four">
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcc4"}</div>
          <div className="eduquill-metric-value">{docCount}</div>
          <div className="eduquill-metric-label">Documents Indexed</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcdd"}</div>
          <div className="eduquill-metric-value">&mdash;</div>
          <div className="eduquill-metric-label">Quizzes Generated</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcc5"}</div>
          <div className="eduquill-metric-value">{planCount}</div>
          <div className="eduquill-metric-label">Study Plans</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcac"}</div>
          <div className="eduquill-metric-value">&mdash;</div>
          <div className="eduquill-metric-label">Chat Sessions</div>
        </div>
      </div>

      {/* ═══════ STUDY PLAN ANALYTICS ═══════ */}
      {planAnalytics && (
        <>
          {/* Progress + Summary */}
          <div className="eduquill-grid two" style={{ marginTop: 18 }}>
            {/* Progress ring */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udcc5"} Study Plan Progress — {planAnalytics.title}
              </div>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 28,
                  padding: "16px 0",
                }}
              >
                <div
                  style={{ position: "relative", width: 130, height: 130 }}
                >
                  <svg viewBox="0 0 100 100" width="130" height="130">
                    <circle
                      cx="50"
                      cy="50"
                      r="40"
                      fill="none"
                      stroke="#e2e8f0"
                      strokeWidth="8"
                    />
                    <circle
                      cx="50"
                      cy="50"
                      r="40"
                      fill="none"
                      stroke="#667eea"
                      strokeWidth="8"
                      strokeDasharray={`${planAnalytics.progress * 2.51} 251`}
                      strokeLinecap="round"
                      transform="rotate(-90 50 50)"
                    />
                  </svg>
                  <div
                    style={{
                      position: "absolute",
                      top: "50%",
                      left: "50%",
                      transform: "translate(-50%, -50%)",
                      fontSize: "1.6rem",
                      fontWeight: 800,
                      color: "#667eea",
                    }}
                  >
                    {planAnalytics.progress}%
                  </div>
                </div>
                <div style={{ lineHeight: 2 }}>
                  <div>
                    {"\u2705"} <strong>{planAnalytics.completed}</strong>{" "}
                    completed
                  </div>
                  <div>
                    {"\u274c"} <strong>{planAnalytics.missed}</strong> missed
                  </div>
                  <div>
                    {"\u23f3"} <strong>{planAnalytics.remaining}</strong>{" "}
                    remaining
                  </div>
                  {planAnalytics.makeups > 0 && (
                    <div>
                      {"\ud83d\udd04"} <strong>{planAnalytics.makeups}</strong>{" "}
                      makeup(s)
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Plan summary stats */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udccb"} Plan Summary
              </div>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr",
                  gap: 14,
                  padding: "16px 0",
                }}
              >
                <div
                  style={{
                    textAlign: "center",
                    padding: 14,
                    background: "#f1f5fd",
                    borderRadius: 10,
                  }}
                >
                  <div
                    style={{
                      fontSize: "1.8rem",
                      fontWeight: 800,
                      color: "#667eea",
                    }}
                  >
                    {planAnalytics.totalHours.toFixed(1)}
                  </div>
                  <div
                    className="eduquill-muted"
                    style={{ fontSize: "0.85rem" }}
                  >
                    Total Study Hours
                  </div>
                </div>
                <div
                  style={{
                    textAlign: "center",
                    padding: 14,
                    background: "#fdf1f8",
                    borderRadius: 10,
                  }}
                >
                  <div
                    style={{
                      fontSize: "1.8rem",
                      fontWeight: 800,
                      color: "#764ba2",
                    }}
                  >
                    {planAnalytics.uniqueDays}
                  </div>
                  <div
                    className="eduquill-muted"
                    style={{ fontSize: "0.85rem" }}
                  >
                    Study Days
                  </div>
                </div>
                <div
                  style={{
                    textAlign: "center",
                    padding: 14,
                    background: "#f0fdf4",
                    borderRadius: 10,
                  }}
                >
                  <div
                    style={{
                      fontSize: "1.8rem",
                      fontWeight: 800,
                      color: "#22c55e",
                    }}
                  >
                    {planAnalytics.studyCount}
                  </div>
                  <div
                    className="eduquill-muted"
                    style={{ fontSize: "0.85rem" }}
                  >
                    Study Sessions
                  </div>
                </div>
                <div
                  style={{
                    textAlign: "center",
                    padding: 14,
                    background: "#fff7ed",
                    borderRadius: 10,
                  }}
                >
                  <div
                    style={{
                      fontSize: "1.8rem",
                      fontWeight: 800,
                      color: "#f59e0b",
                    }}
                  >
                    {planAnalytics.avgPerDay}
                  </div>
                  <div
                    className="eduquill-muted"
                    style={{ fontSize: "0.85rem" }}
                  >
                    Avg Sessions / Day
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Subject Distribution + Daily Load */}
          <div className="eduquill-grid two" style={{ marginTop: 18 }}>
            {/* Subject Distribution */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udcda"} Subject Distribution
              </div>
              {planAnalytics.subjectHours.length > 0 ? (
                <div style={{ padding: "12px 0" }}>
                  {planAnalytics.subjectHours.map(([subj, hrs], i) => (
                    <div key={subj} style={{ marginBottom: 10 }}>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          marginBottom: 4,
                          fontSize: "0.9rem",
                        }}
                      >
                        <span style={{ fontWeight: 600 }}>{subj}</span>
                        <span className="eduquill-muted">
                          {hrs.toFixed(1)}h
                        </span>
                      </div>
                      <div
                        style={{
                          background: "#e2e8f0",
                          borderRadius: 8,
                          height: 12,
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            width: `${(hrs / planAnalytics.maxSubjectHours) * 100}%`,
                            height: "100%",
                            borderRadius: 8,
                            background:
                              SUBJECT_COLORS[i % SUBJECT_COLORS.length],
                            transition: "width 0.5s ease",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="eduquill-muted" style={{ padding: 20 }}>
                  No subject data available.
                </div>
              )}
            </div>

            {/* Daily Study Load */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udcc8"} Daily Study Load
              </div>
              {planAnalytics.dailyLoad.length > 0 ? (
                <div
                  style={{
                    display: "flex",
                    alignItems: "flex-end",
                    gap: 4,
                    height: 180,
                    padding: "12px 0 0",
                  }}
                >
                  {planAnalytics.dailyLoad.map(([date, count]) => {
                    const pct = (count / planAnalytics.maxDailyLoad) * 100;
                    const d = new Date(date + "T00:00:00");
                    const label = d.toLocaleDateString("en-US", {
                      weekday: "short",
                      day: "numeric",
                    });
                    return (
                      <div
                        key={date}
                        style={{
                          flex: 1,
                          display: "flex",
                          flexDirection: "column",
                          alignItems: "center",
                          minWidth: 0,
                        }}
                      >
                        <span
                          style={{
                            fontSize: "0.7rem",
                            fontWeight: 600,
                            color: "#667eea",
                            marginBottom: 4,
                          }}
                        >
                          {count}
                        </span>
                        <div
                          style={{
                            width: "70%",
                            height: `${Math.max(pct, 8)}%`,
                            background:
                              "linear-gradient(180deg, #667eea 0%, #764ba2 100%)",
                            borderRadius: "6px 6px 0 0",
                            minHeight: 8,
                            transition: "height 0.5s ease",
                          }}
                        />
                        <span
                          style={{
                            fontSize: "0.65rem",
                            color: "#94a3b8",
                            marginTop: 4,
                            textAlign: "center",
                            whiteSpace: "nowrap",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            maxWidth: "100%",
                          }}
                        >
                          {label}
                        </span>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="eduquill-muted" style={{ padding: 20 }}>
                  No daily data available.
                </div>
              )}
            </div>
          </div>
        </>
      )}

      {/* No study plan yet */}
      {!planAnalytics && (
        <div
          className="eduquill-card"
          style={{ marginTop: 18, textAlign: "center", padding: 30 }}
        >
          <div style={{ fontSize: "2rem", marginBottom: 8 }}>
            {"\ud83d\udcc5"}
          </div>
          <div style={{ fontWeight: 600, marginBottom: 4 }}>
            No Study Plan Yet
          </div>
          <div className="eduquill-muted">
            Go to the{" "}
            <a
              href="/study-plan"
              style={{ color: "#667eea", textDecoration: "underline" }}
            >
              Study Plan
            </a>{" "}
            page to create your first plan. Analytics will appear here
            automatically.
          </div>
        </div>
      )}

      <div className="eduquill-grid two" style={{ marginTop: 18 }}>
        {/* Performance Chart Placeholder */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">
            {"\ud83d\udcc8"} Quiz Performance Trends
          </div>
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
          <div className="eduquill-section-title">
            {"\ud83d\udd50"} Recent Activity
          </div>
          <div className="eduquill-activity-feed">
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">{"\ud83d\udcc4"}</span>
              <div>
                <strong>Document uploaded</strong>
                <p className="eduquill-muted">
                  Course syllabus PDF was indexed into the knowledge base
                </p>
              </div>
              <span className="eduquill-muted">Just now</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">{"\ud83d\udcac"}</span>
              <div>
                <strong>Chat session started</strong>
                <p className="eduquill-muted">
                  Student asked 5 questions about Chapter 3
                </p>
              </div>
              <span className="eduquill-muted">2 min ago</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">{"\ud83d\udcdd"}</span>
              <div>
                <strong>Quiz generated</strong>
                <p className="eduquill-muted">
                  10 MCQ questions created from ML Fundamentals
                </p>
              </div>
              <span className="eduquill-muted">15 min ago</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">{"\u2705"}</span>
              <div>
                <strong>Submissions graded</strong>
                <p className="eduquill-muted">
                  3 student answers auto-graded with feedback
                </p>
              </div>
              <span className="eduquill-muted">30 min ago</span>
            </div>
            <div className="eduquill-activity-item">
              <span className="eduquill-activity-icon">{"\ud83c\udfa4"}</span>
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
        <div className="eduquill-section-title">
          {"\ud83c\udfaf"} Key Performance Indicators
        </div>
        <div className="eduquill-grid four">
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">&lt;2s</div>
            <div className="eduquill-kpi-label">Q&amp;A Response Time</div>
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
