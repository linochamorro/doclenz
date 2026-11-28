/**
 * Preferencias personales (RF-10): idioma y tema en vivo mediante los
 * providers existentes; cambio de contraseña vía PATCH /api/v1/auth/me/preferences.
 * No existe hook de preferencias en la capa congelada, por lo que se usa
 * `request` con el tipo `PreferencesUpdate` y el endpoint centralizado.
 */

import { useState, type FormEvent } from "react";

import { request } from "../../../shared/api/client";
import { endpoints } from "../../../shared/api/endpoints";
import type { PreferencesUpdate } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type {
  Locale,
  TranslationKey,
} from "../../../shared/i18n/dictionaries";
import { useTheme } from "../../../shared/theme/ThemeProvider";

const MIN_PASSWORD_LENGTH = 12;

export function PersonalTab() {
  const { t, locale, setLocale } = useI18n();
  const { theme, setTheme } = useTheme();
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
