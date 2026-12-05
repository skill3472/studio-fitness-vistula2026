import { formatDate, parseApiDate } from "../lib/date";

const EMPTY = "—";

export default function UserDetails({ user }) {
  return (
    <dl className="details">
      <dt>Imię</dt>
      <dd className="empty">{EMPTY}</dd>
      <dt>Nazwisko</dt>
      <dd className="empty">{EMPTY}</dd>
      <dt>E-mail</dt>
      <dd>{user.username}</dd>
      <dt>ID</dt>
      <dd>{user.id}</dd>
      <dt>Data rejestracji</dt>
      <dd>{formatDate(parseApiDate(user.created_at))}</dd>
    </dl>
  );
}
