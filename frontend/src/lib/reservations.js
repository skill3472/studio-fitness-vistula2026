export const CANCEL_LIMIT_HOURS = 12;

const HOUR = 3600000;

export const STATUS = {
  ACTIVE: "active",
  CANCELLED: "cancelled",
  CLASS_CANCELLED: "class_cancelled",
  COMPLETED: "completed",
};

export const STATUS_LABELS = {
  [STATUS.ACTIVE]: "Aktywna",
  [STATUS.CANCELLED]: "Anulowana",
  [STATUS.CLASS_CANCELLED]: "Odwołane",
  [STATUS.COMPLETED]: "Odbyta",
};

export const effectiveStatus = (reservation, now) =>
  reservation.status === STATUS.ACTIVE && reservation.end <= now ? STATUS.COMPLETED : reservation.status;

export const canCancel = (reservation, now) =>
  effectiveStatus(reservation, now) === STATUS.ACTIVE && reservation.start - now >= CANCEL_LIMIT_HOURS * HOUR;

export const isUpcoming = (reservation, now) => {
  const status = effectiveStatus(reservation, now);
  return reservation.start > now && (status === STATUS.ACTIVE || status === STATUS.CLASS_CANCELLED);
};

export const splitReservations = (reservations, now) => {
  const upcoming = reservations.filter(item => isUpcoming(item, now)).sort((a, b) => a.start - b.start);
  const history = reservations.filter(item => !isUpcoming(item, now)).sort((a, b) => b.start - a.start);
  return { upcoming, history };
};
