import { useState } from "react";
import { Link } from "react-router";
import { bookSession } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import { useNow } from "../hooks";
import { capacityLabel, formatTime, isWithinCancelLimit, longDayLabel } from "../lib/schedule";
import Alert from "./Alert";
import Modal from "./Modal";

function ClientActions({ session, onChanged }) {
  const { withAuth } = useAuth();
  const now = useNow();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const late = isWithinCancelLimit(session, now);

  if (result) {
    return (
      <div className="dialog-actions">
        <Alert type="success">Zapisano na zajęcia. Miejsce jest Twoje.</Alert>
        {result.warning && <Alert type="info">{result.warning}</Alert>}
        <Link className="btn" to="/reservations">
          Moje rezerwacje
        </Link>
      </div>
    );
  }

  if (session.cancelled) return <Alert>Zajęcia zostały odwołane.</Alert>;

  if (session.bookedByMe) {
    return (
      <div className="dialog-actions">
        <Alert type="success">Jesteś zapisany na te zajęcia.</Alert>
        <Link className="btn" to="/reservations">
          Moje rezerwacje
        </Link>
      </div>
    );
  }

  const book = async () => {
    setBusy(true);
    setError("");
    try {
      const reservation = await withAuth(bookSession, session.id);
      setResult(reservation);
      onChanged();
    } catch (failure) {
      if (!failure.handled) setError(failure.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="dialog-actions">
      {late && session.free > 0 && (
        <Alert type="info">Do zajęć zostało mniej niż 12 godzin. Tej rezerwacji nie będzie można już anulować.</Alert>
      )}
      {error && <Alert>{error}</Alert>}
      <button className="btn primary" type="button" onClick={book} disabled={busy || session.free === 0}>
        {session.free === 0 ? "Brak miejsc" : busy ? "Zapisywanie…" : late ? "Rozumiem, zapisz mnie" : "Zapisz się"}
      </button>
    </div>
  );
}

function Actions({ session, onChanged }) {
  const { loggedIn, isClient, isAdmin, isTrainer, user } = useAuth();

  if (!loggedIn) {
    return (
      <div className="dialog-actions">
        <p className="muted-text">Zapis na zajęcia wymaga zalogowania.</p>
        <Link className="btn primary" to="/login">
          Zaloguj się, aby się zapisać
        </Link>
      </div>
    );
  }
  if (!user) return null;
  if (isClient) return <ClientActions session={session} onChanged={onChanged} />;
  if (isAdmin) {
    return (
      <div className="dialog-actions">
        <Link className="btn primary" to={`/admin/schedule?session=${session.id}`}>
          Zarządzaj w panelu recepcji
        </Link>
      </div>
    );
  }
  if (isTrainer && session.trainerId === user.id) {
    return (
      <div className="dialog-actions">
        <Link className="btn primary" to={`/trainer/sessions?session=${session.id}`}>
          Lista uczestników
        </Link>
      </div>
    );
  }
  return <p className="muted-text">Na zajęcia zapisują się klienci studia.</p>;
}

export default function SessionDialog({ session, onClose, onChanged }) {
  return (
    <Modal open={Boolean(session)} onClose={onClose} title={session?.name ?? ""} labelledBy="session-title">
      {session && (
        <>
          <dl className="details compact-details">
            <dt>Termin</dt>
            <dd>
              {longDayLabel(session.start)}, {formatTime(session.start)}–{formatTime(session.end)}
            </dd>
            <dt>Trener</dt>
            <dd>{session.trainer}</dd>
            <dt>Sala</dt>
            <dd>{session.room}</dd>
            {session.client && (
              <>
                <dt>Dla</dt>
                <dd>{session.client} (trening personalny)</dd>
              </>
            )}
            <dt>Miejsca</dt>
            <dd className={session.cancelled ? "text-danger" : ""}>{session.cancelled ? "Zajęcia odwołane" : capacityLabel(session)}</dd>
          </dl>
          <Actions session={session} onChanged={onChanged} />
        </>
      )}
    </Modal>
  );
}
