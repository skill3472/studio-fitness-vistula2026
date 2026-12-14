const formatter = new Intl.DateTimeFormat("pl-PL", { dateStyle: "long", timeStyle: "short" });
const dayFormatter = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric" });

export const parseApiDate = value => new Date(/([zZ]|[+-]\d\d:?\d\d)$/.test(value) ? value : `${value}Z`);

export const parseLocalDate = value => {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day);
};

export const toIsoDate = date =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

export const formatDate = date => formatter.format(date);

export const formatDay = date => dayFormatter.format(date);

export const formatIsoDay = value => formatDay(parseLocalDate(value));
