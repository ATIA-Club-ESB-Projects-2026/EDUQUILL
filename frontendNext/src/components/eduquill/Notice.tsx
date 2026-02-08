export default function Notice({
  title,
  body,
  variant = "info",
}: {
  title: string;
  body: string;
  variant?: "info" | "warning" | "error" | "success";
}) {
  const background =
    variant === "success"
      ? "rgba(34, 197, 94, 0.12)"
      : variant === "warning"
      ? "rgba(245, 158, 11, 0.12)"
      : variant === "error"
      ? "rgba(239, 68, 68, 0.12)"
      : "rgba(59, 130, 246, 0.12)";

  return (
    <div
      className="eduquill-card"
      style={{ background, borderColor: "transparent" }}
    >
      <div className="eduquill-section-title">{title}</div>
      <div className="eduquill-muted">{body}</div>
    </div>
  );
}
