import { HashRouter, Navigate, Route, Routes } from "react-router";
import { AuthProvider } from "./auth/AuthContext";
import { GuestOnly, RequireAuth, RequireRole } from "./auth/guards";
import Layout from "./components/Layout";
import { ROLES } from "./lib/roles";
import AdminClientPage from "./pages/AdminClientPage";
import AdminClientsPage from "./pages/AdminClientsPage";
import AdminSchedulePage from "./pages/AdminSchedulePage";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import OfferPage from "./pages/OfferPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import ReservationsPage from "./pages/ReservationsPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import SchedulePage from "./pages/SchedulePage";
import TrainerSessionsPage from "./pages/TrainerSessionsPage";

export default function App() {
  return (
    <HashRouter>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<HomePage />} />
            <Route path="/schedule" element={<SchedulePage />} />
            <Route path="/offer" element={<OfferPage />} />
            <Route element={<GuestOnly />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
            </Route>
            <Route element={<RequireAuth />}>
              <Route path="/profile" element={<ProfilePage />} />
              <Route element={<RequireRole role={ROLES.CLIENT} />}>
                <Route path="/reservations" element={<ReservationsPage />} />
              </Route>
              <Route element={<RequireRole role={ROLES.ADMIN} />}>
                <Route path="/admin" element={<Navigate to="/admin/clients" replace />} />
                <Route path="/admin/clients" element={<AdminClientsPage />} />
                <Route path="/admin/clients/:id" element={<AdminClientPage />} />
                <Route path="/admin/schedule" element={<AdminSchedulePage />} />
              </Route>
              <Route element={<RequireRole role={ROLES.TRAINER} />}>
                <Route path="/trainer/sessions" element={<TrainerSessionsPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </AuthProvider>
    </HashRouter>
  );
}
