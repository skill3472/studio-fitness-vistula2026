import { useEffect } from "react";
import { Navigate, Outlet } from "react-router";
import { homeForRole } from "../lib/roles";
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

export function RequireRole({ role }) {
  const { user, userError } = useAuth();
  if (!user) return <div className="loading">{userError ?? "Wczytywanie…"}</div>;
  return user.role === role ? <Outlet /> : <Navigate to={homeForRole(user.role)} replace />;
}

export function GuestOnly() {
  const { loggedIn, role, userError } = useAuth();
  if (!loggedIn) return <Outlet />;
  if (!role) return userError ? <Navigate to="/profile" replace /> : <div className="loading">Wczytywanie…</div>;
  return <Navigate to={homeForRole(role)} replace />;
}
