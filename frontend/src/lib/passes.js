import { formatIsoDay, parseLocalDate, toIsoDate } from "./date";

export const KIND_LABELS = { quantity: "Ilościowy", time: "Czasowy" };

export const PASS_STATUS_LABELS = {
  active: "Aktywny",
  upcoming: "Nadchodzący",
  exhausted: "Wykorzystany",
  expired: "Wygasły",
};

const plural = (count, one, few, many) => {
  if (count === 1) return one;
  const lastDigit = count % 10;
  const lastTwo = count % 100;
  return lastDigit >= 2 && lastDigit <= 4 && (lastTwo < 12 || lastTwo > 14) ? few : many;
};

export const entriesLabel = count => `${count} ${plural(count, "wejście", "wejścia", "wejść")}`;

export const daysLabel = count => `${count} ${plural(count, "dzień", "dni", "dni")}`;

export const typeHighlight = type => (type.unlimited ? "Bez limitu wejść" : entriesLabel(type.entries));

export const typeOfferValue = type => (type.unlimited ? "Bez limitu" : String(type.entries));

export const typeOfferDetail = type =>
  type.unlimited
    ? `wejść przez ${daysLabel(type.duration_days)}`
    : `${plural(type.entries, "wejście", "wejścia", "wejść")} do wykorzystania w ${daysLabel(type.duration_days)}`;

export const typeValidity = type => `Ważny ${daysLabel(type.duration_days)}`;

export const passPeriod = clientPass => `${formatIsoDay(clientPass.start_date)} – ${formatIsoDay(clientPass.end_date)}`;

export const passUsage = clientPass =>
  clientPass.unlimited ? "Bez limitu wejść" : `${clientPass.entries_left} z ${clientPass.entries_total}`;

export const defaultEndDate = (startDate, type) => {
  if (!startDate || !type) return "";
  const start = parseLocalDate(startDate);
  return toIsoDate(new Date(start.getFullYear(), start.getMonth(), start.getDate() + type.duration_days - 1));
};

const priceFormat = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN" });

export const formatPrice = value => priceFormat.format(Number(value));
