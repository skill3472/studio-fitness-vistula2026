import { useMemo, useState } from "react";
import { getClassTypes, getSessions, getTrainers } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import AsyncState from "../components/AsyncState";
import ScheduleEvent from "../components/ScheduleEvent";
import SessionDialog from "../components/SessionDialog";
import { useAsync, useMediaQuery, useNow } from "../hooks";
import {
  DAYS_AHEAD,
  DAYS_PER_WEEK,
  HOUR_HEIGHT,
  buildDays,
  hourLabel,
  hourRange,
  isSameDay,
  layoutDay,
  longDayLabel,
  mapSession,
  minutesSinceDayStart,
  offsetForMinutes,
  rangeLabel,
  sessionsForDay,
  startOfDay,
  weekdayLabel,
} from "../lib/schedule";

const WEEKS = DAYS_AHEAD / DAYS_PER_WEEK;

export default function SchedulePage() {
  const { token, loggedIn } = useAuth();
  const now = useNow();
  const today = useMemo(() => startOfDay(now), [now]);
  const days = useMemo(() => buildDays(today, DAYS_AHEAD), [today]);
  const compact = useMediaQuery("(max-width: 760px)");
  const [week, setWeek] = useState(0);
  const [selected, setSelected] = useState(0);
  const [classTypeId, setClassTypeId] = useState("");
  const [trainerId, setTrainerId] = useState("");
  const [active, setActive] = useState(null);

  const authToken = loggedIn ? token : null;
  const sessionsState = useAsync(() => getSessions(authToken, { classTypeId, trainerId }), [authToken, classTypeId, trainerId]);
  const classTypes = useAsync(getClassTypes, []);
  const trainers = useAsync(getTrainers, []);

  const sessions = useMemo(() => (sessionsState.data ?? []).map(mapSession), [sessionsState.data]);
  const filtered = Boolean(classTypeId || trainerId);
  const weekDays = days.slice(week * DAYS_PER_WEEK, (week + 1) * DAYS_PER_WEEK);
  const visibleDays = compact ? [weekDays[selected]] : weekDays;
  const range = hourRange(sessions);
  const hours = Array.from({ length: range.to - range.from }, (_, index) => range.from + index);
  const bodyHeight = hours.length * HOUR_HEIGHT;
  const nowOffset = offsetForMinutes(minutesSinceDayStart(now, range.from));
  const nowVisible = nowOffset >= 0 && nowOffset <= bodyHeight;
  const activeSession = active ? sessions.find(session => session.id === active) ?? null : null;

  const changeWeek = next => {
    setWeek(next);
    setSelected(0);
  };

  const resetFilters = () => {
    setClassTypeId("");
    setTrainerId("");
  };

  return (
    <section className="schedule">
      <div className="page-head">
        <div>
          <h1>Kalendarz zajęć</h1>
          <p className="lead">Grafik na najbliższe 14 dni. Kliknij zajęcia, aby zobaczyć szczegóły i się zapisać.</p>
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
          <select value={classTypeId} onChange={event => setClassTypeId(event.target.value)}>
            <option value="">Wszystkie</option>
            {(classTypes.data ?? []).map(type => (
              <option key={type.id} value={type.id}>
                {type.name}
              </option>
            ))}
          </select>
        </label>
        <label className="filter">
          <span>Trener</span>
          <select value={trainerId} onChange={event => setTrainerId(event.target.value)}>
            <option value="">Wszyscy</option>
            {(trainers.data ?? []).map(trainer => (
              <option key={trainer.id} value={trainer.id}>
                {trainer.first_name} {trainer.last_name}
              </option>
            ))}
          </select>
        </label>
        {filtered && (
          <button className="btn small" type="button" onClick={resetFilters}>
            Wyczyść filtry
          </button>
        )}
        {sessionsState.loading && <p className="filters-note">Wczytywanie zajęć…</p>}
      </div>

      <AsyncState error={sessionsState.error} onRetry={sessionsState.reload} />
      {filtered && sessionsState.data && sessions.length === 0 && (
        <div className="alert info" role="status">
          Brak zajęć dla wybranych filtrów.
        </div>
      )}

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
            const empty = sessionsForDay(sessions, day).length === 0;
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
                {empty && !sessionsState.loading && <span className="no-classes">Brak zajęć tego dnia</span>}
              </div>
            );
          })}
        </div>
        <div className="cal-body" style={{ height: bodyHeight }}>
          <div className="cal-hours">
            {hours.map(hour => (
              <span key={hour} style={{ top: (hour - range.from) * HOUR_HEIGHT }}>
                {hourLabel(hour)}
              </span>
            ))}
          </div>
          {visibleDays.map(day => (
            <div key={day.getTime()} className="cal-col">
              {isSameDay(day, today) && nowVisible && <div className="now-line" style={{ top: nowOffset }} />}
              {layoutDay(sessionsForDay(sessions, day)).map(({ session, lane, lanes }) => (
                <ScheduleEvent key={session.id} session={session} lane={lane} lanes={lanes} fromHour={range.from} onSelect={item => setActive(item.id)} />
              ))}
            </div>
          ))}
        </div>
      </div>

      <SessionDialog session={activeSession} onClose={() => setActive(null)} onChanged={sessionsState.reload} />
    </section>
  );
}
