import { useState } from "react";
import { Link } from "react-router";
import { getMyPass } from "../api/passes";
import { useAuth } from "../auth/AuthContext";
import Alert from "../components/Alert";
import AsyncState from "../components/AsyncState";
import FlashMessage from "../components/FlashMessage";
import PassCard from "../components/PassCard";
import UserDetails from "../components/UserDetails";
import { useAsync } from "../hooks";

function MyPass() {
  const { withAuth, token } = useAuth();
  const myPass = useAsync(() => withAuth(getMyPass), [token]);

  return (
    <section className="card">
      <h2 className="section-title">Mój karnet</h2>
      <AsyncState loading={myPass.loading && myPass.data === undefined} error={myPass.error} onRetry={myPass.reload} />
      {myPass.data === null && (
        <div className="empty-state">
          <p>Nie masz aktywnego karnetu</p>
          <Link className="btn" to="/offer">
            Zobacz ofertę
          </Link>
        </div>
      )}
      {myPass.data && <PassCard clientPass={myPass.data} />}
    </section>
  );
}

export default function ProfilePage() {
  const { user, userError, reloadUser, logout, isAdmin, isTrainer, isClient } = useAuth();
  const [refreshing, setRefreshing] = useState(false);

  const refresh = async () => {
    setRefreshing(true);
    await reloadUser();
    setRefreshing(false);
  };

  if (userError && !user) {
    return (
      <section className="card wide">
        <Alert>{userError}</Alert>
        <button className="btn" type="button" onClick={refresh} disabled={refreshing}>
          Spróbuj ponownie
        </button>
      </section>
    );
  }

  if (!user) return <div className="loading">Wczytywanie profilu…</div>;

  return (
    <div className="stack wide">
      <section className="card">
        <FlashMessage />
        {userError && <Alert>{userError}</Alert>}
        <div className="profile-head">
          <div className="avatar">{user.first_name.charAt(0).toUpperCase() || "?"}</div>
          <div>
            <h1>
              {user.first_name} {user.last_name}
            </h1>
            <p>{user.username}</p>
          </div>
        </div>
        <UserDetails user={user} showRole={!isClient} />
        <div className="actions">
          <button className="btn" type="button" onClick={refresh} disabled={refreshing}>
            {refreshing ? "Odświeżanie…" : "Odśwież dane"}
          </button>
          {isAdmin && (
            <Link className="btn primary" to="/admin/clients">
              Panel recepcji
            </Link>
          )}
          {isTrainer && (
            <Link className="btn primary" to="/trainer/sessions">
              Moje zajęcia
            </Link>
          )}
          {isClient && (
            <Link className="btn primary" to="/reservations">
              Moje rezerwacje
            </Link>
          )}
          <button className="btn" type="button" onClick={logout}>
            Wyloguj się
          </button>
        </div>
      </section>
      {isClient && <MyPass />}
    </div>
  );
}
