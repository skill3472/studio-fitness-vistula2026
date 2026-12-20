import { Link } from "react-router";
import { getExtraEntryPrice, getPassTypes } from "../api/passes";
import { useAuth } from "../auth/AuthContext";
import AsyncState from "../components/AsyncState";
import { useAsync } from "../hooks";
import { KIND_LABELS, formatPrice, typeOfferDetail, typeOfferValue } from "../lib/passes";

const GROUPS = [
  { kind: "quantity", title: "Karnety ilościowe", text: "Stała liczba wejść do wykorzystania w okresie ważności. Idealne, gdy trenujesz w swoim rytmie." },
  { kind: "time", title: "Karnety czasowe", text: "Bez limitu wejść przez cały okres ważności. Dla tych, którzy chcą bywać w studiu jak najczęściej." },
];

const PLACEHOLDERS = ["a", "b", "c"];

function OfferCard({ type }) {
  return (
    <article className={`offer-card kind-${type.kind}`}>
      <span className="pass-kind">{KIND_LABELS[type.kind]}</span>
      <h3>{type.name}</h3>
      <p className="offer-highlight">{typeOfferValue(type)}</p>
      <p className="offer-validity">{typeOfferDetail(type)}</p>
      <p className="offer-hint">Karnet przypisuje recepcja studia.</p>
    </article>
  );
}

function SkeletonCard() {
  return (
    <article className="offer-card" aria-busy="true">
      <div className="skeleton line short" />
      <div className="skeleton title" />
      <div className="skeleton block" />
      <div className="skeleton line" />
    </article>
  );
}

export default function OfferPage() {
  const { loggedIn, isAdmin, isClient } = useAuth();
  const types = useAsync(getPassTypes, []);
  const price = useAsync(getExtraEntryPrice, []);
  const list = types.data ?? [];

  return (
    <section className="offer">
      <div className="page-head centered">
        <span className="eyebrow">Oferta</span>
        <h1>Wybierz swój karnet</h1>
        <p className="lead">Trenujesz kilka razy w miesiącu czy codziennie? Znajdziesz tu karnet dopasowany do Twojego rytmu.</p>
      </div>

      {types.loading && types.data === undefined && (
        <div className="offer-grid">
          {PLACEHOLDERS.map(key => (
            <SkeletonCard key={key} />
          ))}
        </div>
      )}

      <div className="offer-error">
        <AsyncState error={types.error} onRetry={types.reload} />
      </div>

      {types.data && list.length === 0 && (
        <div className="card empty-hero">
          <h2>Oferta jest chwilowo niedostępna</h2>
          <p>Zajrzyj tu ponownie za jakiś czas albo zapytaj w recepcji studia.</p>
        </div>
      )}

      {GROUPS.map(group => {
        const items = list.filter(type => type.kind === group.kind);
        if (!items.length) return null;
        return (
          <div key={group.kind} className="offer-group">
            <div className="offer-group-head">
              <h2>{group.title}</h2>
              <p>{group.text}</p>
            </div>
            <div className="offer-grid">
              {items.map(type => (
                <OfferCard key={type.id} type={type} />
              ))}
            </div>
          </div>
        );
      })}

      {types.data && list.length > 0 && (
        <p className="offer-note">
          Nie prowadzimy sprzedaży online. Karnet kupisz i aktywujesz w recepcji studia.{" "}
          {price.data?.price && <>Gdy skończą się wejścia na karnecie ilościowym, dokupisz je w recepcji po {formatPrice(price.data.price)} za wejście. </>}
          {isAdmin ? (
            <>
              Karnety klientom przypiszesz w <Link to="/admin/clients">panelu recepcji</Link>.
            </>
          ) : loggedIn && isClient ? (
            <>
              Stan swojego karnetu sprawdzisz w zakładce <Link to="/profile">Mój profil</Link>.
            </>
          ) : loggedIn ? null : (
            <>
              <Link to="/register">Załóż konto</Link>, żeby recepcja mogła przypisać Ci karnet.
            </>
          )}
        </p>
      )}
    </section>
  );
}
