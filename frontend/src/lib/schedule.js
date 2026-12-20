import { parseApiDate } from "./date";

export const DAYS_AHEAD = 14;
export const DAYS_PER_WEEK = 7;
export const DAY_START_HOUR = 6;
export const DAY_END_HOUR = 22;
export const HOUR_HEIGHT = 100;

const weekdayFormat = new Intl.DateTimeFormat("pl-PL", { weekday: "short" });
const longDayFormat = new Intl.DateTimeFormat("pl-PL", { weekday: "long", day: "numeric", month: "long" });
const rangeFormat = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric" });
const timeFormat = new Intl.DateTimeFormat("pl-PL", { hour: "2-digit", minute: "2-digit" });

export const startOfDay = date => new Date(date.getFullYear(), date.getMonth(), date.getDate());

export const addDays = (date, days) => new Date(date.getFullYear(), date.getMonth(), date.getDate() + days);

export const buildDays = (from, count) => Array.from({ length: count }, (_, index) => addDays(from, index));

export const isSameDay = (a, b) => startOfDay(a).getTime() === startOfDay(b).getTime();

export const weekdayLabel = date => weekdayFormat.format(date).toUpperCase();

export const longDayLabel = date => longDayFormat.format(date);

export const rangeLabel = (from, to) => rangeFormat.formatRange(from, to);

export const formatTime = date => timeFormat.format(date);

export const hourLabel = hour => `${String(hour).padStart(2, "0")}:00`;

export const minutesSinceDayStart = (date, fromHour = DAY_START_HOUR) => (date.getHours() - fromHour) * 60 + date.getMinutes();

export const offsetForMinutes = minutes => (minutes / 60) * HOUR_HEIGHT;

export const CANCEL_LIMIT_HOURS = 12;

export const mapSession = session => ({
  id: session.id,
  start: parseApiDate(session.starts_at),
  end: parseApiDate(session.ends_at),
  name: session.class_type.name,
  classTypeId: session.class_type.id,
  trainer: `${session.trainer.first_name} ${session.trainer.last_name}`,
  trainerId: session.trainer.id,
  room: session.room.name,
  roomId: session.room.id,
  booked: session.booked,
  limit: session.capacity,
  free: session.free,
  cancelled: session.cancelled,
  clientId: session.client?.id ?? null,
  client: session.client ? `${session.client.first_name} ${session.client.last_name}` : null,
  bookedByMe: session.booked_by_me,
  localDate: session.starts_at.slice(0, 10),
  localStart: session.starts_at.slice(11, 16),
  localEnd: session.ends_at.slice(11, 16),
});

export const isWithinCancelLimit = (session, now) => session.start - now < CANCEL_LIMIT_HOURS * 3600000;

export const capacityLabel = session => (session.cancelled ? "Odwołane" : `Wolne: ${session.free} z ${session.limit}`);

export const hourRange = sessions => {
  const starts = sessions.map(session => session.start.getHours());
  const ends = sessions.map(session => session.end.getHours() + (session.end.getMinutes() ? 1 : 0));
  return {
    from: Math.min(DAY_START_HOUR, ...starts),
    to: Math.max(DAY_END_HOUR, ...ends),
  };
};

export const layoutDay = sessions => {
  const sorted = sortByStart(sessions);
  const placed = [];
  let cluster = [];
  let clusterEnd = 0;
  const flush = () => {
    const lanes = Math.max(...cluster.map(item => item.lane)) + 1;
    cluster.forEach(item => placed.push({ ...item, lanes }));
    cluster = [];
  };
  sorted.forEach(session => {
    if (cluster.length && session.start >= clusterEnd) flush();
    const taken = new Set(cluster.filter(item => item.session.end > session.start).map(item => item.lane));
    let lane = 0;
    while (taken.has(lane)) lane += 1;
    cluster.push({ session, lane });
    clusterEnd = Math.max(clusterEnd, session.end.getTime());
  });
  if (cluster.length) flush();
  return placed;
};

export const groupByDay = sessions => {
  const groups = new Map();
  sortByStart(sessions).forEach(session => {
    const key = startOfDay(session.start).getTime();
    if (!groups.has(key)) groups.set(key, { day: startOfDay(session.start), sessions: [] });
    groups.get(key).sessions.push(session);
  });
  return [...groups.values()];
};

export const sortByStart = sessions => [...sessions].sort((a, b) => a.start - b.start);

export const sessionsForDay = (sessions, day) => sortByStart(sessions.filter(session => isSameDay(session.start, day)));
