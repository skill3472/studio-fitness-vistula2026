import { useState } from "react";
import { createSession, updateSession } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import { useFormSubmit } from "../auth/useFormSubmit";
import { toIsoDate } from "../lib/date";
import Alert from "./Alert";
import Field from "./Field";

const FIELDS = ["class_type_id", "trainer_id", "room_id", "date", "start_time", "end_time", "capacity", "client_id"];
const NUMBER_FIELDS = ["class_type_id", "trainer_id", "room_id", "capacity"];

const initialValues = session =>
  session
    ? {
        class_type_id: String(session.classTypeId),
        trainer_id: String(session.trainerId),
        room_id: String(session.roomId),
        date: session.localDate,
        start_time: session.localStart,
        end_time: session.localEnd,
        capacity: String(session.limit),
        client_id: session.clientId ? String(session.clientId) : "",
      }
    : { class_type_id: "", trainer_id: "", room_id: "", date: toIsoDate(new Date()), start_time: "", end_time: "", capacity: "12", client_id: "" };

const toPayload = values =>
  Object.fromEntries(
    FIELDS.map(field => {
      if (field === "client_id") return [field, values.client_id ? Number(values.client_id) : null];
      return [field, NUMBER_FIELDS.includes(field) ? Number(values[field]) : values[field]];
    }),
  );

function Select({ name, label, value, onChange, options, error, placeholder }) {
  return (
    <label className="field">
      <span>{label}</span>
      <select name={name} value={value} onChange={onChange} aria-invalid={error ? "true" : "false"}>
        <option value="">{placeholder}</option>
        {options.map(option => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      {error && <small className="field-error">{error}</small>}
    </label>
  );
}

export default function SessionForm({ session, dictionaries, onSaved, onCancel }) {
  const { withAuth } = useAuth();
  const [values, setValues] = useState(() => initialValues(session));
  const editing = Boolean(session);
  const hasBookings = editing && session.booked > 0;
  const set = field => event => setValues(current => ({ ...current, [field]: event.target.value }));
  const personal = Boolean(values.client_id);
  const setClient = event => {
    const clientId = event.target.value;
    setValues(current => ({ ...current, client_id: clientId, capacity: clientId ? "1" : current.capacity }));
  };

  const form = useFormSubmit(async () => {
    const errors = {};
    if (!values.class_type_id) errors.class_type_id = "Wybierz rodzaj zajęć.";
    if (!values.trainer_id) errors.trainer_id = "Wybierz trenera.";
    if (!values.room_id) errors.room_id = "Wybierz salę.";
    if (!values.date) errors.date = "Podaj datę.";
    if (!values.start_time) errors.start_time = "Podaj godzinę.";
    if (!values.end_time) errors.end_time = "Podaj godzinę.";
    if (values.start_time && values.end_time && values.end_time <= values.start_time) errors.end_time = "Koniec zajęć musi być później niż początek";
    if (!/^\d+$/.test(values.capacity) || Number(values.capacity) < 1) errors.capacity = "Limit musi wynosić co najmniej 1.";
    if (personal && values.capacity !== "1") errors.capacity = "Trening personalny ma 1 miejsce";
    if (Object.keys(errors).length) return errors;

    const payload = toPayload(values);
    if (editing) {
      const original = toPayload(initialValues(session));
      const changes = Object.fromEntries(Object.entries(payload).filter(([field, value]) => value !== original[field]));
      if (!Object.keys(changes).length) return { capacity: "Nic nie zostało zmienione." };
      const saved = await withAuth(updateSession, session.id, changes);
      onSaved(saved, "edited");
    } else {
      const saved = await withAuth(createSession, payload);
      onSaved(saved, "created");
    }
  });

  const options = (list, label) => (list ?? []).map(item => ({ value: String(item.id), label: label(item) }));

  return (
    <form onSubmit={form.onSubmit} noValidate className="session-form">
      <h2 className="section-title">{editing ? `Edycja: ${session.name}` : "Nowe zajęcia"}</h2>
      {hasBookings && (
        <Alert type="info">
          Na te zajęcia są zapisane osoby ({session.booked}). Możesz zmienić trenera, salę i limit (nie mniej niż liczba zapisanych). Żeby zmienić datę lub godzinę, odwołaj zajęcia i dodaj nowy termin.
        </Alert>
      )}
      {!dictionaries.trainers?.length && (
        <Alert type="info">Brak kont trenerów. Dodaj je w konfiguracji serwera (TRAINERS w pliku .env), bez trenera nie da się dodać zajęć.</Alert>
      )}
      <div className="field-row three">
        <Select name="class_type_id" label="Rodzaj zajęć" value={values.class_type_id} onChange={set("class_type_id")} options={options(dictionaries.classTypes, item => item.name)} error={form.errors.class_type_id} placeholder="Wybierz…" />
        <Select name="trainer_id" label="Trener" value={values.trainer_id} onChange={set("trainer_id")} options={options(dictionaries.trainers, item => `${item.first_name} ${item.last_name}`)} error={form.errors.trainer_id} placeholder="Wybierz…" />
        <Select name="room_id" label="Sala" value={values.room_id} onChange={set("room_id")} options={options(dictionaries.rooms, item => item.name)} error={form.errors.room_id} placeholder="Wybierz…" />
      </div>
      <div className="field-row four">
        <Field name="date" label="Data" type="date" value={values.date} onChange={set("date")} min={toIsoDate(new Date())} error={form.errors.date} />
        <Field name="start_time" label="Od" type="time" value={values.start_time} onChange={set("start_time")} error={form.errors.start_time} />
        <Field name="end_time" label="Do" type="time" value={values.end_time} onChange={set("end_time")} error={form.errors.end_time} />
        <Field name="capacity" label="Limit miejsc" type="number" min="1" step="1" inputMode="numeric" value={values.capacity} onChange={set("capacity")} readOnly={personal} error={form.errors.capacity} />
      </div>
      <Select
        name="client_id"
        label="Trening personalny dla klienta (opcjonalnie)"
        value={values.client_id}
        onChange={setClient}
        options={options(dictionaries.clients, item => `${item.first_name} ${item.last_name} (${item.username})`)}
        error={form.errors.client_id}
        placeholder="Zajęcia otwarte dla wszystkich"
      />
      <p className="form-hint">
        {personal
          ? "Termin zobaczy w grafiku i zarezerwuje tylko wybrany klient. Limit miejsc wynosi 1."
          : "Wybierz klienta, jeśli to trening personalny: termin zobaczy tylko ta osoba."}
      </p>
      {form.formError && <Alert>{form.formError}</Alert>}
      <div className="actions">
        <button className="btn primary" type="submit" disabled={form.submitting}>
          {form.submitting ? "Zapisywanie…" : editing ? "Zapisz zmiany" : "Dodaj zajęcia"}
        </button>
        <button className="btn" type="button" onClick={onCancel} disabled={form.submitting}>
          Anuluj
        </button>
      </div>
    </form>
  );
}
