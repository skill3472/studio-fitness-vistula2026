import { request } from "./client";

const NOT_FOUND = { 404: "Nie znaleziono klienta" };

export const listClients = token => request("/clients", { token });

export const getClient = (token, id) => request(`/clients/${encodeURIComponent(id)}`, { token, messages: NOT_FOUND });

export const listClientPasses = (token, id) =>
  request(`/clients/${encodeURIComponent(id)}/passes`, { token, messages: NOT_FOUND });

export const assignPass = (token, id, { passTypeId, startDate, endDate }) =>
  request(`/clients/${encodeURIComponent(id)}/passes`, {
    method: "POST",
    token,
    json: { pass_type_id: Number(passTypeId), start_date: startDate, ...(endDate ? { end_date: endDate } : {}) },
  });

export const topUpPass = (token, clientId, passId, entries) =>
  request(`/clients/${encodeURIComponent(clientId)}/passes/${encodeURIComponent(passId)}/top-ups`, {
    method: "POST",
    token,
    json: { entries: Number(entries) },
  });
