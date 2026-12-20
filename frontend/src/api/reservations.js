import { request } from "./client";

export const getMyReservations = token => request("/reservations/me", { token });

export const cancelReservation = (token, id, { refundException = false } = {}) =>
  request(`/reservations/${encodeURIComponent(id)}/cancel`, {
    method: "POST",
    token,
    json: { refund_exception: refundException },
    messages: { 404: "Nie znaleziono rezerwacji" },
  });
