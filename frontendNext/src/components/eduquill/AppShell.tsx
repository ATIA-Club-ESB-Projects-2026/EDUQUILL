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

  return (
    <div className="eduquill-shell">
      <aside className="eduquill-sidebar">
        <div className="eduquill-brand">EduQuill</div>
        <p className="eduquill-muted">
          AI learning assistant with RAG chat, documents, and voice workflows.
        </p>
        <ul className="eduquill-nav">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href;
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={isActive ? "active" : ""}
                >
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </aside>
      <div className="eduquill-main">
        <div className="eduquill-topbar">
          <div>
            <strong>EduQuill Workspace</strong>
            <div className="eduquill-muted" style={{ fontSize: "0.9rem" }}>
              Streamlit migration to Next.js
            </div>
          </div>
          <div className="eduquill-pill">Backend: FastAPI</div>
        </div>
        <main className="eduquill-content">{children}</main>
      </div>
    </div>
  );
}
