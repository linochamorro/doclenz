/**
 * Administración del sistema (RF-09 / RF-12 / RF-07): ruta y cuota de
 * almacenamiento, estado del proveedor LLM en solo lectura (G-5 no autorizado)
 * y respaldo con confirmación explícita.
 */

import { useEffect, useRef, useState, type FormEvent } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import {
  useBackup,
  useQuota,
  useSystemSettings,
  useUpdateSystemSettings,
} from "../../../shared/api/hooks";
import type { components } from "../../../shared/api/schema";
import type { SystemSettingsUpdate } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";

export const MIN_QUOTA_MB = 512;
export const RESERVE_GB = 2;

/**
 * `M03`: el contrato real de respaldo expone `backup_id`, `sha256` e
 * `integrity_verified` (OpenAPI `schema.ts`). `v1-planned-types` conserva un
 * alias desalineado que pertenece a otra fase; aquí se usa el contrato
 * generado para no mostrar `undefined`.
 */
type BackupArtifact = components["schemas"]["BackupResponse"];

const LLM_PROVIDER_KEYS: Record<string, TranslationKey> = {
  gemini: "settings.system.llm.provider.gemini",
  openai: "settings.system.llm.provider.openai",
  deepseek: "settings.system.llm.provider.deepseek",
};

/** `B05`: el backend devuelve el literal `disabled`; nunca se pinta crudo. */
export function llmStatusKey(status: {
  llm_enabled: boolean;
  llm_provider: string | null;
}): TranslationKey {
  const provider = status.llm_provider ?? "disabled";
  if (!status.llm_enabled || provider === "disabled") {
    return "settings.system.llm.disabled";
  }
  return (
    LLM_PROVIDER_KEYS[provider] ?? "settings.system.llm.providerUnknown"
  );
}

export interface QuotaStatus {
  valid: boolean;
  alert: boolean;
  blocked: boolean;
  percent: number;
}

/** Reglas verificables de cuota: mínimo 512 MB, alerta 85 %, bloqueo 100 %. */
export function quotaStatus(quotaMb: number, usedMb: number): QuotaStatus {
  const valid = Number.isFinite(quotaMb) && Number.isFinite(usedMb) && quotaMb >= MIN_QUOTA_MB && usedMb >= 0;
  const ratio = valid && quotaMb > 0 ? usedMb / quotaMb : 0;
  return {
    valid,
    alert: valid && ratio >= 0.85,
    blocked: valid && ratio >= 1,
    percent: Math.round(ratio * 100),
  };
}

/** Validación pura del campo de cuota, reutilizable por UI y pruebas. */
export function validateQuotaInput(raw: string): TranslationKey | null {
  if (raw.trim() === "") {
    return "settings.system.quota.invalid";
  }
  const quota = Number(raw);
  if (!Number.isFinite(quota)) {
    return "settings.system.quota.invalid";
  }
  if (quota < MIN_QUOTA_MB) {
    return "settings.system.quota.min";
  }
  return null;
}

export function SystemTab() {
  const { t } = useI18n();
  const settingsQuery = useSystemSettings();
  // `A07`: el uso real llega del endpoint de cuota (común a `admin` y `user`);
  // `settings/system` se conserva solo para la configuración del sistema.
  const quotaQuery = useQuota();
  const updateSettings = useUpdateSystemSettings();
  const backup = useBackup();

  const usedMb = quotaQuery.data?.used_mb ?? 0;

  const [storagePath, setStoragePath] = useState("");
  const [quotaInput, setQuotaInput] = useState("");
  const [formError, setFormError] = useState<TranslationKey | null>(null);
  const [saved, setSaved] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [backupResult, setBackupResult] = useState<BackupArtifact | null>(null);
  const dialogRef = useRef<HTMLDivElement>(null);

  const settings = settingsQuery.data;

  useEffect(() => {
    if (!settings) {
      return;
    }
    setStoragePath(settings.storage_path);
    setQuotaInput(String(settings.quota_mb));
  }, [settings]);

  useFocusTrap({
    active: confirmOpen,
    containerRef: dialogRef,
    onClose: () => setConfirmOpen(false),
  });

  if (settingsQuery.isPending) {
    return (
      <section className="panel settings-panel-content">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (settingsQuery.isError || !settings) {
    return (
      <section className="panel settings-panel-content">
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      </section>
    );
  }

  const status = quotaStatus(Number(quotaInput), usedMb);

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(false);

    const validationError = validateQuotaInput(quotaInput);
    if (validationError) {
      setFormError(validationError);
      return;
    }
    const quota = Number(quotaInput);

    setFormError(null);
    const payload: SystemSettingsUpdate = {
      storage_path: storagePath.trim(),
      quota_mb: quota,
    };
    try {
      await updateSettings.mutateAsync(payload);
      setSaved(true);
    } catch {
      setFormError("settings.system.saveError");
    }
  }

  async function handleBackupConfirm() {
    try {
      const result = (await backup.mutateAsync({})) as unknown as BackupArtifact;
      setBackupResult(result);
      setFormError(null);
    } catch {
      setFormError("settings.system.backup.error");
    } finally {
      setConfirmOpen(false);
    }
  }

  const llmStatus = t(llmStatusKey(settings));

  return (
    <section className="panel settings-panel-content">
      <h2>{t("settings.system.title")}</h2>

      <form className="settings-system-form" onSubmit={handleSave} noValidate>
        <div className="field">
          <label htmlFor="settings-storage-path">{t("settings.system.storagePath")}</label>
          <input
            id="settings-storage-path"
            value={storagePath}
            onChange={(event) => setStoragePath(event.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="settings-quota">{t("settings.system.quota")}</label>
          <input
            id="settings-quota"
            type="number"
            min={MIN_QUOTA_MB}
            step={1}
            value={quotaInput}
            onChange={(event) => setQuotaInput(event.target.value)}
          />
          <span className="field-hint">
            {t("settings.system.quota.reserveNote", { reserve: RESERVE_GB })}
          </span>
        </div>

        {status.blocked ? (
          <p className="quota-blocked" role="alert">
            {t("quota.blocked")}
          </p>
        ) : status.alert ? (
          <p className="quota-warning" role="status">
            {t("quota.alert")}
          </p>
        ) : null}

        {formError ? (
          <p className="form-error" role="alert">
            {t(formError)}
          </p>
        ) : null}
        {saved ? (
          <p className="form-success" role="status">
            {t("settings.system.saved")}
          </p>
        ) : null}

        <div className="form-actions">
          <button className="button-primary" type="submit" disabled={updateSettings.isPending}>
            {updateSettings.isPending ? t("settings.system.saving") : t("settings.system.save")}
          </button>
        </div>
      </form>

      <section className="settings-subsection" aria-labelledby="settings-llm-heading">
        <h3 id="settings-llm-heading">{t("settings.system.llm.title")}</h3>
        <dl className="settings-readonly">
          <dt>{t("settings.system.llm.status")}</dt>
          <dd>{llmStatus}</dd>
        </dl>
        <p className="notice" role="note">
          {t("settings.system.llm.readonly")}
        </p>
      </section>

      <section className="settings-subsection" aria-labelledby="settings-backup-heading">
        <h3 id="settings-backup-heading">{t("settings.system.backup.title")}</h3>
        <p>{t("settings.system.backup.description")}</p>

        <div className="form-actions">
          <button
            className="button-secondary"
            type="button"
            onClick={() => setConfirmOpen(true)}
          >
            {t("settings.system.backup.action")}
          </button>
        </div>

        {backupResult ? (
          <div className="form-success" role="status">
            <p>
              {t("settings.system.backup.success", {
                id: backupResult.backup_id,
                integrity: backupResult.integrity_verified
                  ? t("common.yes")
                  : t("common.no"),
              })}
            </p>
            <p className="cell-secondary">
              {t("settings.system.backup.sha256", {
                sha: backupResult.sha256.slice(0, 16),
              })}
            </p>
          </div>
        ) : null}

        {confirmOpen ? (
          <div className="dialog-backdrop">
            <div
              className="dialog"
              role="dialog"
              aria-modal="true"
              aria-labelledby="settings-backup-dialog-title"
              tabIndex={-1}
              ref={dialogRef}
            >
              <h3 id="settings-backup-dialog-title">
                {t("settings.system.backup.confirmTitle")}
              </h3>
              <p>{t("settings.system.backup.confirmDescription")}</p>
              <div className="form-actions">
                <button
                  className="button-primary"
                  type="button"
                  disabled={backup.isPending}
                  onClick={() => {
                    void handleBackupConfirm();
                  }}
                >
                  {backup.isPending
                    ? t("settings.system.backup.starting")
                    : t("common.confirm")}
                </button>
                <button
                  className="button-secondary"
                  type="button"
                  onClick={() => setConfirmOpen(false)}
                >
                  {t("common.cancel")}
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </section>
    </section>
  );
}
