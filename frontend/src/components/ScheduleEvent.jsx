import { capacityLabel, formatTime, minutesSinceDayStart, offsetForMinutes } from "../lib/schedule";

export default function ScheduleEvent({ session, lane = 0, lanes = 1, fromHour, onSelect }) {
  const duration = Math.round((session.end - session.start) / 60000);
  const full = !session.cancelled && session.free === 0;
  const style = {
    top: offsetForMinutes(minutesSinceDayStart(session.start, fromHour)),
    minHeight: offsetForMinutes(duration),
    left: `calc(${(lane / lanes) * 100}% + 4px)`,
    width: `calc(${100 / lanes}% - 8px)`,
  };
  const classes = ["event", lanes > 1 && "narrow", session.cancelled && "cancelled", full && "full", session.bookedByMe && "mine"].filter(Boolean).join(" ");

  return (
    <button type="button" className={classes} style={style} onClick={() => onSelect?.(session)} title={`${session.name}, ${session.trainer}`}>
      <span className="event-row">
        <span>{formatTime(session.start)}</span>
        <span>{duration} min</span>
      </span>
      <span className="event-name">{session.name}</span>
      {session.trainer && <span className="event-trainer">{session.trainer}</span>}
      <span className="event-capacity">
        {session.bookedByMe && !session.cancelled
          ? lanes > 1 ? "✓" : "Zapisano"
          : full
            ? lanes > 1 ? "0/" + session.limit : "Brak miejsc"
            : lanes > 1 && !session.cancelled
              ? `${session.free}/${session.limit}`
              : capacityLabel(session)}
      </span>
    </button>
  );
}
