import { useMemo, useState } from "react";
import { Link } from "react-router";
import { cancelReservation, getMyReservations } from "../api/reservations";
import { useAuth } from "../auth/AuthContext";
import Alert from "../components/Alert";
import AsyncState from "../components/AsyncState";
import ReservationItem from "../components/ReservationItem";
import { useAsync, useNow } from "../hooks";
import { mapReservation, splitReservations } from "../lib/reservations";

function ReservationList({ title, items, now, emptyText, onCancel }) {
  return (
    <section className="card">
      <h2 className="section-title">{title}</h2>
      {items.length ? (
        <ul className="reservations">
          {items.map(item => (
            <ReservationItem key={item.id} reservation={item} now={now} onCancel={onCancel} />
          ))}
        </ul>
      ) : (
        <p className="muted-text">{emptyText}</p>
      )}
    </section>
  );
}

export default function ReservationsPage() {
  const { withAuth, token } = useAuth();
  const now = useNow();
  const reservations = useAsync(() => withAuth(getMyReservations), [token]);
  const [message, setMessage] = useState(null);
  const list = useMemo(() => (reservations.data ?? []).map(mapReservation), [reservations.data]);
  const { upcoming, history } = splitReservations(list, now);

  const cancel = async reservation => {
    setMessage(null);
    try {
      await withAuth(cancelReservation, reservation.id);
      setMessage({ type: "success", text: `Anulowano rezerwację na „${reservation.session.name}”. Miejsce zostało zwolnione, a jeśli zajęcia zużyły wejście z karnetu, zostało ono zwrócone.` });
      reservations.reload();
    } catch (error) {
      if (!error.handled) setMessage({ type: "error", text: error.message });
    }
  };

  return (
    <div className="stack wide">
      <div className="page-head">
        <div>
          <h1>Moje rezerwacje</h1>
          <p className="lead">Zajęcia, na które masz miejsce, i historia Twoich zapisów.</p>
        </div>
      </div>
      {message && <Alert type={message.type}>{message.text}</Alert>}
      <AsyncState loading={reservations.loading && !reservations.data} error={reservations.error} onRetry={reservations.reload} loadingText="Wczytywanie rezerwacji…" />
      {reservations.data && list.length === 0 && (
        <section className="card empty-hero">
          <h2>Nie masz jeszcze żadnych rezerwacji</h2>
          <p>Wybierz zajęcia w kalendarzu i zarezerwuj swoje pierwsze miejsce.</p>
          <Link className="btn primary" to="/schedule">
            Przejdź do kalendarza
          </Link>
        </section>
      )}
      {list.length > 0 && (
        <>
          <ReservationList title="Nadchodzące" items={upcoming} now={now} emptyText="Brak nadchodzących zajęć." onCancel={cancel} />
          <ReservationList title="Historia" items={history} now={now} emptyText="Historia jest pusta." />
        </>
      )}
    </div>
  );
}
