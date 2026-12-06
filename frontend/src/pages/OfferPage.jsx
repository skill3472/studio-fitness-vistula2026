import { Link } from "react-router";
import { useAuth } from "../auth/AuthContext";

const PLACEHOLDERS = ["first", "second"];

export default function OfferPage() {
  const { loggedIn } = useAuth();

  return (
    <section className="offer">
      <div className="page-head centered">
        <span className="eyebrow">Oferta</span>
        <h1>Wybierz swój karnet</h1>
        <p className="lead">
          Trenujesz kilka razy w miesiącu czy codziennie? Znajdziesz tu karnet dopasowany do Twojego rytmu. Pełna oferta pojawi się już wkrótce.
        </p>
      </div>
      <div className="offer-grid">
        {PLACEHOLDERS.map(key => (
          <article key={key} className="offer-card" aria-busy="true">
            <span className="badge">Wkrótce</span>
            <div className="skeleton title" />
            <div className="skeleton line" />
            <div className="skeleton line short" />
            <div className="skeleton block" />
            <button className="btn" type="button" disabled>
              Wkrótce dostępny
            </button>
          </article>
        ))}
      </div>
      <p className="offer-note">
        {loggedIn ? (
          <>
            Stan swojego karnetu sprawdzisz w zakładce <Link to="/profile">Mój profil</Link>.
          </>
        ) : (
          <>
            Nie masz jeszcze konta? <Link to="/register">Załóż je teraz</Link>, żeby być gotowym na start.
          </>
        )}
      </p>
    </section>
  );
}
