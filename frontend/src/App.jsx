import { HashRouter, Navigate, Route, Routes } from "react-router";
import { AuthProvider } from "./auth/AuthContext";
import { GuestOnly, RequireAdmin, RequireAuth, RequireClient } from "./auth/guards";
import Layout from "./components/Layout";
import AdminClientPage from "./pages/AdminClientPage";
import AdminClientsPage from "./pages/AdminClientsPage";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import OfferPage from "./pages/OfferPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import ReservationsPage from "./pages/ReservationsPage";
import SchedulePage from "./pages/SchedulePage";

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
            </Route>
            <Route element={<RequireAuth />}>
              <Route path="/profile" element={<ProfilePage />} />
              <Route element={<RequireClient />}>
                <Route path="/reservations" element={<ReservationsPage />} />
              </Route>
              <Route element={<RequireAdmin />}>
                <Route path="/admin/clients" element={<AdminClientsPage />} />
                <Route path="/admin/clients/:id" element={<AdminClientPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </AuthProvider>
    </HashRouter>
  );
}
