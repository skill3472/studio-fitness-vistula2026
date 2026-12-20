import { cancelReservation } from "../api/reservations";
import { getParticipants } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import { useAsync, useNow } from "../hooks";
import { parseApiDate } from "../lib/date";
import { CANCEL_LIMIT_HOURS } from "../lib/schedule";
import AsyncState from "./AsyncState";
import ConfirmButton from "./ConfirmButton";

export default function ParticipantsList({ sessionId, canCancel = false, onChanged, onMessage }) {
  const { withAuth, token } = useAuth();
  const now = useNow();
  const state = useAsync(() => withAuth(getParticipants, sessionId), [sessionId, token]);
  const data = state.data;
  const late = data ? parseApiDate(data.session.starts_at) - now < CANCEL_LIMIT_HOURS * 3600000 : false;

  const cancel = async (participant, refundException) => {
    try {
      const result = await withAuth(cancelReservation, participant.reservation_id, { refundException });
      const name = `${participant.first_name} ${participant.last_name}`;
      const outcome = result.entry_returned ? "Miejsce i wejście wróciły." : "Miejsce wróciło, wejście nie (mniej niż 12 h do zajęć).";
      onMessage?.({ type: "success", text: `Anulowano rezerwację: ${name}. ${outcome}` });
      state.reload();
      onChanged?.();
    } catch (error) {
      if (!error.handled) onMessage?.({ type: "error", text: error.message });
    }
  };

  return (
    <div className="participants">
      <AsyncState loading={state.loading && !data} error={state.error} onRetry={state.reload} loadingText="Wczytywanie uczestników…" />
      {data && (
        <>
          <p className="participants-count">
            Zapisanych: <strong>{data.participants.length}</strong> z {data.session.capacity}
          </p>
          {data.participants.length === 0 ? (
            <p className="muted-text">Brak zapisanych osób</p>
          ) : (
            <ol className="participant-list">
              {data.participants.map(participant => (
                <li key={participant.reservation_id}>
                  <span>
                    {participant.first_name} {participant.last_name}
                  </span>
                  {canCancel && (
                    <ConfirmButton
                      label="Anuluj rezerwację"
                      question={late ? "Do zajęć mniej niż 12 h, wejście nie wróci. Anulować?" : "Anulować?"}
                      option={late ? "Wyjątek: zwróć wejście" : undefined}
                      confirmLabel="Tak"
                      busyLabel="Anulowanie…"
                      danger
                      onConfirm={refundException => cancel(participant, refundException)}
                    />
                  )}
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </div>
  );
}
