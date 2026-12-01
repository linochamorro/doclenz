/** Guardia de rutas: redirige a `/login` cuando no hay sesión autenticada. */

import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";

import { useI18n } from "../../shared/i18n/I18nProvider";
import { useAuth } from "./AuthProvider";

export function RequireAuth({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const { t } = useI18n();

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
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}
