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

export const requestPasswordReset = email =>
  request("/auth/password-reset", { method: "POST", json: { email } });

export const verifyResetCode = (email, code) =>
  request("/auth/password-reset/verify", { method: "POST", json: { email, code } });

export const confirmPasswordReset = (email, code, password) =>
  request("/auth/password-reset/confirm", { method: "POST", json: { email, code, password } });
