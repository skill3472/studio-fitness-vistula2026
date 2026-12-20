const FIELD_LABELS = {
  username: "e-mail",
  password: "hasło",
  first_name: "imię",
  last_name: "nazwisko",
  pass_type_id: "rodzaj karnetu",
  start_date: "data początku",
  end_date: "data końca",
  class_type_id: "rodzaj zajęć",
  trainer_id: "trener",
  room_id: "sala",
  date: "data",
  start_time: "godzina rozpoczęcia",
  end_time: "godzina zakończenia",
  capacity: "limit miejsc",
  client_id: "klient",
  entries: "liczba wejść",
  email: "e-mail",
  code: "kod",
};

const TYPE_MESSAGES = {
  missing: "To pole jest wymagane.",
  string_too_short: "To pole jest wymagane.",
  string_too_long: "Wpisany tekst jest za długi.",
  date_from_datetime_parsing: "Niepoprawna data.",
  date_parsing: "Niepoprawna data.",
  int_parsing: "Niepoprawna wartość.",
  time_parsing: "Niepoprawna godzina.",
  greater_than_equal: "Wartość musi wynosić co najmniej 1.",
  less_than_equal: "Wartość jest za duża.",
};

export class ApiError extends Error {
  constructor(status, message, { handled = false, fields = {} } = {}) {
    super(message);
    this.status = status;
    this.handled = handled;
    this.fields = fields;
  }
}

const fieldMessage = item => TYPE_MESSAGES[item.type] ?? item.msg;

const fieldErrors = detail => {
  if (!Array.isArray(detail)) return {};
  return Object.fromEntries(
    detail
      .map(item => [item.loc?.[item.loc.length - 1], fieldMessage(item)])
      .filter(([field]) => typeof field === "string"),
  );
};

const describeDetail = detail => {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map(item => {
        const field = item.loc?.[item.loc.length - 1];
        return field ? `${FIELD_LABELS[field] ?? field}: ${fieldMessage(item)}` : fieldMessage(item);
      })
      .join(" ");
  }
  return "";
};

const messageFor = (status, detail, messages) => {
  if (messages?.[status]) return messages[status];
  if (status >= 500) return "Wystąpił błąd serwera. Spróbuj ponownie za chwilę.";
  if (typeof detail === "string" && detail) return detail;
  if (status === 422) return `Popraw zaznaczone pola. ${describeDetail(detail)}`.trim();
  return describeDetail(detail) || `Nieoczekiwany błąd (${status}).`;
};

export const request = async (path, { method = "GET", json, form, token, messages, query } = {}) => {
  const headers = {};
  let body;
  if (json) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }
  if (form) body = new URLSearchParams(form);
  if (token) headers.Authorization = `Bearer ${token}`;
  const search = query ? `?${new URLSearchParams(query)}` : "";

  let response;
  try {
    response = await fetch(`/api${path}${search}`, { method, headers, body });
  } catch {
    throw new ApiError(0, "Brak połączenia z serwerem.");
  }

  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (response.ok) return data;
  throw new ApiError(response.status, messageFor(response.status, data?.detail, messages), {
    fields: response.status === 422 ? fieldErrors(data?.detail) : {},
  });
};
