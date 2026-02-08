export default function LoadingState({ label }: { label?: string }) {
  return (
    <div className="eduquill-empty">
      <strong>Loading</strong>
      <div className="eduquill-muted">{label || "Please wait"}</div>
    </div>
  );
}
