import { Link } from "react-router-dom";
import { Menu, Moon, Sun, X } from "lucide-react";

import { useI18n } from "../../shared/i18n/I18nProvider";
import { useTheme } from "../../shared/theme/ThemeProvider";

interface TopbarProps {
  menuOpen: boolean;
  onToggleMenu: () => void;
}

export function Topbar({ menuOpen, onToggleMenu }: TopbarProps) {
  const { t, locale, setLocale } = useI18n();
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="topbar" aria-label={t("a11y.topbar")}>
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

      <Link className="brand" to="/">
        <span className="brand-mark" aria-hidden={true}>
          {t("app.brand.short")}
        </span>
        <span className="brand-name">{t("app.name")}</span>
      </Link>

      <div className="topbar-actions">
        <div className="language-switch" role="group" aria-label={t("topbar.language.label")}>
          <button type="button" aria-pressed={locale === "es"} onClick={() => setLocale("es")}>
            {t("language.es")}
          </button>
          <button type="button" aria-pressed={locale === "en"} onClick={() => setLocale("en")}>
            {t("language.en")}
          </button>
        </div>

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

        <div className="avatar" role="img" aria-label={t("user.avatar")}>
          <span aria-hidden={true}>U</span>
        </div>
      </div>
    </header>
  );
}
