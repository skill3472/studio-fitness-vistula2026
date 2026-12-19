import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { getSessions } from "../api/schedule";
import { useAuth } from "../auth/AuthContext";
import AsyncState from "../components/AsyncState";
import ParticipantsList from "../components/ParticipantsList";
import SessionRow from "../components/SessionRow";
import { useAsync } from "../hooks";
import { groupByDay, longDayLabel, mapSession } from "../lib/schedule";

export default function TrainerSessionsPage() {
  const { withAuth, token, user } = useAuth();
  const [params] = useSearchParams();
  const focusId = Number(params.get("session")) || null;
  const sessionsState = useAsync(() => withAuth(getSessions, { trainerId: user.id }), [token, user.id]);
  const [open, setOpen] = useState(() => new Set(focusId ? [focusId] : []));
  const sessions = useMemo(() => (sessionsState.data ?? []).map(mapSession), [sessionsState.data]);
  const groups = groupByDay(sessions);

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

  return (
    <section className="admin">
      <div className="page-head">
        <div>
          <span className="eyebrow">Strefa trenera</span>
          <h1>Moje zajęcia</h1>
          <p className="lead">Twoje zajęcia na najbliższe 14 dni. Rozwiń termin, aby zobaczyć, kto przyjdzie.</p>
        </div>
        {sessionsState.data && <span className="count-pill">Zajęcia: {sessions.length}</span>}
      </div>

      <AsyncState loading={sessionsState.loading && !sessionsState.data} error={sessionsState.error} onRetry={sessionsState.reload} loadingText="Wczytywanie zajęć…" />

      {sessionsState.data && sessions.length === 0 && (
        <section className="card empty-hero">
          <h2>Nie masz zajęć w najbliższych dniach</h2>
          <p>Gdy recepcja doda Twoje zajęcia do grafiku, pojawią się tutaj.</p>
        </section>
      )}

      {groups.map(group => (
        <section key={group.day.getTime()} className="card day-card">
          <h2 className="section-title day-title">{longDayLabel(group.day)}</h2>
          <ul className="session-list">
            {group.sessions.map(session => (
              <SessionRow
                key={session.id}
                session={session}
                highlighted={session.id === focusId}
                actions={
                  <button className="btn small" type="button" onClick={() => toggle(session.id)} aria-expanded={open.has(session.id)}>
                    {open.has(session.id) ? "Ukryj listę" : "Lista uczestników"}
                  </button>
                }
              >
                {open.has(session.id) && <ParticipantsList sessionId={session.id} />}
              </SessionRow>
            ))}
          </ul>
        </section>
      ))}
    </section>
  );
}
