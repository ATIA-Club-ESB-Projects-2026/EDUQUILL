"use client";

import { useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import TemplateShell from "@/components/eduquill/TemplateShell";
import useSWR from "swr";
import {
  healthCheck,
  listDocuments,
  studyPlanList,
  studyPlanGet,
  fetchStudentDashboard,
  type StudyPlanSession,
  type StudentDashboardData,
  type ActivityFeedItem,
} from "@/lib/apiClient";
import { useAuth } from "@/lib/authContext";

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

const FEATURE_COLORS: Record<string, string> = {
  chat: "#667eea",
  voice: "#f59e0b",
  translation: "#10b981",
  study_plan: "#8b5cf6",
  documents: "#ef4444",
};

export default function DashboardPage() {
  const { user } = useAuth();
  const router = useRouter();

  const { data: backendHealthy } = useSWR("health-check", healthCheck, {
    refreshInterval: 30000,
  });
  const { data: docsData } = useSWR("docs-dash", listDocuments);
  const { data: plansData } = useSWR("plans-dash", studyPlanList, {
    refreshInterval: 30000,
  });

  // Fetch real student analytics from the backend
  const { data: analytics, isLoading: analyticsLoading } = useSWR<StudentDashboardData>(
    user ? "student-dashboard" : null,
    () => fetchStudentDashboard(90),
    { refreshInterval: 30000 }
  );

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
    const plan = latestPlan as Record<string, any>;
    const sessions = (plan.sessions ?? []) as StudyPlanSession[];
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
      title: (plan.title as string) || "Study Plan",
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

  // Teachers are redirected to the teacher dashboard
  useEffect(() => {
    if (user?.role === "teacher") {
      router.push("/teacher-dashboard");
    }
  }, [user, router]);

  if (user?.role === "teacher") {
    return null;
  }

  const m = analytics?.metrics;

  return (
    <TemplateShell title="Dashboard">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">{"\ud83d\udcca"} Analytics Dashboard</h1>
          <p className="eduquill-muted">
            Track your learning activity, study plan progress, and usage
            trends — all powered by your real interactions.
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
          {m && m.streak > 0 && (
            <div className="eduquill-pill" style={{ background: "#fef3c7", color: "#b45309", fontWeight: 700 }}>
              🔥 {m.streak} day streak
            </div>
          )}
        </div>
      </div>

      {/* Key Metrics */}
      <div className="eduquill-grid four">
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcc4"}</div>
          <div className="eduquill-metric-value">{m ? m.documents_indexed : docCount}</div>
          <div className="eduquill-metric-label">Documents Uploaded</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcac"}</div>
          <div className="eduquill-metric-value">{m ? m.total_questions : (analyticsLoading ? "…" : "0")}</div>
          <div className="eduquill-metric-label">Questions Asked</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcc5"}</div>
          <div className="eduquill-metric-value">{m ? m.study_plans_generated : planCount}</div>
          <div className="eduquill-metric-label">Study Plans</div>
        </div>
        <div className="eduquill-metric-card">
          <div className="eduquill-metric-icon">{"\ud83d\udcc6"}</div>
          <div className="eduquill-metric-value">{m ? m.days_active : (analyticsLoading ? "…" : "0")}</div>
          <div className="eduquill-metric-label">Days Active</div>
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
        {/* Weekly Activity Trend */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">
            {"\ud83d\udcc8"} Weekly Activity Trend
          </div>
          {analytics && analytics.weekly_trend.length > 0 ? (
            (() => {
              const maxCount = Math.max(...analytics.weekly_trend.map((w) => w.count), 1);
              return (
                <div
                  style={{
                    display: "flex",
                    alignItems: "flex-end",
                    gap: 6,
                    height: 200,
                    padding: "16px 0 0",
                  }}
                >
                  {analytics.weekly_trend.map((w) => {
                    const pct = (w.count / maxCount) * 100;
                    return (
                      <div
                        key={w.week}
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
                            fontSize: "0.75rem",
                            fontWeight: 700,
                            color: w.count > 0 ? "#667eea" : "#cbd5e1",
                            marginBottom: 4,
                          }}
                        >
                          {w.count || ""}
                        </span>
                        <div
                          style={{
                            width: "65%",
                            height: `${Math.max(pct, 6)}%`,
                            background:
                              w.count > 0
                                ? "linear-gradient(180deg, #667eea 0%, #764ba2 100%)"
                                : "#e2e8f0",
                            borderRadius: "6px 6px 0 0",
                            minHeight: 6,
                            transition: "height 0.5s ease",
                          }}
                        />
                        <span
                          style={{
                            fontSize: "0.6rem",
                            color: "#94a3b8",
                            marginTop: 4,
                            textAlign: "center",
                          }}
                        >
                          {w.label}
                        </span>
                      </div>
                    );
                  })}
                </div>
              );
            })()
          ) : (
            <div className="eduquill-muted" style={{ padding: 24, textAlign: "center" }}>
              {analyticsLoading ? "Loading…" : "No activity data yet. Start using EduQuill to see trends!"}
            </div>
          )}
        </div>

        {/* Feature Breakdown */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">
            {"\ud83e\udde9"} Feature Usage Breakdown
          </div>
          {analytics && Object.keys(analytics.feature_breakdown).length > 0 ? (
            <div style={{ padding: "12px 0" }}>
              {Object.entries(analytics.feature_breakdown)
                .sort(([, a], [, b]) => b.count - a.count)
                .map(([key, fb]) => {
                  const totalInteractions = analytics.total_interactions || 1;
                  const pct = Math.round((fb.count / totalInteractions) * 100);
                  return (
                    <div key={key} style={{ marginBottom: 12 }}>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          marginBottom: 4,
                          fontSize: "0.9rem",
                        }}
                      >
                        <span style={{ fontWeight: 600 }}>
                          {fb.emoji} {fb.label}
                        </span>
                        <span className="eduquill-muted">
                          {fb.count} ({pct}%)
                        </span>
                      </div>
                      <div
                        style={{
                          background: "#e2e8f0",
                          borderRadius: 8,
                          height: 10,
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            width: `${pct}%`,
                            height: "100%",
                            borderRadius: 8,
                            background: FEATURE_COLORS[key] || "#667eea",
                            transition: "width 0.5s ease",
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              <div
                className="eduquill-muted"
                style={{ fontSize: "0.8rem", marginTop: 8, textAlign: "center" }}
              >
                {analytics.total_interactions} total interactions
              </div>
            </div>
          ) : (
            <div className="eduquill-muted" style={{ padding: 24, textAlign: "center" }}>
              {analyticsLoading ? "Loading…" : "No usage data yet."}
            </div>
          )}
        </div>
      </div>

      {/* ═══════ TOP TOPICS + RECENT ACTIVITY ═══════ */}
      <div className="eduquill-grid two" style={{ marginTop: 18 }}>
        {/* Top Topics & Weak Areas */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">
            {"\ud83c\udfaf"} Top Topics & Focus Areas
          </div>
          {analytics && analytics.top_topics.length > 0 ? (
            <div style={{ padding: "12px 0" }}>
              {analytics.top_topics.slice(0, 8).map((tp) => {
                const maxTopicCount = analytics.top_topics[0]?.count || 1;
                const pct = Math.round((tp.count / maxTopicCount) * 100);
                const isWeak = analytics.weak_areas.includes(tp.topic);
                return (
                  <div key={tp.topic} style={{ marginBottom: 10 }}>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        marginBottom: 4,
                        fontSize: "0.85rem",
                      }}
                    >
                      <span
                        style={{
                          fontWeight: 600,
                          maxWidth: "70%",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                        title={tp.topic}
                      >
                        {tp.topic}
                        {isWeak && (
                          <span
                            style={{
                              marginLeft: 6,
                              fontSize: "0.7rem",
                              background: "#fef2f2",
                              color: "#dc2626",
                              padding: "1px 6px",
                              borderRadius: 8,
                              fontWeight: 700,
                            }}
                          >
                            needs focus
                          </span>
                        )}
                      </span>
                      <span className="eduquill-muted">
                        {tp.count}×
                      </span>
                    </div>
                    <div
                      style={{
                        background: "#e2e8f0",
                        borderRadius: 8,
                        height: 8,
                        overflow: "hidden",
                      }}
                    >
                      <div
                        style={{
                          width: `${pct}%`,
                          height: "100%",
                          borderRadius: 8,
                          background: isWeak
                            ? "linear-gradient(90deg, #ef4444, #f97316)"
                            : "linear-gradient(90deg, #667eea, #764ba2)",
                          transition: "width 0.5s ease",
                        }}
                      />
                    </div>
                  </div>
                );
              })}
              {analytics.upcoming_exams.length > 0 && (
                <div style={{ marginTop: 16 }}>
                  <div
                    style={{
                      fontSize: "0.8rem",
                      fontWeight: 700,
                      color: "#b45309",
                      marginBottom: 6,
                    }}
                  >
                    📝 Upcoming Exams
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                    {analytics.upcoming_exams.map((ex) => (
                      <span
                        key={ex}
                        style={{
                          background: "#fef3c7",
                          color: "#92400e",
                          borderRadius: 16,
                          padding: "3px 10px",
                          fontSize: "0.75rem",
                          fontWeight: 600,
                        }}
                      >
                        {ex}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="eduquill-muted" style={{ padding: 24, textAlign: "center" }}>
              {analyticsLoading
                ? "Loading…"
                : "Ask questions in chat or voice to see your top topics here."}
            </div>
          )}
        </div>

        {/* Real Activity Feed */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">
            {"\ud83d\udd50"} Recent Activity
          </div>
          {analytics && analytics.recent_activity.length > 0 ? (
            <div className="eduquill-activity-feed">
              {analytics.recent_activity.slice(0, 10).map((act: ActivityFeedItem) => (
                <div key={act.id} className="eduquill-activity-item">
                  <span className="eduquill-activity-icon">{act.emoji}</span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <strong
                      style={{
                        display: "block",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {act.description}
                    </strong>
                    {act.topic && (
                      <p
                        className="eduquill-muted"
                        style={{
                          margin: "2px 0 0",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        Topic: {act.topic}
                      </p>
                    )}
                  </div>
                  <span
                    className="eduquill-muted"
                    style={{ whiteSpace: "nowrap", fontSize: "0.8rem" }}
                  >
                    {act.time_ago}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="eduquill-muted" style={{ padding: 24, textAlign: "center" }}>
              {analyticsLoading
                ? "Loading…"
                : "No activity yet. Start chatting, uploading documents, or creating study plans!"}
            </div>
          )}
        </div>
      </div>

      {/* ═══════ LEARNING INSIGHTS ═══════ */}
      <div className="eduquill-card" style={{ marginTop: 18 }}>
        <div className="eduquill-section-title">
          {"\ud83d\udca1"} Learning Insights
        </div>
        <div className="eduquill-grid four">
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">
              {m?.total_questions ?? "—"}
            </div>
            <div className="eduquill-kpi-label">Questions Asked</div>
            <div className="eduquill-kpi-bar">
              <div
                className="eduquill-kpi-fill"
                style={{
                  width: `${Math.min(100, (m?.total_questions ?? 0) * 2)}%`,
                  background: "#667eea",
                }}
              />
            </div>
          </div>
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">
              {m?.plan_adherence !== null && m?.plan_adherence !== undefined
                ? `${m.plan_adherence}%`
                : "—"}
            </div>
            <div className="eduquill-kpi-label">Study Plan Adherence</div>
            <div className="eduquill-kpi-bar">
              <div
                className="eduquill-kpi-fill"
                style={{
                  width: `${m?.plan_adherence ?? 0}%`,
                  background:
                    (m?.plan_adherence ?? 0) >= 80
                      ? "#22c55e"
                      : (m?.plan_adherence ?? 0) >= 50
                        ? "#f59e0b"
                        : "#ef4444",
                }}
              />
            </div>
          </div>
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">
              {m?.translations ?? "—"}
            </div>
            <div className="eduquill-kpi-label">Translations</div>
            <div className="eduquill-kpi-bar">
              <div
                className="eduquill-kpi-fill"
                style={{
                  width: `${Math.min(100, (m?.translations ?? 0) * 5)}%`,
                  background: "#10b981",
                }}
              />
            </div>
          </div>
          <div className="eduquill-kpi">
            <div className="eduquill-kpi-target">
              {m?.streak ?? 0}
            </div>
            <div className="eduquill-kpi-label">Day Streak 🔥</div>
            <div className="eduquill-kpi-bar">
              <div
                className="eduquill-kpi-fill"
                style={{
                  width: `${Math.min(100, (m?.streak ?? 0) * 10)}%`,
                  background: "linear-gradient(90deg, #f59e0b, #ef4444)",
                }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* ═══════ DOCUMENT TOPICS + LANGUAGES ═══════ */}
      {analytics &&
        (analytics.document_topics.length > 0 ||
          analytics.languages_used.length > 0 ||
          analytics.study_subjects.length > 0) && (
          <div className="eduquill-card" style={{ marginTop: 18 }}>
            <div className="eduquill-section-title">
              {"\ud83d\udcda"} Your Learning Context
            </div>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: 16,
                padding: "12px 0",
              }}
            >
              {analytics.study_subjects.length > 0 && (
                <div>
                  <div
                    style={{
                      fontSize: "0.75rem",
                      fontWeight: 700,
                      color: "#7c3aed",
                      marginBottom: 6,
                    }}
                  >
                    📅 Study Plan Subjects
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    {analytics.study_subjects.map((s) => (
                      <span
                        key={s}
                        style={{
                          background: "#ede9fe",
                          color: "#5b21b6",
                          borderRadius: 16,
                          padding: "3px 10px",
                          fontSize: "0.75rem",
                          fontWeight: 500,
                        }}
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {analytics.document_topics.length > 0 && (
                <div>
                  <div
                    style={{
                      fontSize: "0.75rem",
                      fontWeight: 700,
                      color: "#1d4ed8",
                      marginBottom: 6,
                    }}
                  >
                    📄 Document Topics
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    {analytics.document_topics.slice(0, 10).map((t) => (
                      <span
                        key={t}
                        style={{
                          background: "#dbeafe",
                          color: "#1e40af",
                          borderRadius: 16,
                          padding: "3px 10px",
                          fontSize: "0.75rem",
                          fontWeight: 500,
                        }}
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {analytics.languages_used.length > 0 && (
                <div>
                  <div
                    style={{
                      fontSize: "0.75rem",
                      fontWeight: 700,
                      color: "#047857",
                      marginBottom: 6,
                    }}
                  >
                    🌐 Languages
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    {analytics.languages_used.map((l) => (
                      <span
                        key={l}
                        style={{
                          background: "#d1fae5",
                          color: "#065f46",
                          borderRadius: 16,
                          padding: "3px 10px",
                          fontSize: "0.75rem",
                          fontWeight: 500,
                        }}
                      >
                        {l}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
    </TemplateShell>
  );
}
