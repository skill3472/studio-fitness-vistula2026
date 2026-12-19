import { useMemo, useState } from "react";
import { Link } from "react-router";
import { listClients } from "../api/clients";
import { useAuth } from "../auth/AuthContext";
import AdminTabs from "../components/AdminTabs";
import AsyncState from "../components/AsyncState";
import { useAsync } from "../hooks";
import { formatDay, parseApiDate } from "../lib/date";

const normalize = value => value.toLocaleLowerCase("pl-PL").normalize("NFD").replace(/\p{Diacritic}/gu, "");

export default function AdminClientsPage() {
  const { withAuth, token } = useAuth();
  const clients = useAsync(() => withAuth(listClients), [token]);
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const needle = normalize(query.trim());
    const list = clients.data ?? [];
    if (!needle) return list;
    return list.filter(client => normalize(`${client.first_name} ${client.last_name} ${client.username}`).includes(needle));
  }, [clients.data, query]);

  return (
    <section className="admin">
      <div className="page-head">
        <div>
          <span className="eyebrow">Panel recepcji</span>
          <h1>Klienci</h1>
          <p className="lead">Wybierz klienta, aby zobaczyć jego karnety albo przypisać nowy.</p>
        </div>
        {clients.data && <span className="count-pill">Klienci: {clients.data.length}</span>}
      </div>
      <AdminTabs />

      <div className="card">
        <label className="field search-field">
          <span>Szukaj</span>
          <input type="search" placeholder="Imię, nazwisko lub e-mail" value={query} onChange={event => setQuery(event.target.value)} />
        </label>

        <AsyncState loading={clients.loading && !clients.data} error={clients.error} onRetry={clients.reload} loadingText="Wczytywanie klientów…" />

        {clients.data && clients.data.length === 0 && <p className="muted-text">Nikt jeszcze nie założył konta klienta.</p>}
        {clients.data && clients.data.length > 0 && filtered.length === 0 && <p className="muted-text">Brak klientów pasujących do wyszukiwania.</p>}

        {filtered.length > 0 && (
          <ul className="client-list">
            {filtered.map(client => (
              <li key={client.id}>
                <Link to={`/admin/clients/${client.id}`} className="client-row">
                  <span className="client-avatar">{client.first_name.charAt(0).toUpperCase()}</span>
                  <span className="client-name">
                    <strong>
                      {client.first_name} {client.last_name}
                    </strong>
                    <span>{client.username}</span>
                  </span>
                  <span className="client-date">od {formatDay(parseApiDate(client.created_at))}</span>
                  <span className="client-arrow" aria-hidden="true">
                    ›
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
