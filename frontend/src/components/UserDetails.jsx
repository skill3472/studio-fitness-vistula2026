import { formatDate, parseApiDate } from "../lib/date";

const ROLE_LABELS = { client: "Klient", admin: "Recepcja (admin)" };

export default function UserDetails({ user, showRole = false }) {
  return (
    <dl className="details">
      <dt>Imię</dt>
      <dd>{user.first_name}</dd>
      <dt>Nazwisko</dt>
      <dd>{user.last_name}</dd>
      <dt>E-mail</dt>
      <dd>{user.username}</dd>
      {showRole && (
        <>
          <dt>Rola</dt>
          <dd>{ROLE_LABELS[user.role] ?? user.role}</dd>
        </>
      )}
      <dt>ID</dt>
      <dd>{user.id}</dd>
      <dt>Data rejestracji</dt>
      <dd>{formatDate(parseApiDate(user.created_at))}</dd>
    </dl>
  );
}
