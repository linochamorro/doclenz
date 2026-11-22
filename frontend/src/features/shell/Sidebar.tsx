import { NavLink } from "react-router-dom";

import { isAdmin } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { useAuth } from "../auth/AuthProvider";
import { NAV_ITEMS } from "./nav-items";

export function Sidebar({ open, onNavigate }: { open: boolean; onNavigate: () => void }) {
  const { t } = useI18n();
  const { user } = useAuth();
  const items = NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin(user));

  return (
    <aside
      id="app-sidebar"
      className={`sidebar${open ? " sidebar-open" : ""}`}
      aria-label={t("a11y.sidebar")}
    >
      <nav aria-label={t("nav.section")}>
        <ul className="nav-list">
          {items.map(({ to, label, Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === "/"}
                className={({ isActive }) => `nav-link${isActive ? " is-active" : ""}`}
                onClick={onNavigate}
              >
                <Icon size={18} aria-hidden={true} />
                <span className="nav-label">{t(label)}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </aside>
  );
}
