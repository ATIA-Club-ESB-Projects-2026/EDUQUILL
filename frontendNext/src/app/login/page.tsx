"use client";

import Notice from "@/components/eduquill/Notice";
import TemplateShell from "@/components/eduquill/TemplateShell";

export default function LoginPage() {
  return (
    <TemplateShell title="Login">
      <div className="eduquill-card">
        <div className="eduquill-section-title">Sign in</div>
        <div className="eduquill-grid two">
          <div>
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
          <div>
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
        </div>
        <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
          <button className="btn btn-primary" disabled>
            Login
          </button>
          <button className="btn btn-outline-secondary" disabled>
            Register
          </button>
        </div>
        <div style={{ marginTop: "16px" }}>
          <Notice
            title="Authentication not wired"
            body="The FastAPI auth routes are currently stubs. Implement /api/v1/auth before enabling login."
            variant="warning"
          />
        </div>
      </div>
    </TemplateShell>
  );
}
