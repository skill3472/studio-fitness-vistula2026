import { Link } from "react-router";
import ReservationItem from "../components/ReservationItem";
import { useNow } from "../hooks";
import { splitReservations } from "../lib/reservations";

const RESERVATIONS = [];

function ReservationList({ title, items, now, emptyText }) {
  return (
    <section className="card">
      <h2 className="section-title">{title}</h2>
      {items.length ? (
        <ul className="reservations">
          {items.map(item => (
            <ReservationItem key={item.id} reservation={item} now={now} />
          ))}
        </ul>
      ) : (
        <p className="muted-text">{emptyText}</p>
      )}
    </section>
  );
}

export default function ReservationsPage() {
  const now = useNow();
  const { upcoming, history } = splitReservations(RESERVATIONS, now);

  return (
    <div className="stack wide">
      <div className="page-head">
        <div>
          <h1>Moje rezerwacje</h1>
          <p className="lead">Zajęcia, na które masz miejsce, i historia Twoich zapisów.</p>
        </div>
      </div>
      {RESERVATIONS.length === 0 ? (
        <section className="card empty-hero">
          <h2>Nie masz jeszcze żadnych rezerwacji</h2>
          <p>Wybierz zajęcia w kalendarzu i zarezerwuj swoje pierwsze miejsce.</p>
          <Link className="btn primary" to="/schedule">
            Przejdź do kalendarza
          </Link>
        </section>
      ) : (
        <>
          <ReservationList title="Nadchodzące" items={upcoming} now={now} emptyText="Brak nadchodzących zajęć." />
          <ReservationList title="Historia" items={history} now={now} emptyText="Historia jest pusta." />
        </>
      )}
    </div>
  );
}
