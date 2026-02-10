import TemplateShell from "@/components/eduquill/TemplateShell";

export default function PlaceholderPage({
  title,
  subtitle,
  body,
}: {
  title: string;
  subtitle: string;
  body: string;
}) {
  return (
    <TemplateShell title={title}>
      <div className="eduquill-card">
        <div className="eduquill-section-title">{subtitle}</div>
        <div className="eduquill-muted">{body}</div>
      </div>
    </TemplateShell>
  );
}
