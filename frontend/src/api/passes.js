import { request } from "./client";

export const getPassTypes = () => request("/passes/types");

export const getMyPass = token => request("/passes/me", { token });

export const checkMyPass = (token, on) => request("/passes/me/check", { token, query: { on } });

export const getMyPasses = token => request("/passes/me/all", { token });

export const getExtraEntryPrice = () => request("/passes/extra-entry-price");
