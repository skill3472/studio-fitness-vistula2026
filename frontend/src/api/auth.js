import { request } from "./client";

export const register = (email, password) =>
  request("/auth/register", {
    method: "POST",
    json: { username: email, password },
    messages: { 409: "Konto z tym e-mailem już istnieje." },
  });

export const login = (email, password) =>
  request("/auth/login", {
    method: "POST",
    form: { username: email, password },
    messages: { 401: "Niepoprawny e-mail lub hasło." },
  });

export const getUser = (token, id) =>
  request(`/auth/${encodeURIComponent(id)}`, {
    token,
    messages: { 404: "Nie znaleziono konta." },
  });
