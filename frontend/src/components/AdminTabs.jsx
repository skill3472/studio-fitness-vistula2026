import { NavLink } from "react-router";

export default function AdminTabs() {
  return (
    <div className="tabs" role="navigation" aria-label="Panel recepcji">
      <NavLink to="/admin/clients">Klienci</NavLink>
      <NavLink to="/admin/schedule">Grafik</NavLink>
    </div>
  );
}
