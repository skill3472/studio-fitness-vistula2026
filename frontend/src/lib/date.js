const formatter = new Intl.DateTimeFormat("pl-PL", { dateStyle: "long", timeStyle: "short" });

export const parseApiDate = value => new Date(/([zZ]|[+-]\d\d:?\d\d)$/.test(value) ? value : `${value}Z`);

export const formatDate = date => formatter.format(date);
