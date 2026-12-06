const LABELS = {
  checking: "Sprawdzanie…",
  up: "API działa",
  down: "API niedostępne",
};

export default function HealthStatus({ status }) {
  return (
    <div className={`status ${status}`} title="Stan API">
      <span className="dot" />
      <span>{LABELS[status]}</span>
    </div>
  );
}
