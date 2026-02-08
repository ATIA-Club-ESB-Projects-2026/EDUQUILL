import type { ReactNode } from "react";

export default function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="eduquill-card" style={{ marginBottom: "18px" }}>
      <div className="eduquill-action-row" style={{ justifyContent: "space-between" }}>
        <div>
          <div className="eduquill-section-title">{title}</div>
          {subtitle ? <div className="eduquill-muted">{subtitle}</div> : null}
        </div>
        {actions ? <div>{actions}</div> : null}
      </div>
    </div>
  );
}
