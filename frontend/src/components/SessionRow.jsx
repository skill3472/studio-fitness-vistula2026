import { formatTime } from "../lib/schedule";

export default function SessionRow({ session, highlighted = false, actions, children }) {
  return (
    <li className={`session-row${session.cancelled ? " cancelled" : ""}${highlighted ? " highlighted" : ""}`} id={`session-${session.id}`}>
      <div className="session-main">
        <div className="session-time">
          <strong>{formatTime(session.start)}</strong>
          <span>{formatTime(session.end)}</span>
        </div>
        <div className="session-info">
          <h3>
            {session.name}
            {session.client && <span className="session-client">Tylko dla: {session.client}</span>}
          </h3>
          <p>
            {session.trainer} · {session.room}
          </p>
        </div>
        <span className={`session-capacity${session.cancelled ? " cancelled" : session.free === 0 ? " full" : ""}`}>
          {session.cancelled ? "Odwołane" : `Zapisanych: ${session.booked} z ${session.limit}`}
        </span>
        <div className="session-actions">{actions}</div>
      </div>
      {children}
    </li>
  );
}

