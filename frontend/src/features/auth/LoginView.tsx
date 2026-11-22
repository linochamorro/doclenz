/** Formulario de acceso con validación cliente y estados normal/carga/error. */

import { useState, type FormEvent } from "react";

import { ApiError } from "../../shared/api/client";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "./AuthProvider";

export interface LoginViewProps {
  /** Permite al contenedor redirigir tras un acceso correcto sin acoplar la vista al router. */
  onSuccess?: () => void;
}

export function LoginView({ onSuccess }: LoginViewProps) {
  const { t } = useI18n();
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorKey(null);

    if (username.trim() === "" || password === "") {
      setErrorKey("auth.error.required");
      return;
    }

    setSubmitting(true);
    try {
      await login({ username: username.trim(), password });
      onSuccess?.();
    } catch (error) {
      setErrorKey(
        error instanceof ApiError && error.status === 401
          ? "auth.error.invalidCredentials"
          : "auth.error.generic",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="view login-view">
      <header className="view-header">
        <h1>{t("auth.title")}</h1>
        <p className="view-subtitle">{t("auth.subtitle")}</p>
      </header>

      <form className="panel login-form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor="login-username">{t("auth.username")}</label>
          <input
            id="login-username"
            name="username"
            type="text"
            autoComplete="username"
            required
            aria-required="true"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            disabled={submitting}
          />
        </div>

        <div className="field">
          <label htmlFor="login-password">{t("auth.password")}</label>
          <input
            id="login-password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            aria-required="true"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            disabled={submitting}
          />
        </div>

        {errorKey ? (
          <p className="form-error" role="alert">
            {t(errorKey)}
          </p>
        ) : null}

        <button className="button-primary" type="submit" disabled={submitting}>
          {submitting ? t("auth.submitting") : t("auth.submit")}
        </button>
      </form>
    </section>
  );
}
