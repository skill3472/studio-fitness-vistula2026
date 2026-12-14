export const MAX_PASSWORD_BYTES = 72;
export const MIN_PASSWORD_LENGTH = 6;

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const byteLength = value => new TextEncoder().encode(value).length;

export const normalizeEmail = value => (typeof value === "string" ? value.trim().toLowerCase() : "");

export const emailError = (email, { checkFormat = true } = {}) => {
  if (!email) return "Podaj adres e-mail.";
  if (checkFormat && !EMAIL_PATTERN.test(email)) return "Niepoprawny e-mail.";
  return null;
};

export const MAX_NAME_LENGTH = 100;

export const nameError = (value, label) => {
  const name = typeof value === "string" ? value.trim() : "";
  if (!name) return `Podaj ${label}.`;
  if (name.length > MAX_NAME_LENGTH) return `Najwyżej ${MAX_NAME_LENGTH} znaków.`;
  return null;
};

export const passwordError = (password, { minLength = 0 } = {}) => {
  if (!password) return "Podaj hasło.";
  if (byteLength(password) > MAX_PASSWORD_BYTES) return `Hasło może mieć najwyżej ${MAX_PASSWORD_BYTES} bajty.`;
  if (password.length < minLength) return `Hasło musi mieć co najmniej ${minLength} znaków.`;
  return null;
};

export const collectErrors = entries =>
  Object.fromEntries(Object.entries(entries).filter(([, message]) => message));
