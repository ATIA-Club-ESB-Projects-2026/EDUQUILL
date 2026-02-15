"use client";

import { useState, useEffect } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { useAuth } from "@/lib/authContext";
import {
  fetchRecommendations,
  RecommendationResponse,
  RecommendationCategory,
  RecommendationItem,
  LearningProfile,
} from "@/lib/apiClient";

/* ── inline keyframes ──────────────────────────────────── */
const STYLES = `
@keyframes recFadeIn {
  from { opacity: 0; transform: translateY(16px); }
  to   { opacity: 1; transform: translateY(0);    }
}
@keyframes recPulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(26,107,99,0.2); }
  50%      { box-shadow: 0 0 0 10px rgba(26,107,99,0); }
}
@keyframes shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position:  200% 0; }
}
@keyframes recFloat {
  0%, 100% { transform: translateY(0); }
  50%      { transform: translateY(-6px); }
}
`;

const TYPE_ICONS: Record<string, string> = {
  course: "🎓",
  video: "🎥",
  book: "📖",
  paper: "📄",
  tutorial: "🛠️",
  exercise: "💪",
  certification: "🏆",
};

const DIFFICULTY_COLORS: Record<string, { bg: string; text: string }> = {
  beginner: { bg: "rgba(34,197,94,0.12)", text: "#22c55e" },
  intermediate: { bg: "rgba(59,130,246,0.12)", text: "#3b82f6" },
  advanced: { bg: "rgba(239,68,68,0.12)", text: "#ef4444" },
};

function SkeletonCard() {
  return (
    <div
      style={{
        background: "var(--eduquill-surface)",
        border: "1px solid var(--eduquill-border)",
        borderRadius: 16,
        padding: 24,
        marginBottom: 20,
      }}
    >
      <div
        style={{
          height: 24,
          width: "40%",
          borderRadius: 8,
          background:
            "linear-gradient(90deg, #e8eef5 25%, #f0f4f8 50%, #e8eef5 75%)",
          backgroundSize: "200% 100%",
          animation: "shimmer 1.5s ease infinite",
          marginBottom: 16,
        }}
      />
      {[1, 2, 3].map((i) => (
        <div
          key={i}
          style={{
            height: 72,
            borderRadius: 12,
            background:
              "linear-gradient(90deg, #e8eef5 25%, #f0f4f8 50%, #e8eef5 75%)",
            backgroundSize: "200% 100%",
            animation: "shimmer 1.5s ease infinite",
            animationDelay: `${i * 0.2}s`,
            marginBottom: 10,
          }}
        />
      ))}
    </div>
  );
}

function ProfileCard({ profile }: { profile: LearningProfile }) {
  if (profile.total_interactions === 0) return null;
  return (
    <div
      style={{
        background: "linear-gradient(135deg, #1a6b63 0%, #228b7e 100%)",
        borderRadius: 16,
        padding: "24px 28px",
        marginBottom: 24,
        color: "#fff",
        animation: "recFadeIn 0.5s ease",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          marginBottom: 16,
        }}
      >
        <span style={{ fontSize: 28, animation: "recFloat 3s ease-in-out infinite" }}>
          🧠
        </span>
        <div>
          <h3 style={{ margin: 0, fontSize: 18, fontWeight: 700 }}>
            Your Learning Profile
          </h3>
          <p
            style={{
              margin: 0,
              fontSize: 13,
              opacity: 0.7,
              marginTop: 2,
            }}
          >
            Based on {profile.total_interactions} interactions over{" "}
            {profile.activity_days} active day{profile.activity_days !== 1 ? "s" : ""}
          </p>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: 12,
        }}
      >
        {profile.top_topics.length > 0 && (
          <div
            style={{
              background: "rgba(255,255,255,0.12)",
              borderRadius: 12,
              padding: "12px 16px",
            }}
          >
            <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 6 }}>
              📌 Top Topics
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {profile.top_topics.slice(0, 5).map((t) => (
                <span
                  key={t}
                  style={{
                    background: "rgba(255,255,255,0.15)",
                    borderRadius: 20,
                    padding: "3px 10px",
                    fontSize: 12,
                    fontWeight: 500,
                  }}
                >
                  {t}
                </span>
              ))}
            </div>
          </div>
        )}
        {profile.weak_areas.length > 0 && (
          <div
            style={{
              background: "rgba(255,255,255,0.12)",
              borderRadius: 12,
              padding: "12px 16px",
            }}
          >
            <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 6 }}>
              ⚡ Focus Areas
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {profile.weak_areas.map((t) => (
                <span
                  key={t}
                  style={{
                    background: "rgba(239,68,68,0.25)",
                    borderRadius: 20,
                    padding: "3px 10px",
                    fontSize: 12,
                    fontWeight: 500,
                  }}
                >
                  {t}
                </span>
              ))}
            </div>
          </div>
        )}
        {(profile.upcoming_exams?.length ?? 0) > 0 && (
          <div
            style={{
              background: "rgba(255,255,255,0.12)",
              borderRadius: 12,
              padding: "12px 16px",
            }}
          >
            <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 6 }}>
              📝 Upcoming Exams
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {profile.upcoming_exams.slice(0, 5).map((e) => (
                <span
                  key={e}
                  style={{
                    background: "rgba(251,191,36,0.25)",
                    borderRadius: 20,
                    padding: "3px 10px",
                    fontSize: 12,
                    fontWeight: 500,
                  }}
                >
                  {e}
                </span>
              ))}
            </div>
          </div>
        )}
        {(profile.document_subjects?.length ?? 0) > 0 && (
          <div
            style={{
              background: "rgba(255,255,255,0.12)",
              borderRadius: 12,
              padding: "12px 16px",
            }}
          >
            <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 6 }}>
              📄 Course Material Subjects
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {profile.document_subjects.slice(0, 6).map((s) => (
                <span
                  key={s}
                  style={{
                    background: "rgba(96,165,250,0.25)",
                    borderRadius: 20,
                    padding: "3px 10px",
                    fontSize: 12,
                    fontWeight: 500,
                  }}
                >
                  {s}
                </span>
              ))}
            </div>
          </div>
        )}
        {profile.features_used.length > 0 && (
          <div
            style={{
              background: "rgba(255,255,255,0.12)",
              borderRadius: 12,
              padding: "12px 16px",
            }}
          >
            <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 6 }}>
              🔧 Features Used
            </div>
            <div style={{ fontSize: 13 }}>
              {profile.features_used.join(", ")}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function ItemCard({
  item,
  index,
}: {
  item: RecommendationItem;
  index: number;
}) {
  const [hovered, setHovered] = useState(false);
  const diff = DIFFICULTY_COLORS[item.difficulty] || DIFFICULTY_COLORS.intermediate;

  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        background: hovered
          ? "var(--eduquill-primary-light)"
          : "var(--eduquill-surface-alt)",
        border: `1px solid ${hovered ? "var(--eduquill-primary)" : "var(--eduquill-border-light)"}`,
        borderRadius: 14,
        padding: "16px 20px",
        marginBottom: 10,
        transition: "all 0.25s ease",
        transform: hovered ? "translateY(-2px)" : "translateY(0)",
        boxShadow: hovered
          ? "0 6px 20px rgba(26,107,99,0.1)"
          : "none",
        animation: "recFadeIn 0.4s ease both",
        animationDelay: `${index * 0.08}s`,
        cursor: item.url ? "pointer" : "default",
      }}
      onClick={() => {
        if (item.url) {
          if (item.url.startsWith("/")) {
            window.location.href = item.url;
          } else {
            window.open(item.url, "_blank", "noopener");
          }
        }
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "flex-start",
          gap: 14,
        }}
      >
        {/* icon */}
        <div
          style={{
            width: 44,
            height: 44,
            borderRadius: 12,
            background: "var(--eduquill-primary-light)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 22,
            flexShrink: 0,
          }}
        >
          {TYPE_ICONS[item.type] || "📚"}
        </div>

        {/* content */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              flexWrap: "wrap",
              marginBottom: 4,
            }}
          >
            <strong
              style={{
                fontSize: 15,
                color: "var(--eduquill-text)",
              }}
            >
              {item.title}
            </strong>
            {item.url && (
              <span style={{ fontSize: 12, opacity: 0.4 }}>↗</span>
            )}
          </div>
          <p
            style={{
              margin: 0,
              fontSize: 13,
              color: "var(--eduquill-muted)",
              lineHeight: 1.5,
            }}
          >
            {item.description}
          </p>

          {/* reason */}
          {item.reason && (
            <p
              style={{
                margin: "6px 0 0",
                fontSize: 12,
                color: "var(--eduquill-primary)",
                fontStyle: "italic",
              }}
            >
              💡 {item.reason}
            </p>
          )}

          {/* pills */}
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 6,
              marginTop: 10,
            }}
          >
            <span
              style={{
                background: "var(--eduquill-primary-light)",
                color: "var(--eduquill-primary)",
                borderRadius: 20,
                padding: "3px 10px",
                fontSize: 11,
                fontWeight: 600,
              }}
            >
              {item.source}
            </span>
            <span
              style={{
                background: diff.bg,
                color: diff.text,
                borderRadius: 20,
                padding: "3px 10px",
                fontSize: 11,
                fontWeight: 600,
                textTransform: "capitalize",
              }}
            >
              {item.difficulty}
            </span>
            {item.estimated_time && (
              <span
                style={{
                  background: "rgba(230,126,34,0.1)",
                  color: "#e67e22",
                  borderRadius: 20,
                  padding: "3px 10px",
                  fontSize: 11,
                  fontWeight: 600,
                }}
              >
                ⏱ {item.estimated_time}
              </span>
            )}
          </div>
        </div>

        {/* relevance gauge */}
        <div
          style={{
            textAlign: "center",
            flexShrink: 0,
            minWidth: 48,
          }}
        >
          <div
            style={{
              width: 48,
              height: 48,
              borderRadius: "50%",
              background: `conic-gradient(var(--eduquill-primary) ${item.relevance * 3.6}deg, var(--eduquill-border-light) 0deg)`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <div
              style={{
                width: 38,
                height: 38,
                borderRadius: "50%",
                background: hovered
                  ? "var(--eduquill-primary-light)"
                  : "var(--eduquill-surface-alt)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 13,
                fontWeight: 700,
                color: "var(--eduquill-primary)",
                transition: "background 0.25s",
              }}
            >
              {item.relevance}
            </div>
          </div>
          <div
            style={{
              fontSize: 10,
              color: "var(--eduquill-muted)",
              marginTop: 4,
            }}
          >
            match
          </div>
        </div>
      </div>
    </div>
  );
}

export default function RecommendationsPage() {
  const { user, token } = useAuth();
  const [data, setData] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  async function load(showRefresh = false) {
    if (showRefresh) setRefreshing(true);
    else setLoading(true);
    setError("");
    try {
      const result = await fetchRecommendations(90);
      setData(result);
    } catch (err: any) {
      setError(err?.details || "Failed to load recommendations");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <TemplateShell title="Recommendations">
      <style dangerouslySetInnerHTML={{ __html: STYLES }} />

      {/* Header */}
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">🌐 Recommendations</h1>
          <p className="eduquill-muted">
            {user
              ? "AI-powered personalised resource recommendations based on your learning patterns, topics, and activity."
              : "Sign in to get personalised recommendations based on your learning activity, or explore our starter resources below."}
          </p>
        </div>
        <div>
          <button
            className="btn btn-outline-primary btn-sm"
            onClick={() => load(true)}
            disabled={refreshing || loading}
            style={{ display: "flex", alignItems: "center", gap: 6 }}
          >
            {refreshing ? (
              <>
                <span
                  style={{
                    width: 14,
                    height: 14,
                    border: "2px solid rgba(13,110,253,0.3)",
                    borderTopColor: "#0d6efd",
                    borderRadius: "50%",
                    display: "inline-block",
                    animation: "shimmer 0.8s linear infinite",
                  }}
                />
                Refreshing…
              </>
            ) : (
              <>🔄 Refresh</>
            )}
          </button>
        </div>
      </div>

      {/* Loading */}
      {loading && (
        <div>
          <SkeletonCard />
          <SkeletonCard />
        </div>
      )}

      {/* Error */}
      {error && (
        <div
          className="eduquill-card"
          style={{
            borderColor: "rgba(239,68,68,0.3)",
            background: "rgba(239,68,68,0.05)",
          }}
        >
          <p style={{ color: "#dc3545", margin: 0 }}>⚠️ {error}</p>
          <button
            className="btn btn-outline-danger btn-sm"
            style={{ marginTop: 12 }}
            onClick={() => load()}
          >
            Retry
          </button>
        </div>
      )}

      {/* Data */}
      {!loading && data && (
        <>
          {/* Learning profile */}
          <ProfileCard profile={data.learning_profile} />

          {/* Categories */}
          {data.categories.map((cat, ci) => (
            <div
              key={cat.category}
              className="eduquill-card"
              style={{
                marginBottom: 20,
                animation: "recFadeIn 0.5s ease both",
                animationDelay: `${ci * 0.12}s`,
              }}
            >
              <div
                className="eduquill-section-title"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  fontSize: 17,
                }}
              >
                <span style={{ fontSize: 22 }}>{cat.emoji}</span>
                {cat.category}
                <span
                  style={{
                    fontSize: 12,
                    color: "var(--eduquill-muted)",
                    fontWeight: 400,
                    marginLeft: "auto",
                  }}
                >
                  {cat.items.length} resource{cat.items.length !== 1 ? "s" : ""}
                </span>
              </div>

              <div style={{ marginTop: 12 }}>
                {cat.items.map((item, ii) => (
                  <ItemCard key={item.title} item={item} index={ii} />
                ))}
              </div>
            </div>
          ))}

          {/* How it works */}
          <div className="eduquill-card" style={{ marginTop: 4 }}>
            <div
              className="eduquill-section-title"
              style={{ display: "flex", alignItems: "center", gap: 8 }}
            >
              <span style={{ fontSize: 20 }}>💡</span> How Recommendations
              Work
            </div>
            <div className="eduquill-grid three" style={{ marginTop: 12 }}>
              <div
                style={{
                  background: "var(--eduquill-surface-alt)",
                  borderRadius: 12,
                  padding: 16,
                }}
              >
                <strong>📊 Activity Analysis</strong>
                <p className="eduquill-muted" style={{ fontSize: 13, marginTop: 6 }}>
                  AI analyses your chat queries, voice conversations, study
                  plans, and translations to understand what you&apos;re
                  learning.
                </p>
              </div>
              <div
                style={{
                  background: "var(--eduquill-surface-alt)",
                  borderRadius: 12,
                  padding: 16,
                }}
              >
                <strong>🎯 Smart Matching</strong>
                <p className="eduquill-muted" style={{ fontSize: 13, marginTop: 6 }}>
                  Topics you ask about frequently signal areas where you need
                  more support — recommendations focus there first.
                </p>
              </div>
              <div
                style={{
                  background: "var(--eduquill-surface-alt)",
                  borderRadius: 12,
                  padding: 16,
                }}
              >
                <strong>🌈 Diversity</strong>
                <p className="eduquill-muted" style={{ fontSize: 13, marginTop: 6 }}>
                  Recommendations span courses, videos, books, papers, and
                  hands-on projects for well-rounded learning.
                </p>
              </div>
            </div>
          </div>
        </>
      )}
    </TemplateShell>
  );
}
