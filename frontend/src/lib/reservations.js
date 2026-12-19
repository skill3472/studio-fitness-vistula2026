import { mapSession } from "./schedule";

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

export const mapReservation = reservation => ({
  id: reservation.id,
  status: reservation.status,
  cancellable: reservation.cancellable,
  session: mapSession(reservation.session),
});

const isUpcoming = (reservation, now) =>
  reservation.session.end > now && (reservation.status === STATUS.ACTIVE || reservation.status === STATUS.CLASS_CANCELLED);

export const splitReservations = (reservations, now) => ({
  upcoming: reservations.filter(item => isUpcoming(item, now)).sort((a, b) => a.session.start - b.session.start),
  history: reservations.filter(item => !isUpcoming(item, now)).sort((a, b) => b.session.start - a.session.start),
});
