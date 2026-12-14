import { useState } from "react";
import { Link, useParams } from "react-router";
import { assignPass, getClient, listClientPasses } from "../api/clients";
import { getPassTypes } from "../api/passes";
import { useAuth } from "../auth/AuthContext";
import { useFormSubmit } from "../auth/useFormSubmit";
import Alert from "../components/Alert";
import AsyncState from "../components/AsyncState";
import Field from "../components/Field";
import FlashMessage from "../components/FlashMessage";
import PassCard from "../components/PassCard";
import UserDetails from "../components/UserDetails";
import { useAsync } from "../hooks";
import { formatIsoDay, toIsoDate } from "../lib/date";
import { KIND_LABELS, defaultEndDate, typeHighlight } from "../lib/passes";

const BLOCKING = new Set(["active", "upcoming"]);

function AssignPassForm({ clientId, types, onAssigned }) {
  const { withAuth, showFlash } = useAuth();
  const [typeId, setTypeId] = useState("");
  const [startDate, setStartDate] = useState(() => toIsoDate(new Date()));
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
      setStartDate(toIsoDate(new Date()));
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
  const history = passes.data ?? [];
  const blocking = history.find(item => BLOCKING.has(item.status));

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
            {blocking && (
              <Alert type="info">
                Klient ma już karnet „{blocking.pass_type.name}” ważny do {formatIsoDay(blocking.end_date)}. Nowy przypiszesz po jego wygaśnięciu albo wykorzystaniu.
              </Alert>
            )}
            <AsyncState loading={types.loading && !types.data} error={types.error} onRetry={types.reload} loadingText="Wczytywanie rodzajów karnetów…" />
            {types.data && <AssignPassForm clientId={id} types={types.data} onAssigned={passes.reload} />}
          </section>
        </div>
      )}
    </section>
  );
}
