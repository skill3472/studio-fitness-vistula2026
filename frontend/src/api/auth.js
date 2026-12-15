import { request } from "./client";

export const register = ({ email, password, firstName, lastName }) =>
  request("/auth/register", {
    method: "POST",
    json: { username: email, password, first_name: firstName, last_name: lastName },
  });

export const login = (email, password) =>
  request("/auth/login", {
    method: "POST",
    form: { username: email, password },
    messages: { 401: "Niepoprawny e-mail lub hasło." },
  });

export const getMe = token => request("/auth/me", { token });
