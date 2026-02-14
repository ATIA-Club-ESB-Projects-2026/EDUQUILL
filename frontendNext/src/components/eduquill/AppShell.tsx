"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import type { ReactNode } from "react";

const NAV_ITEMS = [
  { href: "/", label: "Home" },
  { href: "/chat", label: "Chat" },
  { href: "/documents", label: "Documents" },
  { href: "/voice", label: "Voice" },
  { href: "/hands-free", label: "Hands-Free Usage" },
  { href: "/settings", label: "Settings" },
  { href: "/quiz", label: "Quiz Generator" },
  { href: "/assessment", label: "Assessment" },
  { href: "/study-plan", label: "Study Plan" },
  { href: "/recommendations", label: "Recommendations" },
  { href: "/login", label: "Login" },

];

export default function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const { data: backendHealthy } = useSWR("health-shell", healthCheck, {
    refreshInterval: 15000,
  });

  const isBackendHealthy = backendHealthy?.status === "healthy";

  return (
    <div className="eduquill-shell">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="eduquill-sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`eduquill-sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="eduquill-brand-section">
          <Link href="/" className="eduquill-brand">
            <span className="eduquill-brand-icon">📘</span>
            <span>
              EduQuill <span className="eduquill-brand-lite">Lite</span>
            </span>
          </Link>
          <p className="eduquill-brand-tagline">
            AI Tutoring &amp; Assessment
          </p>
        </div>

        <nav className="eduquill-sidebar-nav">
          {NAV_SECTIONS.map((section) => (
            <div key={section.label} className="eduquill-nav-section">
              <div className="eduquill-nav-section-label">{section.label}</div>
              <ul className="eduquill-nav">
                {section.items.map((item) => {
                  const isActive =
                    item.href === "/"
                      ? pathname === "/"
                      : pathname.startsWith(item.href);
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        className={isActive ? "active" : ""}
                        onClick={() => setSidebarOpen(false)}
                      >
                        <span className="eduquill-nav-icon">{item.icon}</span>
                        {item.label}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="eduquill-sidebar-footer">
          <div
            className={`eduquill-pill ${
              isBackendHealthy ? "success" : isBackendHealthy === false ? "error" : ""
            }`}
          >
            <span
              className="eduquill-status-dot"
              style={{
                background: isBackendHealthy
                  ? "#22c55e"
                  : isBackendHealthy === false
                  ? "#ef4444"
                  : "#9ca3af",
              }}
            />
            {isBackendHealthy
              ? "Backend Online"
              : isBackendHealthy === false
              ? "Backend Offline"
              : "Checking..."}
          </div>
        </div>
      </aside>

      <div className="eduquill-main">
        <div className="eduquill-topbar">
          <div className="eduquill-topbar-left">
            <button
              className="eduquill-menu-toggle"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              aria-label="Toggle sidebar"
            >
              ☰
            </button>
            <div>
              <strong>
                {NAV_SECTIONS.flatMap((s) => s.items).find(
                  (i) =>
                    i.href === "/" ? pathname === "/" : pathname.startsWith(i.href)
                )?.label || "EduQuill Lite"}
              </strong>
            </div>
          </div>
          <div className="eduquill-topbar-right">
            <div className="eduquill-pill">FastAPI Backend</div>
          </div>
        </div>
        <main className="eduquill-content">{children}</main>
      </div>
    </div>
  );
}
