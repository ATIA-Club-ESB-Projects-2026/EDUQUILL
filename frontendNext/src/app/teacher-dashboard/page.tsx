"use client";

import { useState, useEffect } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { useAuth } from "@/lib/authContext";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import {
  fetchTeacherDashboard,
  fetchTeacherRecommendations,
  type TeacherDashboardData,
  type TeacherRecommendationsData,
  type TeacherStudentCard,
} from "@/lib/apiClient";

/* ── colour palette ── */
const COLORS = {
  purple: "#667eea",
  violet: "#764ba2",
  pink: "#f093fb",
  blue: "#4facfe",
  green: "#43e97b",
  rose: "#fa709a",
  yellow: "#fee140",
  teal: "#30cfd0",
  lavender: "#a18cd1",
  salmon: "#fbc2eb",
};
const BAR_COLORS = Object.values(COLORS);

const FEATURE_META: Record<string, { label: string; emoji: string; color: string }> = {
  chat: { label: "Chat", emoji: "💬", color: COLORS.purple },
  voice: { label: "Voice", emoji: "🎤", color: COLORS.violet },
  translation: { label: "Translation", emoji: "🌐", color: COLORS.blue },
  study_plan: { label: "Study Plan", emoji: "📅", color: COLORS.green },
  documents: { label: "Documents", emoji: "📄", color: COLORS.rose },
};

const RISK_STYLES: Record<string, { bg: string; text: string; label: string; dot: string }> = {
  high: { bg: "#fff0f0", text: "#dc3545", label: "At Risk", dot: "🔴" },
  medium: { bg: "#fff8e5", text: "#e67e22", label: "Watch", dot: "🟡" },
  low: { bg: "#f0fff4", text: "#28a745", label: "On Track", dot: "🟢" },
};

const PRIORITY_COLORS: Record<string, string> = {
  high: "#dc3545",
  medium: "#e67e22",
  low: "#28a745",
};

/* ── Helper: horizontal mini-bar chart ── */
function MiniBar({ items, maxVal }: { items: { label: string; value: number; color?: string }[]; maxVal: number }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      {items.map((it, i) => (
        <div key={it.label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 110, fontSize: 13, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={it.label}>
            {it.label}
          </span>
          <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 4, height: 18, position: "relative" }}>
            <div style={{
              width: `${Math.max((it.value / maxVal) * 100, 4)}%`,
              background: it.color || BAR_COLORS[i % BAR_COLORS.length],
              borderRadius: 4, height: "100%", transition: "width 0.4s",
            }} />
          </div>
          <span style={{ fontSize: 13, minWidth: 28, textAlign: "right", fontWeight: 600 }}>{it.value}</span>
        </div>
      ))}
    </div>
  );
}

/* ── Helper: KPI card ── */
function KpiCard({ icon, value, label, sub, color }: { icon: string; value: string | number; label: string; sub?: string; color?: string }) {
  return (
    <div className="eduquill-card" style={{ textAlign: "center", padding: "18px 12px", borderTop: `3px solid ${color || COLORS.purple}` }}>
      <div style={{ fontSize: 28 }}>{icon}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color: color || "#333" }}>{value}</div>
      <div style={{ fontSize: 13, color: "#888" }}>{label}</div>
      {sub && <div style={{ fontSize: 11, color: "#aaa", marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

/* ── Helper: engagement gauge ── */
function EngagementGauge({ score }: { score: number }) {
  const color = score >= 70 ? "#28a745" : score >= 40 ? "#e67e22" : "#dc3545";
  const circumference = 2 * Math.PI * 36;
  const offset = circumference - (score / 100) * circumference;
  return (
    <svg width="90" height="90" viewBox="0 0 90 90">
      <circle cx="45" cy="45" r="36" fill="none" stroke="#f0f0f0" strokeWidth="8" />
      <circle cx="45" cy="45" r="36" fill="none" stroke={color} strokeWidth="8"
        strokeDasharray={circumference} strokeDashoffset={offset}
        strokeLinecap="round" transform="rotate(-90 45 45)" style={{ transition: "stroke-dashoffset 0.6s" }} />
      <text x="45" y="45" textAnchor="middle" dominantBaseline="central"
        style={{ fontSize: 18, fontWeight: 700, fill: color }}>{score}</text>
    </svg>
  );
}

/* ── Main ── */
export default function TeacherDashboardPage() {
  const { user, token, loading: authLoading } = useAuth();
  const router = useRouter();
  const [days, setDays] = useState(30);
  const [expandedStudent, setExpandedStudent] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "students" | "insights">("overview");

  const { data: dash, isLoading, error } = useSWR<TeacherDashboardData>(
    token ? `teacher-dash-${days}` : null,
    () => fetchTeacherDashboard(token!, days),
    { refreshInterval: 30_000 }
  );

  const { data: recs, isLoading: recsLoading } = useSWR<TeacherRecommendationsData>(
    token && activeTab === "insights" ? `teacher-recs-${days}` : null,
    () => fetchTeacherRecommendations(token!, days),
    { revalidateOnFocus: false }
  );

  if (authLoading) return null;
  if (!user) { router.push("/login"); return null; }
  if (user.role !== "teacher") { router.push("/dashboard"); return null; }

  const engagement = dash?.engagement;
  const studyStats = dash?.study_plan_stats;

  return (
    <TemplateShell title="Teacher Dashboard">
      {/* ── Header ── */}
      <div className="eduquill-page-header" style={{ marginBottom: 20 }}>
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">👩‍🏫 Teacher Dashboard</h1>
          <p className="eduquill-muted">
            Class insights &amp; analytics — {user.full_name}
            {dash && <span style={{ marginLeft: 8, fontSize: 11, color: "#aaa" }}>Updated: {new Date(dash.generated_at).toLocaleTimeString()}</span>}
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <label style={{ fontSize: 13 }}>Period:</label>
          <select className="eduquill-form-control" style={{ width: "auto" }} value={days}
            onChange={(e) => setDays(Number(e.target.value))}>
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
        </div>
      </div>

      {/* ── Tabs ── */}
      <div style={{ display: "flex", gap: 0, marginBottom: 20, borderBottom: "2px solid #eee" }}>
        {(["overview", "students", "insights"] as const).map((tab) => (
          <button key={tab} onClick={() => setActiveTab(tab)} style={{
            padding: "10px 24px", fontSize: 14, fontWeight: activeTab === tab ? 700 : 400,
            color: activeTab === tab ? COLORS.purple : "#888",
            borderBottom: activeTab === tab ? `3px solid ${COLORS.purple}` : "3px solid transparent",
            background: "none", border: "none", cursor: "pointer", transition: "all 0.2s",
            textTransform: "capitalize",
          }}>
            {tab === "overview" ? "📊 Overview" : tab === "students" ? `🎓 Students${dash ? ` (${dash.total_students})` : ""}` : "💡 AI Insights"}
          </button>
        ))}
      </div>

      {isLoading && (
        <div className="eduquill-card" style={{ textAlign: "center", padding: 40 }}>
          <div style={{ fontSize: 32, marginBottom: 8 }}>⏳</div>
          Loading analytics…
        </div>
      )}

      {error && (
        <div className="alert alert-danger">
          Failed to load dashboard: {(error as Error)?.message || String(error)}
        </div>
      )}

      {dash && activeTab === "overview" && (
        <>
          {/* ── KPI row ── */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 14, marginBottom: 24 }}>
            <KpiCard icon="🎓" value={dash.total_students} label="Total Students" color={COLORS.purple} />
            <KpiCard icon="✅" value={dash.active_students} label="Active Students"
              sub={`${engagement?.engagement_rate ?? 0}% engagement`} color={COLORS.green} />
            <KpiCard icon="⚠️" value={dash.inactive_students_count} label="Inactive" color={COLORS.rose} />
            <KpiCard icon="💬" value={dash.total_interactions} label="Total Interactions"
              sub={`~${engagement?.avg_interactions_per_student ?? 0} per student`} color={COLORS.blue} />
            <KpiCard icon="📅" value={studyStats?.total_plans_generated ?? 0} label="Study Plans Created"
              sub={`${studyStats?.students_with_plans ?? 0} students`} color={COLORS.teal} />
            <KpiCard icon="📋" value={studyStats?.avg_adherence != null ? `${studyStats.avg_adherence}%` : "—"} label="Avg Plan Adherence" color={COLORS.violet} />
          </div>

          {/* ── Engagement + Risk breakdown ── */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
            <div className="eduquill-card">
              <div className="eduquill-section-title">📊 Class Engagement</div>
              <div style={{ display: "flex", alignItems: "center", gap: 24, marginTop: 8 }}>
                <EngagementGauge score={Math.round(engagement?.avg_engagement_score ?? 0)} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 13, color: "#888", marginBottom: 6 }}>Avg Engagement Score</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span style={{ fontSize: 13, width: 80 }}>🟢 On Track</span>
                      <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 4, height: 14 }}>
                        <div style={{ width: `${dash.active_students > 0 ? ((engagement?.risk_breakdown.low ?? 0) / dash.active_students) * 100 : 0}%`, background: "#28a745", borderRadius: 4, height: "100%", transition: "width 0.4s" }} />
                      </div>
                      <span style={{ fontSize: 13, fontWeight: 600, minWidth: 20 }}>{engagement?.risk_breakdown.low ?? 0}</span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span style={{ fontSize: 13, width: 80 }}>🟡 Watch</span>
                      <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 4, height: 14 }}>
                        <div style={{ width: `${dash.active_students > 0 ? ((engagement?.risk_breakdown.medium ?? 0) / dash.active_students) * 100 : 0}%`, background: "#e67e22", borderRadius: 4, height: "100%", transition: "width 0.4s" }} />
                      </div>
                      <span style={{ fontSize: 13, fontWeight: 600, minWidth: 20 }}>{engagement?.risk_breakdown.medium ?? 0}</span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span style={{ fontSize: 13, width: 80 }}>🔴 At Risk</span>
                      <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 4, height: 14 }}>
                        <div style={{ width: `${dash.active_students > 0 ? ((engagement?.risk_breakdown.high ?? 0) / dash.active_students) * 100 : 0}%`, background: "#dc3545", borderRadius: 4, height: "100%", transition: "width 0.4s" }} />
                      </div>
                      <span style={{ fontSize: 13, fontWeight: 600, minWidth: 20 }}>{engagement?.risk_breakdown.high ?? 0}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="eduquill-card">
              <div className="eduquill-section-title">📈 Feature Adoption</div>
              {Object.keys(dash.feature_breakdown).length > 0 ? (
                <MiniBar
                  items={Object.entries(dash.feature_breakdown)
                    .sort(([, a], [, b]) => b - a)
                    .map(([key, value]) => ({
                      label: `${FEATURE_META[key]?.emoji ?? "📌"} ${FEATURE_META[key]?.label ?? key}`,
                      value,
                      color: FEATURE_META[key]?.color,
                    }))}
                  maxVal={Math.max(...Object.values(dash.feature_breakdown), 1)}
                />
              ) : (
                <p className="eduquill-muted">No feature usage yet.</p>
              )}
            </div>
          </div>

          {/* ── Topics + Difficulty ── */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
            <div className="eduquill-card">
              <div className="eduquill-section-title">🔥 Top Topics Asked</div>
              {dash.top_topics.length > 0 ? (
                <MiniBar
                  items={dash.top_topics.map((t) => ({ label: t.topic, value: t.count }))}
                  maxVal={dash.top_topics[0]?.count || 1}
                />
              ) : (
                <p className="eduquill-muted">No topics recorded yet.</p>
              )}
            </div>

            <div className="eduquill-card">
              <div className="eduquill-section-title">⚠️ Difficulty Areas</div>
              {dash.difficulty_insights.length > 0 ? (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {dash.difficulty_insights.slice(0, 5).map((di) => (
                    <div key={di.topic} style={{ background: "#fff8e5", borderRadius: 8, padding: "8px 12px", borderLeft: "3px solid #f0ad4e" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <strong style={{ fontSize: 14 }}>{di.topic}</strong>
                        <div style={{ display: "flex", gap: 8, fontSize: 12, color: "#888" }}>
                          <span>❓ {di.question_count} questions</span>
                          <span>👥 {di.student_count} students</span>
                        </div>
                      </div>
                      <ul style={{ margin: "4px 0 0 16px", fontSize: 12, color: "#666" }}>
                        {di.sample_questions.slice(0, 2).map((q, i) => (
                          <li key={i}>&ldquo;{q.length > 60 ? q.slice(0, 60) + "…" : q}&rdquo;</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="eduquill-muted">No difficulty patterns detected yet.</p>
              )}
            </div>
          </div>

          {/* ── Study Plan Stats + Upcoming Exams ── */}
          {(studyStats && (studyStats.class_subjects.length > 0 || studyStats.upcoming_exams.length > 0)) && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
              <div className="eduquill-card">
                <div className="eduquill-section-title">📚 Study Plan Subjects</div>
                {studyStats.class_subjects.length > 0 ? (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
                    {studyStats.class_subjects.map((s) => (
                      <span key={s.subject} style={{
                        padding: "4px 12px", borderRadius: 20, fontSize: 13,
                        background: "#f0f0ff", color: COLORS.purple, fontWeight: 500,
                      }}>
                        {s.subject} <span style={{ fontSize: 11, color: "#888" }}>({s.student_count} student{s.student_count > 1 ? "s" : ""})</span>
                      </span>
                    ))}
                  </div>
                ) : <p className="eduquill-muted">No study plans created yet.</p>}
              </div>

              <div className="eduquill-card">
                <div className="eduquill-section-title">📝 Upcoming Exams</div>
                {studyStats.upcoming_exams.length > 0 ? (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
                    {studyStats.upcoming_exams.map((ex) => (
                      <span key={ex} style={{
                        padding: "4px 12px", borderRadius: 20, fontSize: 13,
                        background: "#fff0f0", color: "#dc3545", fontWeight: 500,
                      }}>
                        🗓 {ex}
                      </span>
                    ))}
                  </div>
                ) : <p className="eduquill-muted">No upcoming exams.</p>}
              </div>
            </div>
          )}

          {/* ── Weekly Activity Trend ── */}
          {dash.weekly_trend.length > 0 && (
            <div className="eduquill-card" style={{ marginBottom: 24 }}>
              <div className="eduquill-section-title">📈 Weekly Activity Trend</div>
              <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 140, paddingTop: 10 }}>
                {dash.weekly_trend.map((w) => {
                  const max = Math.max(...dash.weekly_trend.map((x) => x.count), 1);
                  const pct = (w.count / max) * 100;
                  return (
                    <div key={w.week} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
                      <span style={{ fontSize: 11, color: "#666", fontWeight: 600 }}>{w.count}</span>
                      <div style={{ width: "100%", borderRadius: "4px 4px 0 0", background: `linear-gradient(180deg, ${COLORS.purple}, ${COLORS.violet})`, height: `${Math.max(pct, 4)}%`, minHeight: 4, transition: "height 0.3s" }}
                        title={`${w.label}: ${w.count} interactions`} />
                      <span style={{ fontSize: 10, color: "#999" }}>{w.label.replace("Week ", "W")}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* ── Peak Hours ── */}
          {dash.peak_hours.some((h) => h.count > 0) && (
            <div className="eduquill-card" style={{ marginBottom: 24 }}>
              <div className="eduquill-section-title">🕐 Student Activity by Hour</div>
              <p className="eduquill-muted" style={{ fontSize: 12, marginBottom: 8 }}>When your students are most active</p>
              <div style={{ display: "flex", alignItems: "flex-end", gap: 2, height: 80 }}>
                {dash.peak_hours.map((h) => {
                  const max = Math.max(...dash.peak_hours.map((x) => x.count), 1);
                  const pct = (h.count / max) * 100;
                  const isActive = h.count > 0;
                  return (
                    <div key={h.hour} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center" }}>
                      <div style={{
                        width: "100%", borderRadius: "3px 3px 0 0", height: `${Math.max(pct, 3)}%`, minHeight: 3,
                        background: isActive ? (pct > 60 ? COLORS.purple : pct > 30 ? COLORS.lavender : "#ddd") : "#f0f0f0",
                        transition: "height 0.3s",
                      }} title={`${h.hour}:00 — ${h.count} interactions`} />
                    </div>
                  );
                })}
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, color: "#999", marginTop: 4 }}>
                <span>12am</span><span>6am</span><span>12pm</span><span>6pm</span><span>11pm</span>
              </div>
            </div>
          )}

          {/* ── Recent Class Activity Feed ── */}
          <div className="eduquill-card" style={{ marginBottom: 24 }}>
            <div className="eduquill-section-title">📋 Recent Class Activity</div>
            {dash.recent_activity.length > 0 ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 8 }}>
                {dash.recent_activity.slice(0, 15).map((act, i) => {
                  const meta = FEATURE_META[act.feature];
                  return (
                    <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 10, padding: "8px 0", borderBottom: i < 14 ? "1px solid #f5f5f5" : "none" }}>
                      <span style={{ fontSize: 20, lineHeight: 1 }}>{meta?.emoji ?? "📌"}</span>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                          <strong style={{ fontSize: 13 }}>{act.student_name}</strong>
                          <span style={{ fontSize: 11, color: "#aaa", whiteSpace: "nowrap" }}>{act.time_ago}</span>
                        </div>
                        <div style={{ fontSize: 13, color: "#555", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {act.description}
                        </div>
                        {act.topic && <span style={{ fontSize: 11, color: COLORS.purple, background: "#f0f0ff", padding: "1px 8px", borderRadius: 10, marginTop: 2, display: "inline-block" }}>{act.topic}</span>}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="eduquill-muted" style={{ marginTop: 8 }}>No class activity recorded yet.</p>
            )}
          </div>

          {/* ── Languages ── */}
          {dash.class_languages.length > 0 && (
            <div className="eduquill-card" style={{ marginBottom: 24 }}>
              <div className="eduquill-section-title">🌐 Translation Languages Used</div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
                {dash.class_languages.map((l) => (
                  <span key={l.language} style={{ padding: "4px 12px", borderRadius: 20, fontSize: 13, background: "#e8f5e9", color: "#2e7d32", fontWeight: 500 }}>
                    {l.language} ({l.count})
                  </span>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* ── STUDENTS TAB ── */}
      {dash && activeTab === "students" && (
        <>
          {/* ── At-risk students alert ── */}
          {dash.students.filter((s) => s.risk_level === "high").length > 0 && (
            <div className="eduquill-card" style={{ marginBottom: 20, borderLeft: "4px solid #dc3545", background: "#fff8f8" }}>
              <div className="eduquill-section-title" style={{ color: "#dc3545" }}>
                🔴 Students Needing Attention ({dash.students.filter((s) => s.risk_level === "high").length})
              </div>
              <p style={{ fontSize: 13, color: "#666", margin: "4px 0 10px" }}>
                These students show signs of disengagement — low activity, few interactions, or long absence.
              </p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {dash.students.filter((s) => s.risk_level === "high").map((s) => (
                  <span key={s.id} style={{ padding: "4px 12px", borderRadius: 20, fontSize: 13, background: "#ffe0e0", color: "#c0392b", cursor: "pointer" }}
                    onClick={() => { setExpandedStudent(s.id); }}>
                    {s.name} — {s.last_active}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* ── Inactive students ── */}
          {dash.inactive_students.length > 0 && (
            <div className="eduquill-card" style={{ marginBottom: 20, borderLeft: "4px solid #aaa", background: "#fafafa" }}>
              <div className="eduquill-section-title" style={{ color: "#888" }}>
                👻 Never Active ({dash.inactive_students.length})
              </div>
              <p style={{ fontSize: 13, color: "#999", margin: "4px 0 8px" }}>
                These students have registered but never used the platform.
              </p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {dash.inactive_students.map((s) => (
                  <span key={s.id} style={{ padding: "4px 12px", borderRadius: 20, fontSize: 13, background: "#f0f0f0", color: "#888" }}>
                    {s.name} ({s.email})
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* ── Student cards ── */}
          <div className="eduquill-card">
            <div className="eduquill-section-title">
              🎓 All Students ({dash.students.length} active)
            </div>

            {dash.students.length === 0 && (
              <p className="eduquill-muted" style={{ marginTop: 8 }}>
                No student activity recorded yet.
              </p>
            )}

            <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 10 }}>
              {dash.students.map((s) => {
                const expanded = expandedStudent === s.id;
                const risk = RISK_STYLES[s.risk_level];
                return (
                  <div key={s.id} style={{
                    border: "1px solid #e8e8e8", borderRadius: 10, padding: "14px 18px",
                    cursor: "pointer", background: expanded ? "#f9f9ff" : "#fff",
                    borderLeft: `4px solid ${risk.text}`, transition: "all 0.2s",
                  }} onClick={() => setExpandedStudent(expanded ? null : s.id)}>
                    {/* Header row */}
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <strong style={{ fontSize: 15 }}>{s.name}</strong>
                        <span style={{ color: "#888", fontSize: 13 }}>@{s.username}</span>
                        <span style={{
                          padding: "2px 10px", borderRadius: 12, fontSize: 11, fontWeight: 600,
                          background: risk.bg, color: risk.text,
                        }}>
                          {risk.dot} {risk.label}
                        </span>
                      </div>
                      <div style={{ display: "flex", gap: 14, fontSize: 13, alignItems: "center" }}>
                        <span title="Engagement score"><EngagementGauge score={s.engagement_score} /></span>
                        <div style={{ textAlign: "right" }}>
                          <div>💬 {s.total_interactions} interactions</div>
                          <div style={{ fontSize: 11, color: "#aaa" }}>📅 {s.days_active}d active · Last: {s.last_active}</div>
                        </div>
                      </div>
                    </div>

                    {/* Expanded detail */}
                    {expanded && (
                      <div style={{ marginTop: 14, fontSize: 13, borderTop: "1px solid #eee", paddingTop: 14 }}>
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                          {/* Features */}
                          <div>
                            <strong>Feature Usage:</strong>
                            <div style={{ marginTop: 6 }}>
                              {Object.entries(s.features_used).sort(([, a], [, b]) => b - a).map(([feat, count]) => {
                                const fm = FEATURE_META[feat];
                                return (
                                  <div key={feat} style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
                                    <span>{fm?.emoji ?? "📌"}</span>
                                    <span style={{ width: 80 }}>{fm?.label ?? feat}</span>
                                    <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 3, height: 12 }}>
                                      <div style={{
                                        width: `${Math.max((count / s.total_interactions) * 100, 4)}%`,
                                        background: fm?.color ?? "#999", borderRadius: 3, height: "100%",
                                      }} />
                                    </div>
                                    <span style={{ fontWeight: 600, minWidth: 24, textAlign: "right" }}>{count}</span>
                                  </div>
                                );
                              })}
                            </div>
                          </div>

                          {/* Top topics */}
                          <div>
                            <strong>Top Topics:</strong>
                            {s.top_topics.length > 0 ? (
                              <div style={{ marginTop: 6 }}>
                                {s.top_topics.map((t, i) => (
                                  <div key={t.topic} style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
                                    <span style={{ width: 100, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={t.topic}>{t.topic}</span>
                                    <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 3, height: 12 }}>
                                      <div style={{
                                        width: `${Math.max((t.count / (s.top_topics[0]?.count || 1)) * 100, 8)}%`,
                                        background: BAR_COLORS[i % BAR_COLORS.length], borderRadius: 3, height: "100%",
                                      }} />
                                    </div>
                                    <span style={{ fontWeight: 600, minWidth: 20, textAlign: "right" }}>{t.count}</span>
                                  </div>
                                ))}
                              </div>
                            ) : <p style={{ color: "#999", marginTop: 4 }}>No topics yet</p>}
                          </div>
                        </div>

                        {/* Extra details row */}
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 16, marginTop: 12 }}>
                          {s.study_plans_generated > 0 && (
                            <div>
                              <strong>Study Plans:</strong> {s.study_plans_generated} created
                              {s.study_plan_adherence != null && (
                                <span style={{ color: s.study_plan_adherence >= 70 ? "#28a745" : s.study_plan_adherence >= 40 ? "#e67e22" : "#dc3545", marginLeft: 6, fontWeight: 600 }}>
                                  ({s.study_plan_adherence}% adherence)
                                </span>
                              )}
                            </div>
                          )}
                          {s.doc_uploads > 0 && <div><strong>Documents:</strong> {s.doc_uploads} uploaded</div>}
                          {s.translations > 0 && <div><strong>Translations:</strong> {s.translations}</div>}
                          {s.languages_used.length > 0 && <div><strong>Languages:</strong> {s.languages_used.join(", ")}</div>}
                        </div>

                        {/* Exams & subjects */}
                        {(s.exams.length > 0 || s.study_subjects.length > 0) && (
                          <div style={{ marginTop: 10 }}>
                            {s.study_subjects.length > 0 && (
                              <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginBottom: 4 }}>
                                <strong style={{ marginRight: 6 }}>Subjects:</strong>
                                {s.study_subjects.map((subj) => (
                                  <span key={subj} style={{ padding: "2px 8px", borderRadius: 10, fontSize: 11, background: "#f0f0ff", color: COLORS.purple }}>{subj}</span>
                                ))}
                              </div>
                            )}
                            {s.exams.length > 0 && (
                              <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                                <strong style={{ marginRight: 6 }}>Exams:</strong>
                                {s.exams.map((ex) => (
                                  <span key={ex} style={{ padding: "2px 8px", borderRadius: 10, fontSize: 11, background: "#fff0f0", color: "#dc3545" }}>🗓 {ex}</span>
                                ))}
                              </div>
                            )}
                          </div>
                        )}

                        {/* Recent queries */}
                        {s.recent_queries.length > 0 && (
                          <div style={{ marginTop: 10 }}>
                            <strong>Recent Questions:</strong>
                            <ul style={{ margin: "4px 0 0 16px", color: "#555" }}>
                              {s.recent_queries.slice(0, 5).map((q, i) => (
                                <li key={i}>
                                  &ldquo;{q.query.length > 80 ? q.query.slice(0, 80) + "…" : q.query}&rdquo;
                                  {q.topic && <span style={{ color: "#aaa", marginLeft: 6 }}>— {q.topic}</span>}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </>
      )}

      {/* ── INSIGHTS TAB ── */}
      {dash && activeTab === "insights" && (
        <>
          {recsLoading && (
            <div className="eduquill-card" style={{ textAlign: "center", padding: 40 }}>
              <div style={{ fontSize: 32, marginBottom: 8 }}>🤖</div>
              Generating AI-powered teaching recommendations…
              <div style={{ fontSize: 12, color: "#aaa", marginTop: 4 }}>Analyzing class data for {days}-day period</div>
            </div>
          )}

          {recs && (
            <>
              <div style={{ marginBottom: 16 }}>
                <p className="eduquill-muted" style={{ fontSize: 13 }}>
                  💡 Based on {recs.based_on.total_interactions} interactions from {recs.based_on.active_students}/{recs.based_on.total_students} students over {recs.based_on.period_days} days
                </p>
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {recs.insights.map((ins, i) => (
                  <div key={i} className="eduquill-card" style={{ borderLeft: `4px solid ${PRIORITY_COLORS[ins.priority] || "#888"}`, padding: "16px 20px" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                      <div style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                        <span style={{ fontSize: 24 }}>{ins.emoji}</span>
                        <div>
                          <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 4 }}>{ins.title}</div>
                          <div style={{ fontSize: 13, color: "#555", lineHeight: 1.5 }}>{ins.description}</div>
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: 6, alignItems: "center", flexShrink: 0, marginLeft: 12 }}>
                        <span style={{
                          padding: "2px 10px", borderRadius: 12, fontSize: 11, fontWeight: 600,
                          background: ins.priority === "high" ? "#ffe0e0" : ins.priority === "medium" ? "#fff3cd" : "#e8f5e9",
                          color: PRIORITY_COLORS[ins.priority],
                        }}>
                          {ins.priority.toUpperCase()}
                        </span>
                        <span style={{
                          padding: "2px 10px", borderRadius: 12, fontSize: 11,
                          background: "#f0f0ff", color: COLORS.purple,
                        }}>
                          {ins.category}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {recs.generated_at && (
                <p style={{ fontSize: 11, color: "#bbb", marginTop: 12, textAlign: "right" }}>
                  Generated at {new Date(recs.generated_at).toLocaleTimeString()}
                </p>
              )}
            </>
          )}

          {!recsLoading && !recs && (
            <div className="eduquill-card" style={{ textAlign: "center", padding: 40, color: "#888" }}>
              <div style={{ fontSize: 32, marginBottom: 8 }}>💡</div>
              Click this tab to generate AI-powered teaching insights.
            </div>
          )}
        </>
      )}
    </TemplateShell>
  );
}
