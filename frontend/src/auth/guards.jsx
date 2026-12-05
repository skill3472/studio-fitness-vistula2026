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

export function GuestOnly() {
  const { loggedIn } = useAuth();
  return loggedIn ? <Navigate to="/profile" replace /> : <Outlet />;
}
