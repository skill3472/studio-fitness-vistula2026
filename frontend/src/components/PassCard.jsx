import { formatIsoDay } from "../lib/date";
import { KIND_LABELS, PASS_STATUS_LABELS, passPeriod, passUsage } from "../lib/passes";

export default function PassCard({ clientPass, compact = false }) {
  const { status, unlimited, entries_left: left, entries_total: total, pass_type: type } = clientPass;
  const percent = unlimited || !total ? 100 : Math.round((left / total) * 100);

  return (
    <article className={`pass-card status-${status}${compact ? " compact" : ""}`}>
      <div className="pass-card-head">
        <div>
          <span className="pass-kind">{KIND_LABELS[type.kind]}</span>
          <h3>{type.name}</h3>
        </div>
        <span className={`pass-status ${status}`}>{PASS_STATUS_LABELS[status]}</span>
      </div>
      <div className="pass-usage">
        <strong>{passUsage(clientPass)}</strong>
        {!unlimited && <span>pozostałych wejść</span>}
      </div>
      {!unlimited && (
        <div className="pass-meter" aria-hidden="true">
          <span style={{ width: `${percent}%` }} />
        </div>
      )}
      <p className="pass-period">
        {status === "upcoming" ? `Ważny od ${formatIsoDay(clientPass.start_date)}` : passPeriod(clientPass)}
      </p>
    </article>
  );
}
