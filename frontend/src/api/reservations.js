import { request } from "./client";

export const getMyReservations = token => request("/reservations/me", { token });

export const cancelReservation = (token, id) =>
  request(`/reservations/${encodeURIComponent(id)}/cancel`, {
    method: "POST",
    token,
    messages: { 404: "Nie znaleziono rezerwacji" },
  });
