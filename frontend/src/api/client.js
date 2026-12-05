const FIELD_LABELS = { username: "e-mail", password: "hasło" };

export class ApiError extends Error {
  constructor(status, message, handled = false) {
    super(message);
    this.status = status;
    this.handled = handled;
  }
}

const describeDetail = detail => {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map(item => {
        const field = item.loc?.[item.loc.length - 1];
        return field ? `${FIELD_LABELS[field] ?? field}: ${item.msg}` : item.msg;
      })
      .join("; ");
  }
  return "";
};

const messageFor = (status, detail, messages) => {
  if (messages?.[status]) return messages[status];
  if (status === 422) return `Niepoprawne dane. ${describeDetail(detail)}`.trim();
  if (status >= 500) return "Wystąpił błąd serwera. Spróbuj ponownie za chwilę.";
  return describeDetail(detail) || `Nieoczekiwany błąd (${status}).`;
};

export const request = async (path, { method = "GET", json, form, token, messages } = {}) => {
  const headers = {};
  let body;
  if (json) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }
  if (form) body = new URLSearchParams(form);
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`/api${path}`, { method, headers, body });
  } catch {
    throw new ApiError(0, "Brak połączenia z serwerem.");
  }

  const data = await response.json().catch(() => null);
  if (response.ok) return data;
  throw new ApiError(response.status, messageFor(response.status, data?.detail, messages));
};
