/**
 * Preferencias personales (RF-10): idioma y tema en vivo mediante los
 * providers existentes; datos de la cuenta vía `PATCH api/v1/auth/me` y
 * cambio de contraseña vía `PATCH api/v1/auth/me/preferences`.
 *
 * `IMP21-T02` (`CA-02`): «Datos de la cuenta» es un formulario independiente
 * del de contraseña, con validación cliente ES/EN, estados propios y refresco
 * inmediato de `AuthProvider`/Topbar tras guardar.
 */

import { useEffect, useRef, useState, type FormEvent } from "react";

import { request } from "../../../shared/api/client";
import { endpoints } from "../../../shared/api/endpoints";
import type {
  AccountProfileUpdate,
  PreferencesUpdate,
  UserResponse,
} from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type {
  Locale,
  TranslationKey,
} from "../../../shared/i18n/dictionaries";
import { useTheme } from "../../../shared/theme/ThemeProvider";
import { useAuth } from "../../auth/AuthProvider";

const MIN_PASSWORD_LENGTH = 12;
const DISPLAY_NAME_MAX = 120;
const USERNAME_MIN = 3;
const USERNAME_MAX = 64;
const EMAIL_MAX = 254;
const USERNAME_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

interface AccountFieldErrors {
  displayName?: TranslationKey;
  username?: TranslationKey;
  email?: TranslationKey;
}

/** Traduce los códigos estables del backend sin exponer `str(exc)` ni rutas. */
function accountErrorKey(error: unknown): TranslationKey {
  const code =
    typeof error === "object" && error !== null
      ? (error as { code?: unknown }).code
      : undefined;
  const status =
    typeof error === "object" && error !== null
      ? (error as { status?: unknown }).status
      : undefined;
  if (code === "USERNAME_TAKEN") {
    return "settings.personal.account.error.usernameTaken";
  }
  if (code === "EMAIL_TAKEN") {
    return "settings.personal.account.error.emailTaken";
  }
  if (code === "EMPTY_UPDATE" || status === 422) {
    return "settings.personal.account.error.invalid";
  }
  return "settings.personal.account.error.generic";
}

function validateAccount(
  displayName: string,
  username: string,
  email: string,
): { errors: AccountFieldErrors; payload: AccountProfileUpdate } {
  const trimmedDisplayName = displayName.trim();
  const trimmedUsername = username.trim();
  const trimmedEmail = email.trim();
  const errors: AccountFieldErrors = {};

  if (trimmedDisplayName === "") {
    errors.displayName = "settings.personal.account.validation.displayNameRequired";
  } else if (trimmedDisplayName.length > DISPLAY_NAME_MAX) {
    errors.displayName = "settings.personal.account.validation.displayNameTooLong";
  }

  if (trimmedUsername === "") {
    errors.username = "settings.personal.account.validation.usernameRequired";
  } else if (/\s/.test(trimmedUsername)) {
    errors.username = "settings.personal.account.validation.usernameSpaces";
  } else if (trimmedUsername.length < USERNAME_MIN) {
    errors.username = "settings.personal.account.validation.usernameShort";
  } else if (trimmedUsername.length > USERNAME_MAX) {
    errors.username = "settings.personal.account.validation.usernameLong";
  } else if (!USERNAME_PATTERN.test(trimmedUsername)) {
    errors.username = "settings.personal.account.validation.usernameInvalid";
  }

  if (trimmedEmail !== "") {
    if (trimmedEmail.length > EMAIL_MAX) {
      errors.email = "settings.personal.account.validation.emailTooLong";
    } else if (!EMAIL_PATTERN.test(trimmedEmail)) {
      errors.email = "settings.personal.account.validation.emailInvalid";
    }
  }

  return {
    errors,
    payload: {
      display_name: trimmedDisplayName,
      username: trimmedUsername,
      // Cadena vacía = borrar el correo en el backend (`email` opcional).
      email: trimmedEmail === "" ? "" : trimmedEmail,
    },
  };
}

export function PersonalTab() {
  const { t, locale, setLocale } = useI18n();
  const { theme, setTheme } = useTheme();
  const { user, updateUser } = useAuth();

  /* --------------------------- Datos de la cuenta --------------------------- */
  const [displayName, setDisplayName] = useState(user?.display_name ?? "");
  const [username, setUsername] = useState(user?.username ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [accountFieldErrors, setAccountFieldErrors] = useState<AccountFieldErrors>({});
  const [accountFormError, setAccountFormError] = useState<TranslationKey | null>(null);
  const [accountSaving, setAccountSaving] = useState(false);
  const [accountSuccess, setAccountSuccess] = useState(false);

  // Sincroniza solo cuando cambia la identidad (`user.id`): una edición en
  // curso no se pisa por refrescos del mismo usuario.
  const userRef = useRef(user);
  userRef.current = user;
  const userId = user?.id ?? null;
  useEffect(() => {
    const current = userRef.current;
    setDisplayName(current?.display_name ?? "");
    setUsername(current?.username ?? "");
    setEmail(current?.email ?? "");
    setAccountFieldErrors({});
    setAccountFormError(null);
    setAccountSuccess(false);
  }, [userId]);

  async function handleAccountSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAccountSuccess(false);
    setAccountFormError(null);

    const { errors, payload } = validateAccount(displayName, username, email);
    if (errors.displayName || errors.username || errors.email) {
      setAccountFieldErrors(errors);
      return;
    }
    setAccountFieldErrors({});

    setAccountSaving(true);
    try {
      const updated = await request<UserResponse>("PATCH", endpoints.me(), payload);
      updateUser(updated);
      setDisplayName(updated.display_name);
      setUsername(updated.username);
      setEmail(updated.email ?? "");
      setAccountSuccess(true);
    } catch (error) {
      setAccountFormError(accountErrorKey(error));
    } finally {
      setAccountSaving(false);
    }
  }

  /* --------------------------- Cambiar contraseña --------------------------- */
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [formError, setFormError] = useState<TranslationKey | null>(null);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSuccess(false);

    if (currentPassword === "" || newPassword === "") {
      setFormError("settings.personal.password.required");
      return;
    }
    if (newPassword.length < MIN_PASSWORD_LENGTH) {
      setFormError("settings.personal.password.short");
      return;
    }

    setFormError(null);
    setSaving(true);
    const payload: PreferencesUpdate = {
      current_password: currentPassword,
      new_password: newPassword,
    };
    try {
      await request<void>("PATCH", endpoints.preferences(), payload);
      setCurrentPassword("");
      setNewPassword("");
      setSuccess(true);
    } catch {
      setFormError("settings.personal.password.error");
    } finally {
      setSaving(false);
    }
  }

  const emailDescribedBy = [
    accountFieldErrors.email ? "account-email-error" : null,
    "account-email-hint",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <section className="panel settings-panel-content">
      <h2>{t("settings.personal.title")}</h2>

      <div className="settings-preferences">
        <div className="field">
          <label htmlFor="settings-language">{t("settings.personal.language")}</label>
          <select
            id="settings-language"
            value={locale}
            onChange={(event) => setLocale(event.target.value as Locale)}
          >
            <option value="es">{t("language.es")}</option>
            <option value="en">{t("language.en")}</option>
          </select>
        </div>

        <div className="field">
          <label htmlFor="settings-theme">{t("settings.personal.theme")}</label>
          <select
            id="settings-theme"
            value={theme}
            onChange={(event) => setTheme(event.target.value as "light" | "dark")}
          >
            <option value="light">{t("theme.light")}</option>
            <option value="dark">{t("theme.dark")}</option>
          </select>
        </div>
      </div>

      <form
        className="settings-account-form"
        data-testid="account-form"
        onSubmit={handleAccountSubmit}
        noValidate
      >
        <h3>{t("settings.personal.account.title")}</h3>

        <div className="field">
          <label htmlFor="account-display-name">
            {t("settings.personal.account.displayName")}
          </label>
          <input
            id="account-display-name"
            data-testid="account-display-name"
            type="text"
            autoComplete="name"
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            aria-required="true"
            aria-invalid={accountFieldErrors.displayName ? true : undefined}
            aria-describedby={
              accountFieldErrors.displayName ? "account-display-name-error" : undefined
            }
          />
          {accountFieldErrors.displayName ? (
            <p id="account-display-name-error" className="field-error" role="alert">
              {t(accountFieldErrors.displayName)}
            </p>
          ) : null}
        </div>

        <div className="field">
          <label htmlFor="account-username">{t("settings.personal.account.username")}</label>
          <input
            id="account-username"
            data-testid="account-username"
            type="text"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            aria-required="true"
            aria-invalid={accountFieldErrors.username ? true : undefined}
            aria-describedby={
              accountFieldErrors.username ? "account-username-error" : undefined
            }
          />
          {accountFieldErrors.username ? (
            <p id="account-username-error" className="field-error" role="alert">
              {t(accountFieldErrors.username)}
            </p>
          ) : null}
        </div>

        <div className="field">
          <label htmlFor="account-email">{t("settings.personal.account.email")}</label>
          <input
            id="account-email"
            data-testid="account-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            aria-invalid={accountFieldErrors.email ? true : undefined}
            aria-describedby={emailDescribedBy}
          />
          <p id="account-email-hint" className="field-hint">
            {t("settings.personal.account.emailOptional")}
          </p>
          {accountFieldErrors.email ? (
            <p id="account-email-error" className="field-error" role="alert">
              {t(accountFieldErrors.email)}
            </p>
          ) : null}
        </div>

        {accountFormError ? (
          <p className="form-error" role="alert" data-testid="account-error">
            {t(accountFormError)}
          </p>
        ) : null}
        {accountSuccess ? (
          <p className="form-success" role="status" data-testid="account-success">
            {t("settings.personal.account.success")}
          </p>
        ) : null}

        <div className="form-actions">
          <button
            className="button-primary"
            type="submit"
            data-testid="account-submit"
            disabled={accountSaving}
            aria-busy={accountSaving ? "true" : undefined}
          >
            {accountSaving
              ? t("settings.personal.account.saving")
              : t("settings.personal.account.submit")}
          </button>
        </div>
      </form>

      <form className="settings-password-form" onSubmit={handleSubmit} noValidate>
        <h3>{t("settings.personal.password.title")}</h3>

        <div className="field">
          <label htmlFor="settings-current-password">
            {t("settings.personal.password.current")}
          </label>
          <input
            id="settings-current-password"
            type="password"
            autoComplete="current-password"
            value={currentPassword}
            onChange={(event) => setCurrentPassword(event.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="settings-new-password">{t("settings.personal.password.new")}</label>
          <input
            id="settings-new-password"
            type="password"
            autoComplete="new-password"
            minLength={MIN_PASSWORD_LENGTH}
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
          />
        </div>

        {formError ? (
          <p className="form-error" role="alert">
            {t(formError)}
          </p>
        ) : null}
        {success ? (
          <p className="form-success" role="status">
            {t("settings.personal.password.success")}
          </p>
        ) : null}

        <div className="form-actions">
          <button className="button-primary" type="submit" disabled={saving}>
            {saving
              ? t("settings.personal.password.saving")
              : t("settings.personal.password.submit")}
          </button>
        </div>
      </form>
    </section>
  );
}
