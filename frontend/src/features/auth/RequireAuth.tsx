/** Guardia de rutas: redirige a `/login` cuando no hay sesión autenticada. */

import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { useI18n } from "../../shared/i18n/I18nProvider";
import { useAuth } from "./AuthProvider";

export function RequireAuth({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const { t } = useI18n();
  const location = useLocation();

  // La cookie solo se puede validar llamando a `<API>/auth/me`: mientras esa
  // primera resolución está en curso no se redirige (evita expulsar a un
  // usuario con sesión válida antes de conocerla).
  if (isLoading) {
    return (
      <p className="state-loading" role="status">
        {t("common.loading")}
      </p>
    );
  }

  if (!isAuthenticated) {
    // `IMP9-T01`: recuerda dónde estaba el usuario (p. ej. `/import-review` con
    // un lote en curso) para devolverlo ahí tras autenticarse.
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    );
  }

  return <>{children}</>;
}
