export const decodeToken = token => {
  try {
    const part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(part.padEnd(Math.ceil(part.length / 4) * 4, "=")));
  } catch {
    return null;
  }
};

export const isTokenValid = token => {
  const payload = token ? decodeToken(token) : null;
  return Boolean(payload?.sub) && (!payload.exp || payload.exp * 1000 > Date.now());
};

export const tokenUserId = token => decodeToken(token)?.sub ?? null;

export const tokenExpiresAt = token => {
  const exp = decodeToken(token)?.exp;
  return exp ? new Date(exp * 1000) : null;
};
