import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { listClients } from "../api/clients";
import { cancelSession, deleteSession, getClassTypes, getRooms, getSessions, getTrainers } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import AdminTabs from "../components/AdminTabs";
import Alert from "../components/Alert";
import AsyncState from "../components/AsyncState";
import ConfirmButton from "../components/ConfirmButton";
import ParticipantsList from "../components/ParticipantsList";
import SessionForm from "../components/SessionForm";
import SessionRow from "../components/SessionRow";
import { useAsync, useNow } from "../hooks";
import { groupByDay, longDayLabel, mapSession } from "../lib/schedule";

export default function AdminSchedulePage() {
  const { withAuth, token } = useAuth();
  const now = useNow();
  const [params, setParams] = useSearchParams();
  const focusId = Number(params.get("session")) || null;
  const sessionsState = useAsync(() => withAuth(getSessions), [token]);
  const classTypes = useAsync(getClassTypes, []);
  const trainers = useAsync(getTrainers, []);
  const rooms = useAsync(getRooms, []);
  const clients = useAsync(() => withAuth(listClients), [token]);
  const [editor, setEditor] = useState(null);
  const [open, setOpen] = useState(() => new Set(focusId ? [focusId] : []));
  const [message, setMessage] = useState(null);

  const sessions = useMemo(() => (sessionsState.data ?? []).map(mapSession), [sessionsState.data]);
  const groups = groupByDay(sessions);
  const dictionaries = { classTypes: classTypes.data, trainers: trainers.data, rooms: rooms.data, clients: clients.data };
  const dictionariesReady = classTypes.data && trainers.data && rooms.data && clients.data;

  useEffect(() => {
    if (!focusId || !sessionsState.data) return;
    document.getElementById(`session-${focusId}`)?.scrollIntoView({ block: "center" });
  }, [focusId, sessionsState.data]);

  const toggle = id =>
    setOpen(current => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const run = async (action, success) => {
    setMessage(null);
    try {
      await action();
      setMessage({ type: "success", text: success });
      sessionsState.reload();
    } catch (error) {
      if (!error.handled) setMessage({ type: "error", text: error.message });
    }
  };

  const saved = (session, mode) => {
    const item = mapSession(session);
    setEditor(null);
    setMessage({
      type: "success",
      text: mode === "created" ? `Dodano zajęcia: ${item.name}, ${longDayLabel(item.start)}.` : `Zapisano zmiany: ${item.name}, ${longDayLabel(item.start)}.`,
    });
    if (focusId) setParams({}, { replace: true });
    sessionsState.reload();
  };

  return (
    <section className="admin">
      <div className="page-head">
        <div>
          <span className="eyebrow">Panel recepcji</span>
          <h1>Grafik zajęć</h1>
          <p className="lead">Zajęcia na najbliższe 14 dni. Dodawaj, zmieniaj i odwołuj terminy oraz zarządzaj zapisami.</p>
        </div>
        {editor === null && (
          <button className="btn primary" type="button" onClick={() => setEditor("new")} disabled={!dictionariesReady}>
            Dodaj zajęcia
          </button>
        )}
      </div>
      <AdminTabs />

      {message && <Alert type={message.type}>{message.text}</Alert>}

      {editor !== null && dictionariesReady && (
        <section className="card editor-card">
          <SessionForm
            key={editor === "new" ? "new" : editor.id}
            session={editor === "new" ? null : editor}
            dictionaries={dictionaries}
            onSaved={saved}
            onCancel={() => setEditor(null)}
          />
        </section>
      )}

      <AsyncState loading={sessionsState.loading && !sessionsState.data} error={sessionsState.error} onRetry={sessionsState.reload} loadingText="Wczytywanie grafiku…" />

      {sessionsState.data && sessions.length === 0 && (
        <section className="card empty-hero">
          <h2>Grafik jest pusty</h2>
          <p>Dodaj pierwsze zajęcia, a pojawią się w kalendarzu klientów.</p>
        </section>
      )}

      {groups.map(group => (
        <section key={group.day.getTime()} className="card day-card">
          <h2 className="section-title day-title">{longDayLabel(group.day)}</h2>
          <ul className="session-list">
            {group.sessions.map(session => {
              const upcoming = session.start > now;
              const editable = upcoming && !session.cancelled;
              return (
                <SessionRow
                  key={session.id}
                  session={session}
                  highlighted={session.id === focusId}
                  actions={
                    <>
                      <button className="btn small" type="button" onClick={() => toggle(session.id)} aria-expanded={open.has(session.id)}>
                        {open.has(session.id) ? "Ukryj uczestników" : "Uczestnicy"}
                      </button>
                      {editable && (
                        <button className="btn small" type="button" onClick={() => setEditor(session)}>
                          Edytuj
                        </button>
                      )}
                      {editable && (
                        <ConfirmButton
                          label="Odwołaj"
                          question={session.booked ? `Odwołać? ${session.booked} os. odzyska wejście i dostanie e-mail.` : "Odwołać zajęcia?"}
                          confirmLabel="Tak, odwołaj"
                          busyLabel="Odwoływanie…"
                          danger
                          onConfirm={() => run(() => withAuth(cancelSession, session.id), session.booked ? `Odwołano zajęcia: ${session.name}. Zapisani odzyskali wejścia i dostaną e-mail.` : `Odwołano zajęcia: ${session.name}.`)}
                        />
                      )}
                      {upcoming && (
                        <ConfirmButton
                          label="Usuń"
                          question="Usunąć termin?"
                          confirmLabel="Tak, usuń"
                          busyLabel="Usuwanie…"
                          danger
                          onConfirm={() => run(() => withAuth(deleteSession, session.id), `Usunięto zajęcia: ${session.name}.`)}
                        />
                      )}
                    </>
                  }
                >
                  {open.has(session.id) && (
                    <ParticipantsList sessionId={session.id} canCancel={upcoming && !session.cancelled} onChanged={sessionsState.reload} onMessage={setMessage} />
                  )}
                </SessionRow>
              );
            })}
          </ul>
        </section>
      ))}
    </section>
  );
}
