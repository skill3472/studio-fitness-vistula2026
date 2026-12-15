import { useEffect } from "react";
import { Navigate, Outlet } from "react-router";
import { useAuth } from "./AuthContext";

export function RequireAuth() {
  const { loggedIn, token, expire } = useAuth();
  const expired = Boolean(token) && !loggedIn;

  useEffect(() => {
    if (expired) expire();
  }, [expired, expire]);

  if (loggedIn) return <Outlet />;
  return expired ? null : <Navigate to="/login" replace />;
}

export function RequireAdmin() {
  const { user, userError, isAdmin } = useAuth();
  if (!user) return <div className="loading">{userError ?? "Wczytywanie…"}</div>;
  return isAdmin ? <Outlet /> : <Navigate to="/profile" replace />;
}

export function RequireClient() {
  const { user, isAdmin } = useAuth();
  if (!user) return <div className="loading">Wczytywanie…</div>;
  return isAdmin ? <Navigate to="/admin/clients" replace /> : <Outlet />;
}

export function GuestOnly() {
  const { loggedIn, isAdmin } = useAuth();
  if (!loggedIn) return <Outlet />;
  return <Navigate to={isAdmin ? "/admin/clients" : "/profile"} replace />;
}
