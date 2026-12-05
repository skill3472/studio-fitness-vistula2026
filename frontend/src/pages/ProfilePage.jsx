import { useState } from "react";
import { Link } from "react-router";
import { useAuth } from "../auth/AuthContext";
import Alert from "../components/Alert";
import FlashMessage from "../components/FlashMessage";
import UserDetails from "../components/UserDetails";

export default function ProfilePage() {
  const { user, userError, reloadUser, logout } = useAuth();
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
          <div className="avatar">{user.username.charAt(0).toUpperCase() || "?"}</div>
          <div>
            <h1>Mój profil</h1>
            <p>{user.username}</p>
          </div>
        </div>
        <UserDetails user={user} />
        <div className="actions">
          <button className="btn" type="button" onClick={refresh} disabled={refreshing}>
            {refreshing ? "Odświeżanie…" : "Odśwież dane"}
          </button>
          <button className="btn" type="button" onClick={logout}>
            Wyloguj się
          </button>
        </div>
      </section>
      <section className="card">
        <h2 className="section-title">Mój karnet</h2>
        <div className="empty-state">
          <p>Nie masz aktywnego karnetu</p>
          <Link className="btn" to="/offer">
            Zobacz ofertę
          </Link>
        </div>
      </section>
    </div>
  );
}
