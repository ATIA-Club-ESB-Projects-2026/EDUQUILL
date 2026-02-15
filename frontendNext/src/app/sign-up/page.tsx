"use client";

import { useState, FormEvent, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/authContext";

/* ── inline keyframes ──────────────────────────────────── */
const STYLES = `
@keyframes authFadeIn {
  from { opacity: 0; transform: translateY(28px) scale(0.97); }
  to   { opacity: 1; transform: translateY(0)   scale(1);    }
}
@keyframes authFloat {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50%      { transform: translateY(-18px) rotate(6deg); }
}
@keyframes authFloat2 {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50%      { transform: translateY(-14px) rotate(-5deg); }
}
@keyframes authPulse {
  0%, 100% { opacity: .45; transform: scale(1); }
  50%      { opacity: .7;  transform: scale(1.08); }
}
@keyframes authGradient {
  0%   { background-position: 0% 50%;   }
  50%  { background-position: 100% 50%; }
  100% { background-position: 0% 50%;   }
}
@keyframes authSpin {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}
@keyframes strengthPulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.6; }
}
`;

function passwordStrength(pw: string): { score: number; label: string; color: string } {
  let s = 0;
  if (pw.length >= 6) s++;
  if (pw.length >= 10) s++;
  if (/[A-Z]/.test(pw)) s++;
  if (/[0-9]/.test(pw)) s++;
  if (/[^A-Za-z0-9]/.test(pw)) s++;
  if (s <= 1) return { score: s, label: "Weak", color: "#ef4444" };
  if (s <= 2) return { score: s, label: "Fair", color: "#f59e0b" };
  if (s <= 3) return { score: s, label: "Good", color: "#3b82f6" };
  return { score: s, label: "Strong", color: "#22c55e" };
}

export default function SignUpPage() {
  const { register, user } = useAuth();
  const router = useRouter();

  const [form, setForm] = useState({
    email: "",
    username: "",
    full_name: "",
    password: "",
    confirmPassword: "",
    role: "student" as "student" | "teacher",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [step, setStep] = useState(1); // 1 = role, 2 = details

  useEffect(() => { setMounted(true); }, []);

  if (user) {
    router.push(user.role === "teacher" ? "/teacher-dashboard" : "/dashboard");
    return null;
  }

  function update(field: string, value: string) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirmPassword) { setError("Passwords do not match"); return; }
    if (form.password.length < 6) { setError("Password must be at least 6 characters"); return; }
    setLoading(true);
    try {
      await register({ email: form.email, username: form.username, password: form.password, full_name: form.full_name, role: form.role });
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  }

  const pw = passwordStrength(form.password);

  const inputStyle: React.CSSProperties = {
    width: "100%", padding: "14px 16px 14px 48px",
    background: "rgba(255,255,255,0.06)", border: "1px solid rgba(255,255,255,0.12)",
    borderRadius: 14, color: "#fff", fontSize: 15, outline: "none",
    transition: "border-color 0.3s, box-shadow 0.3s, background 0.3s",
    boxSizing: "border-box" as const,
  };
  const labelStyle: React.CSSProperties = {
    display: "block", color: "rgba(255,255,255,0.7)", fontSize: 13, fontWeight: 600,
    marginBottom: 8, textTransform: "uppercase" as const, letterSpacing: "0.5px",
  };

  function focusInput(e: React.FocusEvent<HTMLInputElement>) {
    e.currentTarget.style.borderColor = "rgba(26,107,99,0.6)";
    e.currentTarget.style.boxShadow = "0 0 0 4px rgba(26,107,99,0.15)";
    e.currentTarget.style.background = "rgba(255,255,255,0.09)";
  }
  function blurInput(e: React.FocusEvent<HTMLInputElement>) {
    e.currentTarget.style.borderColor = "rgba(255,255,255,0.12)";
    e.currentTarget.style.boxShadow = "none";
    e.currentTarget.style.background = "rgba(255,255,255,0.06)";
  }

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: STYLES }} />

      {/* ── full-page background ─────────────────────── */}
      <div
        style={{
          minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center",
          background: "linear-gradient(135deg, #0f172a 0%, #1e3a5f 40%, #1a6b63 70%, #134e48 100%)",
          backgroundSize: "300% 300%", animation: "authGradient 12s ease infinite",
          position: "relative", overflow: "hidden", padding: 20,
          fontFamily: "'Inter','Segoe UI',system-ui,sans-serif",
        }}
      >
        {/* floating blobs */}
        <div style={{ position: "absolute", top: "10%", left: "8%", width: 220, height: 220, borderRadius: "50%", background: "rgba(26,107,99,0.2)", filter: "blur(60px)", animation: "authFloat 8s ease-in-out infinite", pointerEvents: "none" }} />
        <div style={{ position: "absolute", bottom: "15%", right: "10%", width: 280, height: 280, borderRadius: "50%", background: "rgba(230,126,34,0.12)", filter: "blur(70px)", animation: "authFloat2 10s ease-in-out infinite", pointerEvents: "none" }} />
        <div style={{ position: "absolute", top: "55%", left: "60%", width: 140, height: 140, borderRadius: "50%", background: "rgba(59,130,246,0.12)", filter: "blur(50px)", animation: "authPulse 6s ease-in-out infinite", pointerEvents: "none" }} />
        <div style={{ position: "absolute", top: "20%", right: "25%", width: 100, height: 100, borderRadius: "30%", background: "rgba(168,85,247,0.1)", filter: "blur(40px)", animation: "authFloat 12s ease-in-out infinite", animationDelay: "2s", pointerEvents: "none" }} />

        {/* geometric particles */}
        {[...Array(6)].map((_, i) => (
          <div key={i} style={{
            position: "absolute", width: 8 + i * 4, height: 8 + i * 4,
            borderRadius: i % 2 === 0 ? "50%" : "4px",
            border: "1px solid rgba(255,255,255,0.08)", background: "rgba(255,255,255,0.03)",
            top: `${15 + i * 13}%`, left: `${5 + i * 16}%`,
            animation: `authFloat ${6 + i * 2}s ease-in-out infinite`, animationDelay: `${i * 0.8}s`,
            pointerEvents: "none",
          }} />
        ))}

        {/* ── glass card ─────────────────────────────── */}
        <div
          style={{
            width: "100%", maxWidth: 480,
            background: "rgba(255,255,255,0.06)", backdropFilter: "blur(24px)", WebkitBackdropFilter: "blur(24px)",
            border: "1px solid rgba(255,255,255,0.12)", borderRadius: 24,
            padding: "44px 40px 36px",
            boxShadow: "0 25px 60px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.1)",
            opacity: mounted ? 1 : 0,
            transform: mounted ? "translateY(0) scale(1)" : "translateY(28px) scale(0.97)",
            transition: "opacity 0.7s cubic-bezier(.16,1,.3,1), transform 0.7s cubic-bezier(.16,1,.3,1)",
            position: "relative", zIndex: 2,
          }}
        >
          {/* brand */}
          <div style={{ textAlign: "center", marginBottom: 28 }}>
            <div style={{
              width: 64, height: 64, margin: "0 auto 16px", borderRadius: 18,
              background: "linear-gradient(135deg, #e67e22 0%, #1a6b63 100%)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 30, boxShadow: "0 8px 24px rgba(230,126,34,0.3)",
            }}>✨</div>
            <h1 style={{ fontSize: 28, fontWeight: 700, color: "#fff", margin: 0, letterSpacing: "-0.5px" }}>
              Join EduQuill
            </h1>
            <p style={{ color: "rgba(255,255,255,0.55)", fontSize: 15, marginTop: 8 }}>
              Start your personalized learning adventure
            </p>
          </div>

          {/* ── step indicator ────────────────────────── */}
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 28 }}>
            <div style={{
              flex: 1, height: 4, borderRadius: 4,
              background: "linear-gradient(90deg, #1a6b63, #228b7e)",
              transition: "all 0.4s ease",
            }} />
            <div style={{
              flex: 1, height: 4, borderRadius: 4,
              background: step >= 2 ? "linear-gradient(90deg, #1a6b63, #228b7e)" : "rgba(255,255,255,0.1)",
              transition: "all 0.4s ease",
            }} />
          </div>

          {/* error */}
          {error && (
            <div style={{
              background: "rgba(239,68,68,0.12)", border: "1px solid rgba(239,68,68,0.3)",
              borderRadius: 12, padding: "12px 16px", marginBottom: 20,
              color: "#fca5a5", fontSize: 14, display: "flex", alignItems: "center", gap: 8,
              animation: "authFadeIn 0.35s ease",
            }}>
              <span style={{ fontSize: 18 }}>⚠️</span>{error}
            </div>
          )}

          {/* ── STEP 1 — Role picker ─────────────────── */}
          {step === 1 && (
            <div style={{ animation: "authFadeIn 0.5s ease" }}>
              <p style={{ color: "rgba(255,255,255,0.6)", fontSize: 14, textAlign: "center", marginBottom: 20 }}>
                Choose how you want to use EduQuill
              </p>

              <div style={{ display: "flex", gap: 16 }}>
                {(["student", "teacher"] as const).map((role) => {
                  const selected = form.role === role;
                  return (
                    <button
                      key={role}
                      type="button"
                      onClick={() => update("role", role)}
                      style={{
                        flex: 1, padding: "28px 16px", borderRadius: 18,
                        background: selected ? "rgba(26,107,99,0.2)" : "rgba(255,255,255,0.04)",
                        border: `2px solid ${selected ? "rgba(26,107,99,0.6)" : "rgba(255,255,255,0.1)"}`,
                        cursor: "pointer", transition: "all 0.3s ease",
                        transform: selected ? "scale(1.03)" : "scale(1)",
                        boxShadow: selected ? "0 8px 24px rgba(26,107,99,0.2)" : "none",
                        display: "flex", flexDirection: "column" as const,
                        alignItems: "center", gap: 12,
                      }}
                      onMouseEnter={(e) => { if (!selected) { e.currentTarget.style.background = "rgba(255,255,255,0.08)"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.2)"; } }}
                      onMouseLeave={(e) => { if (!selected) { e.currentTarget.style.background = "rgba(255,255,255,0.04)"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.1)"; } }}
                    >
                      <span style={{ fontSize: 40, lineHeight: 1 }}>
                        {role === "student" ? "🎓" : "👩‍🏫"}
                      </span>
                      <span style={{ color: "#fff", fontSize: 16, fontWeight: 600, textTransform: "capitalize" as const }}>
                        {role}
                      </span>
                      <span style={{ color: "rgba(255,255,255,0.45)", fontSize: 12, lineHeight: 1.4 }}>
                        {role === "student"
                          ? "Learn with AI tutoring, quizzes & study plans"
                          : "Monitor student progress & get insights"}
                      </span>
                    </button>
                  );
                })}
              </div>

              <button
                type="button"
                onClick={() => setStep(2)}
                style={{
                  width: "100%", padding: "15px 24px", marginTop: 24,
                  background: "linear-gradient(135deg, #1a6b63 0%, #228b7e 100%)",
                  border: "none", borderRadius: 14, color: "#fff", fontSize: 16, fontWeight: 600,
                  cursor: "pointer", transition: "transform 0.2s, box-shadow 0.3s",
                  boxShadow: "0 4px 16px rgba(26,107,99,0.3)",
                  display: "flex", alignItems: "center", justifyContent: "center", gap: 10,
                }}
                onMouseEnter={(e) => { e.currentTarget.style.transform = "translateY(-2px)"; e.currentTarget.style.boxShadow = "0 8px 24px rgba(26,107,99,0.4)"; }}
                onMouseLeave={(e) => { e.currentTarget.style.transform = "translateY(0)"; e.currentTarget.style.boxShadow = "0 4px 16px rgba(26,107,99,0.3)"; }}
              >
                Continue as {form.role === "student" ? "🎓 Student" : "👩‍🏫 Teacher"} <span style={{ fontSize: 18 }}>→</span>
              </button>
            </div>
          )}

          {/* ── STEP 2 — Details form ────────────────── */}
          {step === 2 && (
            <form onSubmit={handleSubmit} style={{ animation: "authFadeIn 0.5s ease" }}>
              {/* back to role */}
              <button type="button" onClick={() => setStep(1)}
                style={{
                  background: "none", border: "none", color: "rgba(255,255,255,0.5)",
                  fontSize: 13, cursor: "pointer", padding: 0, marginBottom: 16,
                  display: "flex", alignItems: "center", gap: 6, transition: "color 0.2s",
                }}
                onMouseEnter={(e) => (e.currentTarget.style.color = "rgba(255,255,255,0.8)")}
                onMouseLeave={(e) => (e.currentTarget.style.color = "rgba(255,255,255,0.5)")}
              >← Change role ({form.role === "student" ? "🎓" : "👩‍🏫"} {form.role})</button>

              {/* full name */}
              <div style={{ marginBottom: 16 }}>
                <label htmlFor="full_name" style={labelStyle}>Full Name</label>
                <div style={{ position: "relative" }}>
                  <span style={{ position: "absolute", left: 16, top: "50%", transform: "translateY(-50%)", fontSize: 18, opacity: 0.5 }}>👤</span>
                  <input id="full_name" type="text" placeholder="John Doe" value={form.full_name}
                    onChange={(e) => update("full_name", e.target.value)} required
                    style={inputStyle} onFocus={focusInput} onBlur={blurInput} />
                </div>
              </div>

              {/* username */}
              <div style={{ marginBottom: 16 }}>
                <label htmlFor="username" style={labelStyle}>Username</label>
                <div style={{ position: "relative" }}>
                  <span style={{ position: "absolute", left: 16, top: "50%", transform: "translateY(-50%)", fontSize: 18, opacity: 0.5 }}>@</span>
                  <input id="username" type="text" placeholder="johndoe" value={form.username}
                    onChange={(e) => update("username", e.target.value)} required
                    style={inputStyle} onFocus={focusInput} onBlur={blurInput} />
                </div>
              </div>

              {/* email */}
              <div style={{ marginBottom: 16 }}>
                <label htmlFor="email" style={labelStyle}>Email Address</label>
                <div style={{ position: "relative" }}>
                  <span style={{ position: "absolute", left: 16, top: "50%", transform: "translateY(-50%)", fontSize: 18, opacity: 0.5 }}>✉️</span>
                  <input id="email" type="email" placeholder="you@example.com" value={form.email}
                    onChange={(e) => update("email", e.target.value)} required
                    style={inputStyle} onFocus={focusInput} onBlur={blurInput} />
                </div>
              </div>

              {/* password */}
              <div style={{ marginBottom: 6 }}>
                <label htmlFor="password" style={labelStyle}>Password</label>
                <div style={{ position: "relative" }}>
                  <span style={{ position: "absolute", left: 16, top: "50%", transform: "translateY(-50%)", fontSize: 18, opacity: 0.5 }}>🔒</span>
                  <input id="password" type={showPassword ? "text" : "password"} placeholder="min 6 characters" value={form.password}
                    onChange={(e) => update("password", e.target.value)} required
                    style={{ ...inputStyle, paddingRight: 52 }} onFocus={focusInput} onBlur={blurInput} />
                  <button type="button" onClick={() => setShowPassword(!showPassword)} tabIndex={-1}
                    style={{ position: "absolute", right: 14, top: "50%", transform: "translateY(-50%)", background: "none", border: "none", color: "rgba(255,255,255,0.4)", cursor: "pointer", fontSize: 18, padding: 4, transition: "color 0.2s" }}
                    onMouseEnter={(e) => (e.currentTarget.style.color = "rgba(255,255,255,0.8)")}
                    onMouseLeave={(e) => (e.currentTarget.style.color = "rgba(255,255,255,0.4)")}
                  >{showPassword ? "🙈" : "👁️"}</button>
                </div>
              </div>

              {/* password strength bar */}
              {form.password.length > 0 && (
                <div style={{ marginBottom: 16, animation: "authFadeIn 0.3s ease" }}>
                  <div style={{ display: "flex", gap: 4, marginBottom: 6 }}>
                    {[1, 2, 3, 4, 5].map((level) => (
                      <div key={level} style={{
                        flex: 1, height: 4, borderRadius: 4,
                        background: pw.score >= level ? pw.color : "rgba(255,255,255,0.1)",
                        transition: "background 0.3s ease",
                      }} />
                    ))}
                  </div>
                  <span style={{ fontSize: 12, color: pw.color, fontWeight: 600, transition: "color 0.3s" }}>
                    {pw.label}
                  </span>
                </div>
              )}

              {/* confirm password */}
              <div style={{ marginBottom: 24 }}>
                <label htmlFor="confirmPassword" style={labelStyle}>Confirm Password</label>
                <div style={{ position: "relative" }}>
                  <span style={{ position: "absolute", left: 16, top: "50%", transform: "translateY(-50%)", fontSize: 18, opacity: 0.5 }}>🔑</span>
                  <input id="confirmPassword" type="password" placeholder="Repeat your password" value={form.confirmPassword}
                    onChange={(e) => update("confirmPassword", e.target.value)} required
                    style={{
                      ...inputStyle,
                      borderColor: form.confirmPassword.length > 0
                        ? (form.password === form.confirmPassword ? "rgba(34,197,94,0.5)" : "rgba(239,68,68,0.5)")
                        : "rgba(255,255,255,0.12)",
                    }}
                    onFocus={focusInput} onBlur={blurInput} />
                  {form.confirmPassword.length > 0 && (
                    <span style={{
                      position: "absolute", right: 16, top: "50%", transform: "translateY(-50%)",
                      fontSize: 16, transition: "opacity 0.3s",
                    }}>
                      {form.password === form.confirmPassword ? "✅" : "❌"}
                    </span>
                  )}
                </div>
              </div>

              {/* submit */}
              <button type="submit" disabled={loading}
                style={{
                  width: "100%", padding: "15px 24px",
                  background: loading ? "rgba(26,107,99,0.4)" : "linear-gradient(135deg, #1a6b63 0%, #228b7e 100%)",
                  border: "none", borderRadius: 14, color: "#fff", fontSize: 16, fontWeight: 600,
                  cursor: loading ? "not-allowed" : "pointer",
                  transition: "transform 0.2s, box-shadow 0.3s",
                  boxShadow: "0 4px 16px rgba(26,107,99,0.3)",
                  display: "flex", alignItems: "center", justifyContent: "center", gap: 10,
                }}
                onMouseEnter={(e) => { if (!loading) { e.currentTarget.style.transform = "translateY(-2px)"; e.currentTarget.style.boxShadow = "0 8px 24px rgba(26,107,99,0.4)"; } }}
                onMouseLeave={(e) => { e.currentTarget.style.transform = "translateY(0)"; e.currentTarget.style.boxShadow = "0 4px 16px rgba(26,107,99,0.3)"; }}
              >
                {loading ? (
                  <><span style={{ width: 20, height: 20, border: "2px solid rgba(255,255,255,0.3)", borderTopColor: "#fff", borderRadius: "50%", display: "inline-block", animation: "authSpin 0.8s linear infinite" }} />Creating account…</>
                ) : (
                  <>Create Account 🚀</>
                )}
              </button>
            </form>
          )}

          {/* divider */}
          <div style={{ display: "flex", alignItems: "center", gap: 16, margin: "24px 0" }}>
            <div style={{ flex: 1, height: 1, background: "rgba(255,255,255,0.1)" }} />
            <span style={{ color: "rgba(255,255,255,0.35)", fontSize: 13 }}>Already have an account?</span>
            <div style={{ flex: 1, height: 1, background: "rgba(255,255,255,0.1)" }} />
          </div>

          {/* login link */}
          <Link href="/login"
            style={{
              display: "block", width: "100%", padding: "14px 24px",
              background: "rgba(255,255,255,0.06)", border: "1px solid rgba(255,255,255,0.15)",
              borderRadius: 14, color: "#fff", fontSize: 15, fontWeight: 500,
              textAlign: "center", textDecoration: "none",
              transition: "background 0.3s, border-color 0.3s, transform 0.2s",
              boxSizing: "border-box",
            }}
            onMouseEnter={(e) => { e.currentTarget.style.background = "rgba(255,255,255,0.1)"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.25)"; e.currentTarget.style.transform = "translateY(-1px)"; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = "rgba(255,255,255,0.06)"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.15)"; e.currentTarget.style.transform = "translateY(0)"; }}
          >
            Sign in to your account →
          </Link>

          {/* back link */}
          <div style={{ textAlign: "center", marginTop: 16 }}>
            <Link href="/"
              style={{ color: "rgba(255,255,255,0.4)", fontSize: 13, textDecoration: "none", transition: "color 0.2s" }}
              onMouseEnter={(e) => (e.currentTarget.style.color = "rgba(255,255,255,0.7)")}
              onMouseLeave={(e) => (e.currentTarget.style.color = "rgba(255,255,255,0.4)")}
            >← Back to home</Link>
          </div>
        </div>
      </div>
    </>
  );
}
