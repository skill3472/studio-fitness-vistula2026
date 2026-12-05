import { formatTime, minutesSinceDayStart, offsetForMinutes } from "../lib/schedule";

export default function ScheduleEvent({ session }) {
  const duration = Math.round((session.end - session.start) / 60000);
  const full = session.booked >= session.limit;
  const style = {
    top: offsetForMinutes(minutesSinceDayStart(session.start)),
    minHeight: offsetForMinutes(duration),
  };

  return (
    <article className={`event${session.cancelled ? " cancelled" : ""}${full ? " full" : ""}`} style={style}>
      <div className="event-row">
        <span>{formatTime(session.start)}</span>
        <span>{duration} min</span>
      </div>
      <h3>{session.name}</h3>
      {session.trainer && <p className="event-trainer">{session.trainer}</p>}
      <span className="event-capacity">
        {session.cancelled ? "Odwołane" : `${session.booked} / ${session.limit}`}
      </span>
    </article>
  );
}
