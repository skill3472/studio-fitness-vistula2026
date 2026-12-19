import { request } from "./client";

const NOT_FOUND = { 404: "Nie znaleziono zajęć" };

const filterQuery = ({ classTypeId, trainerId } = {}) => {
  const query = {};
  if (classTypeId) query.class_type_id = classTypeId;
  if (trainerId) query.trainer_id = trainerId;
  return Object.keys(query).length ? query : undefined;
};

export const getSessions = (token, filters) => request("/schedule/sessions", { token, query: filterQuery(filters) });

export const getClassTypes = () => request("/schedule/class-types");

export const getTrainers = () => request("/schedule/trainers");

export const getRooms = () => request("/schedule/rooms");

export const bookSession = (token, id) =>
  request(`/schedule/sessions/${encodeURIComponent(id)}/reservations`, { method: "POST", token, messages: NOT_FOUND });

export const createSession = (token, payload) => request("/schedule/sessions", { method: "POST", token, json: payload });

export const updateSession = (token, id, changes) =>
  request(`/schedule/sessions/${encodeURIComponent(id)}`, { method: "PATCH", token, json: changes, messages: NOT_FOUND });

export const deleteSession = (token, id) =>
  request(`/schedule/sessions/${encodeURIComponent(id)}`, { method: "DELETE", token, messages: NOT_FOUND });

export const cancelSession = (token, id) =>
  request(`/schedule/sessions/${encodeURIComponent(id)}/cancel`, { method: "POST", token, messages: NOT_FOUND });

export const getParticipants = (token, id) =>
  request(`/schedule/sessions/${encodeURIComponent(id)}/participants`, { token, messages: NOT_FOUND });
