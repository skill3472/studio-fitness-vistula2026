import { request } from "./client";

export const getPassTypes = () => request("/passes/types");

export const getMyPass = token => request("/passes/me", { token });

export const checkMyPass = (token, on) => request("/passes/me/check", { token, query: { on } });
