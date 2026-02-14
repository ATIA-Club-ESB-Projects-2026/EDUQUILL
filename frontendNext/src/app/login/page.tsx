"use client";

import Notice from "@/components/eduquill/Notice";
import TemplateShell from "@/components/eduquill/TemplateShell";

export default function LoginPage() {
  return (
    <TemplateShell title="Login">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">🔐 Sign In</h1>
          <p className="eduquill-muted">
            Access your EduQuill Lite account for personalized learning.
          </p>
        </div>
      </div>

      <div className="eduquill-card" style={{ maxWidth: "480px" }}>
        <div className="eduquill-section-title">Login</div>
        <div style={{ marginTop: "12px" }}>
          <label className="eduquill-form-label" htmlFor="email">
            Email
          </label>
          <input
            id="email"
            className="eduquill-form-control"
            type="email"
            placeholder="you@example.com"
            disabled
          />
        </div>
        <div style={{ marginTop: "12px" }}>
          <label className="eduquill-form-label" htmlFor="password">
            Password
          </label>
          <input
            id="password"
            className="eduquill-form-control"
            type="password"
            placeholder="********"
            disabled
          />
        </div>
        <div className="eduquill-action-row" style={{ marginTop: "16px" }}>
          <button className="btn btn-primary" disabled>
            Login
          </button>
          <button className="btn btn-outline-secondary" disabled>
            Register
          </button>
        </div>
        <div style={{ marginTop: "16px" }}>
          <Notice
            title="Authentication Coming Soon"
            body="User authentication and profiles are planned for a future release. The FastAPI auth routes are currently scaffolded but not implemented."
            variant="info"
          />
        </div>
      </div>
    </TemplateShell>
  );
}
