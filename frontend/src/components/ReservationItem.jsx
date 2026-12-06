import { formatTime, longDayLabel } from "../lib/schedule";
import { STATUS, STATUS_LABELS, canCancel, effectiveStatus } from "../lib/reservations";

export default function ReservationItem({ reservation, now, onCancel }) {
  const status = effectiveStatus(reservation, now);
  const cancellable = canCancel(reservation, now);
  const lockedActive = status === STATUS.ACTIVE && !cancellable;

  return (
    <li className={`reservation status-${status}`}>
      <div className="reservation-date">
        <strong>{reservation.start.getDate()}</strong>
        <span>{longDayLabel(reservation.start).split(",")[0]}</span>
      </div>
      <div className="reservation-info">
        <h3>{reservation.name}</h3>
        <p>
          {longDayLabel(reservation.start)}, {formatTime(reservation.start)}–{formatTime(reservation.end)}
          {reservation.trainer && <> · {reservation.trainer}</>}
        </p>
      </div>
      <div className="reservation-side">
        <span className={`status-badge ${status}`}>{STATUS_LABELS[status]}</span>
        {cancellable && onCancel && (
          <button className="btn small" type="button" onClick={() => onCancel(reservation)}>
            Anuluj
          </button>
        )}
        {lockedActive && reservation.start > now && <span className="reservation-note">Nie można już anulować</span>}
      </div>
    </li>
  );
}
