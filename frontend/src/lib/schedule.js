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

export const minutesSinceDayStart = date => (date.getHours() - DAY_START_HOUR) * 60 + date.getMinutes();

export const offsetForMinutes = minutes => (minutes / 60) * HOUR_HEIGHT;

export const sortByStart = sessions => [...sessions].sort((a, b) => a.start - b.start);

export const sessionsForDay = (sessions, day) => sortByStart(sessions.filter(session => isSameDay(session.start, day)));
