/**
 * Pie de página global: versión activa del sistema a la izquierda y selector
 * ES/EN a la derecha, presente en `/login` y en todas las rutas autenticadas.
 *
 * `IMP22-T02` (`CA-02`): la versión llega de `GET api/v1/health` (público);
 * mientras carga o si falla se usa el fallback limpio de build leído de
 * `frontend/package.json`, sin bloquear la UI.
 */

import packageJson from "../../../package.json";
import { useHealthVersion } from "../../shared/api/hooks";
import { useI18n } from "../../shared/i18n/I18nProvider";

/** Recorta y quita una `v` inicial; `null` si la versión de build no es válida. */
function normalizeVersion(raw: unknown): string | null {
  if (typeof raw !== "string") {
    return null;
  }
  const clean = raw.trim().replace(/^v/i, "");
  return clean.length > 0 ? clean : null;
}

/** Fallback de build mientras `/health` carga o falla (versión sincronizada). */
const BUILD_VERSION = normalizeVersion(packageJson.version);

export function Footer() {
  const { t, locale, setLocale } = useI18n();
  const serverVersion = useHealthVersion();
  const version = serverVersion ?? BUILD_VERSION;
  const versionText = version ? `v${version}` : "";
  const versionLabel = versionText ? `DocLenz ${versionText}` : "DocLenz";

  return (
    <footer className="footer" aria-label={t("footer.label")}>
      <span
        className="footer-version"
        data-testid="footer-version"
        aria-label={t("footer.version.label", { version: versionText || "—" })}
      >
        {versionLabel}
      </span>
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
