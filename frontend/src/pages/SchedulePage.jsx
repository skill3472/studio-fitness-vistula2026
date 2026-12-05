import { useMemo, useState } from "react";
import ScheduleEvent from "../components/ScheduleEvent";
import { useMediaQuery, useNow } from "../hooks";
import {
  DAYS_AHEAD,
  DAYS_PER_WEEK,
  DAY_END_HOUR,
  DAY_START_HOUR,
  HOUR_HEIGHT,
  buildDays,
  hourLabel,
  isSameDay,
  longDayLabel,
  minutesSinceDayStart,
  offsetForMinutes,
  rangeLabel,
  sessionsForDay,
  startOfDay,
  weekdayLabel,
} from "../lib/schedule";

const SESSIONS = [];
const WEEKS = DAYS_AHEAD / DAYS_PER_WEEK;
const HOURS = Array.from({ length: DAY_END_HOUR - DAY_START_HOUR }, (_, index) => DAY_START_HOUR + index);

export default function SchedulePage() {
  const now = useNow();
  const today = useMemo(() => startOfDay(now), [now]);
  const days = useMemo(() => buildDays(today, DAYS_AHEAD), [today]);
  const compact = useMediaQuery("(max-width: 760px)");
  const [week, setWeek] = useState(0);
  const [selected, setSelected] = useState(0);

  const weekDays = days.slice(week * DAYS_PER_WEEK, (week + 1) * DAYS_PER_WEEK);
  const visibleDays = compact ? [weekDays[selected]] : weekDays;
  const nowOffset = offsetForMinutes(minutesSinceDayStart(now));
  const nowVisible = nowOffset >= 0 && nowOffset <= HOURS.length * HOUR_HEIGHT;

  const changeWeek = next => {
    setWeek(next);
    setSelected(0);
  };

  return (
    <section className="schedule">
      <div className="page-head">
        <div>
          <h1>Kalendarz zajęć</h1>
          <p className="lead">Grafik na najbliższe 14 dni.</p>
        </div>
        <div className="week-nav">
          <button className="btn icon" type="button" onClick={() => changeWeek(week - 1)} disabled={week === 0} aria-label="Poprzedni tydzień">
            ‹
          </button>
          <span className="week-range">{rangeLabel(weekDays[0], weekDays[weekDays.length - 1])}</span>
          <button className="btn icon" type="button" onClick={() => changeWeek(week + 1)} disabled={week === WEEKS - 1} aria-label="Następny tydzień">
            ›
          </button>
        </div>
      </div>

      <div className="filters">
        <label className="filter">
          <span>Rodzaj zajęć</span>
          <select disabled defaultValue="all">
            <option value="all">Wszystkie</option>
          </select>
        </label>
        <label className="filter">
          <span>Trener</span>
          <select disabled defaultValue="all">
            <option value="all">Wszyscy</option>
          </select>
        </label>
        <p className="filters-note">Filtry będą dostępne po dodaniu zajęć do grafiku.</p>
      </div>

      {compact && (
        <div className="day-picker" role="tablist">
          {weekDays.map((day, index) => (
            <button
              key={day.getTime()}
              type="button"
              role="tab"
              aria-selected={index === selected}
              className={`day-chip${index === selected ? " active" : ""}${isSameDay(day, today) ? " today" : ""}`}
              onClick={() => setSelected(index)}
            >
              <span>{weekdayLabel(day)}</span>
              <strong>{day.getDate()}</strong>
            </button>
          ))}
        </div>
      )}

      <div className="calendar" style={{ "--days": visibleDays.length, "--hour": `${HOUR_HEIGHT}px` }}>
        <div className="cal-head">
          <div className="cal-corner" />
          {visibleDays.map(day => {
            const isToday = isSameDay(day, today);
            const empty = sessionsForDay(SESSIONS, day).length === 0;
            return (
              <div key={day.getTime()} className={`cal-day-head${isToday ? " today" : ""}`} title={longDayLabel(day)}>
                <span className="dow">{weekdayLabel(day)}</span>
                <span className="dom">
                  {String(day.getDate()).padStart(2, "0")}
                  {isToday && (
                    <span className="today-tag">
                      DZIŚ<i />
                    </span>
                  )}
                </span>
                {empty && <span className="no-classes">Brak zajęć tego dnia</span>}
              </div>
            );
          })}
        </div>
        <div className="cal-body" style={{ height: HOURS.length * HOUR_HEIGHT }}>
          <div className="cal-hours">
            {HOURS.map(hour => (
              <span key={hour} style={{ top: (hour - DAY_START_HOUR) * HOUR_HEIGHT }}>
                {hourLabel(hour)}
              </span>
            ))}
          </div>
          {visibleDays.map(day => (
            <div key={day.getTime()} className="cal-col">
              {isSameDay(day, today) && nowVisible && <div className="now-line" style={{ top: nowOffset }} />}
              {sessionsForDay(SESSIONS, day).map(session => (
                <ScheduleEvent key={session.id} session={session} />
              ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
