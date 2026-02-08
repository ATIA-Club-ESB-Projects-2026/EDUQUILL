import AppShell from "@/components/eduquill/AppShell";
import PageHeader from "@/components/eduquill/PageHeader";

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
    <AppShell>
      <PageHeader title={title} subtitle={subtitle} />
      <div className="eduquill-card">
        <div className="eduquill-section-title">Status</div>
        <div className="eduquill-muted">{body}</div>
      </div>
    </AppShell>
  );
}
