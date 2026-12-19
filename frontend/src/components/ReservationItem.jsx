import { STATUS, STATUS_LABELS } from "../lib/reservations";
import { formatTime, longDayLabel } from "../lib/schedule";
import ConfirmButton from "./ConfirmButton";

export default function ReservationItem({ reservation, now, onCancel }) {
  const { status, cancellable, session } = reservation;
  const active = status === STATUS.ACTIVE;
  const running = active && session.start <= now && session.end > now;
  const locked = active && !cancellable && session.start > now;

  return (
    <li className={`reservation status-${status}`}>
      <div className="reservation-date">
        <strong>{session.start.getDate()}</strong>
        <span>{longDayLabel(session.start).split(",")[0]}</span>
      </div>
      <div className="reservation-info">
        <h3>{session.name}</h3>
        <p>
          {longDayLabel(session.start)}, {formatTime(session.start)}–{formatTime(session.end)} · {session.trainer} · {session.room}
        </p>
      </div>
      <div className="reservation-side">
        <span className={`status-badge ${status}`}>{STATUS_LABELS[status]}</span>
        {cancellable && onCancel && (
          <ConfirmButton
            label="Anuluj"
            question="Anulować rezerwację?"
            confirmLabel="Tak, anuluj"
            busyLabel="Anulowanie…"
            danger
            onConfirm={() => onCancel(reservation)}
          />
        )}
        {locked && <span className="reservation-note">Nie można już anulować</span>}
        {running && <span className="reservation-note">Zajęcia trwają</span>}
      </div>
    </li>
  );
}
