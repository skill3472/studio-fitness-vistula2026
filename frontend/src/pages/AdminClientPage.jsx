import { useState } from "react";
import { Link, useParams } from "react-router";
import { assignPass, getClient, listClientPasses, topUpPass } from "../api/clients";
import { getExtraEntryPrice, getPassTypes } from "../api/passes";
import { useAuth } from "../auth/AuthContext";
import { useFormSubmit } from "../auth/useFormSubmit";
import Alert from "../components/Alert";
import AsyncState from "../components/AsyncState";
import Field from "../components/Field";
import FlashMessage from "../components/FlashMessage";
import PassCard from "../components/PassCard";
import UserDetails from "../components/UserDetails";
import { useAsync } from "../hooks";
import { formatIsoDay, parseLocalDate, toIsoDate } from "../lib/date";
import { KIND_LABELS, defaultEndDate, entriesLabel, formatPrice, typeHighlight } from "../lib/passes";

const USABLE = new Set(["active", "upcoming"]);

const dayAfter = isoDate => {
  const day = parseLocalDate(isoDate);
  return toIsoDate(new Date(day.getFullYear(), day.getMonth(), day.getDate() + 1));
};

function TopUpForm({ clientId, clientPass, price, onDone }) {
  const { withAuth, showFlash } = useAuth();
  const [entries, setEntries] = useState("1");
  const count = /^\d+$/.test(entries) ? Number(entries) : 0;

  const form = useFormSubmit(async () => {
    if (count < 1) return { entries: "Podaj co najmniej 1 wejście." };
    const result = await withAuth(topUpPass, clientId, clientPass.id, count);
    const cost = result.total_price ? ` Do zapłaty: ${formatPrice(result.total_price)}.` : "";
    showFlash(`Dodano ${entriesLabel(result.entries)} do karnetu „${clientPass.pass_type.name}”.${cost}`);
    setEntries("1");
    onDone();
  });

  return (
    <form onSubmit={form.onSubmit} noValidate className="top-up">
      <h3 className="section-title">Dokup wejścia</h3>
      <p className="form-hint">
        Karnet „{clientPass.pass_type.name}” (ważny do {formatIsoDay(clientPass.end_date)}) jest wykorzystany. Możesz dodać do niego wejścia
        {price ? ` po ${formatPrice(price)} za wejście` : ""} albo przypisać nowy karnet poniżej.
      </p>
      <Field name="entries" label="Liczba wejść" type="number" min="1" max="100" step="1" inputMode="numeric" value={entries} onChange={event => setEntries(event.target.value)} error={form.errors.entries} />
      {price && count > 0 && <p className="form-hint">Do zapłaty w recepcji: {formatPrice(Number(price) * count)}.</p>}
      {form.formError && <Alert>{form.formError}</Alert>}
      <button className="btn primary" type="submit" disabled={form.submitting}>
        {form.submitting ? "Dodawanie…" : "Dodaj wejścia"}
      </button>
    </form>
  );
}

function AssignPassForm({ clientId, types, firstFreeDay, onAssigned }) {
  const { withAuth, showFlash } = useAuth();
  const [typeId, setTypeId] = useState("");
  const [startDate, setStartDate] = useState(() => firstFreeDay ?? toIsoDate(new Date()));
  const selectedType = types.find(type => String(type.id) === typeId);
  const fallbackEnd = defaultEndDate(startDate, selectedType);

  const form = useFormSubmit(
    async ({ pass_type_id, start_date, end_date }, element) => {
      const errors = {};
      if (!pass_type_id) errors.pass_type_id = "Wybierz rodzaj karnetu.";
      if (!start_date) errors.start_date = "Podaj datę początku.";
      if (start_date && end_date && end_date < start_date) errors.end_date = "Niepoprawny okres ważności";
      if (Object.keys(errors).length) return errors;
      const created = await withAuth(assignPass, clientId, { passTypeId: pass_type_id, startDate: start_date, endDate: end_date });
      showFlash(`Przypisano karnet „${created.pass_type.name}” do ${formatIsoDay(created.end_date)}.`);
      element.reset();
      setTypeId("");
      setStartDate(dayAfter(created.end_date));
      onAssigned();
    },
  );

  return (
    <form onSubmit={form.onSubmit} noValidate className="assign-form">
      <label className="field">
        <span>Rodzaj karnetu</span>
        <select name="pass_type_id" value={typeId} onChange={event => setTypeId(event.target.value)} aria-invalid={form.errors.pass_type_id ? "true" : "false"}>
          <option value="">Wybierz…</option>
          {types.map(type => (
            <option key={type.id} value={type.id}>
              {type.name} · {KIND_LABELS[type.kind]}, {typeHighlight(type).toLowerCase()}
            </option>
          ))}
        </select>
        {form.errors.pass_type_id && <small className="field-error">{form.errors.pass_type_id}</small>}
      </label>
      <div className="field-row">
        <Field name="start_date" label="Data początku" type="date" value={startDate} onChange={event => setStartDate(event.target.value)} error={form.errors.start_date} />
        <Field name="end_date" label="Data końca (opcjonalnie)" type="date" min={startDate || undefined} error={form.errors.end_date} />
      </div>
      <p className="form-hint">
        {fallbackEnd
          ? `Bez daty końca karnet będzie ważny do ${formatIsoDay(fallbackEnd)} (${selectedType.duration_days} dni).`
          : "Bez daty końca okres ważności liczy się z długości wybranego karnetu."}
      </p>
      {form.formError && <Alert>{form.formError}</Alert>}
      <button className="btn primary" type="submit" disabled={form.submitting}>
        {form.submitting ? "Przypisywanie…" : "Przypisz karnet"}
      </button>
    </form>
  );
}

export default function AdminClientPage() {
  const { id } = useParams();
  const { withAuth, token } = useAuth();
  const client = useAsync(() => withAuth(getClient, id), [id, token]);
  const passes = useAsync(() => withAuth(listClientPasses, id), [id, token]);
  const types = useAsync(getPassTypes, []);
  const price = useAsync(getExtraEntryPrice, []);
  const history = passes.data ?? [];
  const usable = history.filter(item => USABLE.has(item.status));
  const lastEnd = usable.map(item => item.end_date).sort().at(-1);
  const firstFreeDay = lastEnd ? dayAfter(lastEnd) : null;
  const exhausted = history.find(item => item.status === "exhausted" && !usable.some(other => other.start_date <= item.end_date && other.end_date >= item.start_date));

  return (
    <section className="admin">
      <Link className="back-link" to="/admin/clients">
        ‹ Wszyscy klienci
      </Link>

      {client.error && <AsyncState error={client.error} onRetry={client.reload} />}
      {client.loading && !client.data && <div className="loading">Wczytywanie klienta…</div>}

      {client.data && (
        <div className="admin-grid">
          <div className="stack">
            <section className="card">
              <div className="profile-head">
                <div className="avatar">{client.data.first_name.charAt(0).toUpperCase()}</div>
                <div>
                  <h1>
                    {client.data.first_name} {client.data.last_name}
                  </h1>
                  <p>{client.data.username}</p>
                </div>
              </div>
              <UserDetails user={client.data} />
            </section>

            <section className="card">
              <h2 className="section-title">Historia karnetów</h2>
              <AsyncState loading={passes.loading && !passes.data} error={passes.error} onRetry={passes.reload} />
              {passes.data && history.length === 0 && <p className="muted-text">Klient nie ma jeszcze żadnego karnetu.</p>}
              {history.length > 0 && (
                <div className="pass-history">
                  {history.map(item => (
                    <PassCard key={item.id} clientPass={item} compact />
                  ))}
                </div>
              )}
            </section>
          </div>

          <section className="card assign-card">
            <h2 className="section-title">Przypisz karnet</h2>
            <FlashMessage />
            {lastEnd && (
              <Alert type="info">
                Klient ma karnet ważny do {formatIsoDay(lastEnd)}. Jeden okres to jeden karnet, więc nowy możesz przypisać z wyprzedzeniem, od {formatIsoDay(firstFreeDay)}.
              </Alert>
            )}
            {exhausted && <TopUpForm clientId={id} clientPass={exhausted} price={price.data?.price} onDone={passes.reload} />}
            <AsyncState loading={types.loading && !types.data} error={types.error} onRetry={types.reload} loadingText="Wczytywanie rodzajów karnetów…" />
            {types.data && passes.data && <AssignPassForm key={firstFreeDay ?? "today"} clientId={id} types={types.data} firstFreeDay={firstFreeDay} onAssigned={passes.reload} />}
          </section>
        </div>
      )}
    </section>
  );
}
