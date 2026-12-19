import { useEffect } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import { useAuth } from "../auth/AuthContext";
import { useHealth } from "../hooks";
import HealthBanner from "./HealthBanner";
import HealthStatus from "./HealthStatus";
import ThemeToggle from "./ThemeToggle";

const APP_NAME = "Vistula Fitness";

const TITLES = {
  "/schedule": "Kalendarz",
  "/offer": "Oferta",
  "/login": "Logowanie",
  "/register": "Rejestracja",
  "/profile": "Mój profil",
  "/reservations": "Moje rezerwacje",
  "/admin/clients": "Klienci · Panel recepcji",
  "/admin/schedule": "Grafik · Panel recepcji",
  "/trainer/sessions": "Moje zajęcia",
};

export default function Layout() {
  const { loggedIn, user, logout, isAdmin, isTrainer, isClient } = useAuth();
  const { pathname } = useLocation();
  const health = useHealth();

  useEffect(() => {
    window.scrollTo(0, 0);
    const title = TITLES[pathname] ?? (pathname.startsWith("/admin/") ? "Klient · Panel recepcji" : null);
    document.title = title ? `${title} · ${APP_NAME}` : APP_NAME;
  }, [pathname]);

  return (
    <>
      <header>
        <div className="bar">
          <Link className="brand" to="/">
            <span className="brand-mark">VF</span>
            {APP_NAME}
          </Link>
          <nav>
            <NavLink to="/schedule">Kalendarz</NavLink>
            <NavLink to="/offer">Oferta</NavLink>
            <span className="nav-divider" />
            {loggedIn ? (
              <>
                {isAdmin && (
                  <NavLink to="/admin/clients" className={pathname.startsWith("/admin") ? "active" : ""}>
                    Panel recepcji
                  </NavLink>
                )}
                {isTrainer && <NavLink to="/trainer/sessions">Moje zajęcia</NavLink>}
                {isClient && <NavLink to="/reservations">Moje rezerwacje</NavLink>}
                <NavLink to="/profile">Mój profil</NavLink>
                <button className="linklike" type="button" onClick={logout}>
                  Wyloguj
                </button>
                {user && (
                  <span className="chip" title={user.username}>
                    {user.first_name} {user.last_name}
                    {isAdmin && <span className="chip-tag">admin</span>}
                    {isTrainer && <span className="chip-tag">trener</span>}
                  </span>
                )}
              </>
            ) : (
              <>
                <NavLink to="/login">Logowanie</NavLink>
                <NavLink to="/register" className={({ isActive }) => `nav-cta${isActive ? " active" : ""}`}>
                  Załóż konto
                </NavLink>
              </>
            )}
          </nav>
          <div className="bar-tools">
            <HealthStatus status={health.status} />
            <ThemeToggle />
          </div>
        </div>
      </header>
      {health.status === "down" && <HealthBanner checking={health.checking} onRetry={health.check} />}
      <main className={pathname === "/" ? "full" : ""}>
        <Outlet />
      </main>
      <footer>{APP_NAME} 2026</footer>
    </>
  );
}
