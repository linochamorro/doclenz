import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LogOut, Menu, Moon, Settings, Sun, User, X } from "lucide-react";

import { isAdmin } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { useTheme } from "../../shared/theme/ThemeProvider";
import { useAuth } from "../auth/AuthProvider";

interface TopbarProps {
  menuOpen: boolean;
  onToggleMenu: () => void;
  /** Sin sidebar disponible (p. ej. `/login`) la hamburguesa no se muestra. */
  showMenuButton?: boolean;
}

export function Topbar({ menuOpen, onToggleMenu, showMenuButton = true }: TopbarProps) {
  const { t } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const displayName = user?.display_name || user?.username || "";
  const menuRef = useRef<HTMLDivElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const firstItemRef = useRef<HTMLAnchorElement | null>(null);

  useEffect(() => {
    if (!userMenuOpen) {
      return;
    }
    function handlePointerDown(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setUserMenuOpen(false);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setUserMenuOpen(false);
        triggerRef.current?.focus();
      }
    }
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [userMenuOpen]);

  useEffect(() => {
    if (userMenuOpen) {
      firstItemRef.current?.focus();
    }
  }, [userMenuOpen]);

  async function handleLogout() {
    setUserMenuOpen(false);
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="topbar" aria-label={t("a11y.topbar")}>
      {showMenuButton ? (
        <button
          className="menu-button"
          type="button"
          aria-expanded={menuOpen}
          aria-controls="app-sidebar"
          aria-label={menuOpen ? t("a11y.menu.close") : t("a11y.menu.open")}
          onClick={onToggleMenu}
        >
          {menuOpen ? <X size={20} aria-hidden={true} /> : <Menu size={20} aria-hidden={true} />}
        </button>
      ) : null}

      <Link className="brand" to="/">
        <span className="brand-mark" aria-hidden={true}>
          {t("app.brand.short")}
        </span>
        <span className="brand-name">{t("app.name")}</span>
      </Link>

      <div className="topbar-actions">
        <button
          className="theme-switch"
          type="button"
          role="switch"
          aria-checked={theme === "dark"}
          aria-label={theme === "dark" ? t("theme.toggle.toLight") : t("theme.toggle.toDark")}
          onClick={toggleTheme}
        >
          {theme === "dark" ? (
            <Sun size={18} aria-hidden={true} />
          ) : (
            <Moon size={18} aria-hidden={true} />
          )}
        </button>

        {isAuthenticated && user ? (
          <div className="user-menu" ref={menuRef}>
            <button
              ref={triggerRef}
              className="user-menu-trigger"
              type="button"
              aria-haspopup="menu"
              aria-expanded={userMenuOpen}
              aria-controls="user-menu"
              aria-label={displayName}
              title={displayName}
              onClick={() => setUserMenuOpen((open) => !open)}
            >
              <User size={18} aria-hidden={true} />
              <span className="topbar-user-name" title={displayName}>
                {displayName}
              </span>
            </button>

            {userMenuOpen ? (
              <div
                className="user-menu-panel"
                id="user-menu"
                role="menu"
                aria-label={t("user.menu")}
              >
                <p className="user-menu-role">{isAdmin(user) ? t("team.role.admin") : t("team.role.user")}</p>
                <Link
                  ref={firstItemRef}
                  className="user-menu-item"
                  role="menuitem"
                  to="/settings"
                  onClick={() => setUserMenuOpen(false)}
                >
                  <Settings size={16} aria-hidden={true} />
                  <span>{t("nav.settings")}</span>
                </Link>
                <button
                  className="user-menu-item"
                  type="button"
                  role="menuitem"
                  onClick={handleLogout}
                >
                  <LogOut size={16} aria-hidden={true} />
                  <span>{t("auth.logout")}</span>
                </button>
              </div>
            ) : null}
          </div>
        ) : (
          <Link className="user-login-link" to="/login">
            <User size={18} aria-hidden={true} />
            <span className="topbar-user-name">{t("user.login")}</span>
          </Link>
        )}
      </div>
    </header>
  );
}
