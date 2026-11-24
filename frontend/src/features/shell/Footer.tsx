/** Pie de página global: aloja el selector ES/EN con persistencia. */

import { useI18n } from "../../shared/i18n/I18nProvider";

export function Footer() {
  const { t, locale, setLocale } = useI18n();

  return (
    <footer className="footer" aria-label={t("footer.label")}>
      <div className="language-switch" role="group" aria-label={t("footer.language.label")}>
        <button type="button" aria-pressed={locale === "es"} onClick={() => setLocale("es")}>
          {t("language.es")}
        </button>
        <button type="button" aria-pressed={locale === "en"} onClick={() => setLocale("en")}>
          {t("language.en")}
        </button>
      </div>
    </footer>
  );
}
