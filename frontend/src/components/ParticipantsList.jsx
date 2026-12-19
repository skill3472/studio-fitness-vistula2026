import { cancelReservation } from "../api/reservations";
import { getParticipants } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import { useAsync } from "../hooks";
import AsyncState from "./AsyncState";
import ConfirmButton from "./ConfirmButton";

export default function ParticipantsList({ sessionId, canCancel = false, onChanged, onMessage }) {
  const { withAuth, token } = useAuth();
  const state = useAsync(() => withAuth(getParticipants, sessionId), [sessionId, token]);
  const data = state.data;

  const cancel = async participant => {
    try {
      await withAuth(cancelReservation, participant.reservation_id);
      onMessage?.({ type: "success", text: `Anulowano rezerwację: ${participant.first_name} ${participant.last_name}. Miejsce i wejście wróciły.` });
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
                      question="Anulować?"
                      confirmLabel="Tak"
                      busyLabel="Anulowanie…"
                      danger
                      onConfirm={() => cancel(participant)}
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
