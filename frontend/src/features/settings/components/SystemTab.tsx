/**
 * Administración del sistema (RF-09 / RF-12 / RF-07 / `IMP13-T02`).
 *
 * `CA-02`: el panel «Proveedor LLM» no se expone (adaptadores apagados en
 * backend bajo `G-5`). `CA-03`: respaldo real en `<storage_path>/.backups/`
 * (crear, listar y descargar) y recuperación verificada solo para `admin`
 * (por nombre local o `.zip`, con confirmación y respaldo preventivo).
 *
 * `IMP14-T02` (`CA-03`): el Respaldo declara que incluye la BD operativa y los
 * originales sin configuraciones locales; la Recuperación exige un diálogo de
 * advertencia destacado con la sobreescritura explícita.
 */

import { AlertTriangle } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import {
  useBackup,
  useBackups,
  useDownloadBackup,
  usePickFolder,
  useQuota,
  useRestoreBackup,
  useSystemSettings,
  useUpdateSystemSettings,
} from "../../../shared/api/hooks";
import { ApiError } from "../../../shared/api/client";
import type {
  BackupArtifact,
  BackupResponse,
  RestoreResponse,
  SystemSettingsUpdate,
} from "../../../shared/api/v1-planned-types";
import { canManageSystem } from "../../../shared/domain/rbac";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";
import { formatUploadedAt } from "../../../shared/ui/timestamp";
import { useAuth } from "../../auth/AuthProvider";

export const MIN_QUOTA_MB = 512;
export const RESERVE_GB = 2;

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

/** `CA-03`: ubicación visible de los respaldos, sin inventar rutas del host. */
export function backupsLocation(storagePath: string): string {
  const base = storagePath.trim().replace(/[\\/]+$/, "");
  return `${base}/.backups/`;
}

const SIZE_UNITS = ["B", "KB", "MB", "GB", "TB"] as const;

/** `CA-03`: tamaño legible con el separador decimal del idioma. */
export function formatFileSize(bytes: number, locale: string = "es"): string {
  if (!Number.isFinite(bytes) || bytes < 0) {
    return "—";
  }
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < SIZE_UNITS.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const formatted =
    unit === 0
      ? new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(Math.round(value))
      : new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value);
  return `${formatted} ${SIZE_UNITS[unit]}`;
}

/**
 * `CA-03`: código estable de error de recuperación a partir del estado HTTP.
 * 401/403/409/422 (y 404) tienen mensaje propio; el resto cae al genérico.
 */
export function restoreErrorKey(error: unknown): TranslationKey {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 401:
        return "settings.system.restore.error.unauthorized";
      case 403:
        return "settings.system.restore.error.forbidden";
      case 409:
        return "settings.system.restore.error.integrity";
      case 422:
        return "settings.system.restore.error.invalid";
      case 404:
        return "settings.system.restore.error.notFound";
      default:
        break;
    }
  }
  return "settings.system.restore.error";
}

type RestoreSource = "local" | "upload";

/**
 * `IMP16-T01` (`CA-03`): comparación tolerante de carpetas elegidas (sin
 * separador final y sin distinguir mayúsculas, como el sistema de archivos
 * local). Nunca se expone fuera de la vista ni se registra.
 */
export function sameFolder(left: string, right: string): boolean {
  const normalize = (value: string) => value.trim().replace(/[\\/]+$/, "").toLowerCase();
  return normalize(left) !== "" && normalize(left) === normalize(right);
}

/** Motivo visible del picker de carpeta de la ruta de almacenamiento. */
type StoragePickNotice = "unsupported" | "same" | "error" | null;

export function SystemTab() {
  const { t, locale } = useI18n();
  const { user } = useAuth();
  const canRestore = canManageSystem(user);
  const settingsQuery = useSystemSettings();
  // `A07`: el uso real llega del endpoint de cuota (común a `admin` y `user`);
  // `settings/system` se conserva solo para la configuración del sistema.
  const quotaQuery = useQuota();
  const updateSettings = useUpdateSystemSettings();
  const backup = useBackup();
  const backups = useBackups(canRestore);
  const downloadBackup = useDownloadBackup();
  const restoreBackup = useRestoreBackup();
  const pickFolder = usePickFolder();

  const usedMb = quotaQuery.data?.used_mb ?? 0;

  const [storagePath, setStoragePath] = useState("");
  const [quotaInput, setQuotaInput] = useState("");
  const [formError, setFormError] = useState<TranslationKey | null>(null);
  const [saved, setSaved] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [backupResult, setBackupResult] = useState<BackupResponse | null>(null);
  const [downloaded, setDownloaded] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<TranslationKey | null>(null);
  const [restoreSource, setRestoreSource] = useState<RestoreSource>("local");
  const [selectedBackup, setSelectedBackup] = useState("");
  const [restoreFile, setRestoreFile] = useState<File | null>(null);
  const [restoreConfirmOpen, setRestoreConfirmOpen] = useState(false);
  const [restoreResult, setRestoreResult] = useState<RestoreResponse | null>(null);
  const [restoreError, setRestoreError] = useState<TranslationKey | null>(null);
  // `IMP16-T01` (`CA-03`): la ruta de almacenamiento solo cambia por picker + confirmación.
  const [storageNotice, setStorageNotice] = useState<StoragePickNotice>(null);
  const [pendingStoragePath, setPendingStoragePath] = useState<string | null>(null);
  const [storageConfirmOpen, setStorageConfirmOpen] = useState(false);
  const [storageSaveError, setStorageSaveError] = useState<TranslationKey | null>(null);
  const [storageSaved, setStorageSaved] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const restoreDialogRef = useRef<HTMLDivElement>(null);
  const storageDialogRef = useRef<HTMLDivElement>(null);

  const settings = settingsQuery.data;
  const backupItems: BackupArtifact[] = backups.data?.backups ?? [];
  const selectedArtifact =
    backupItems.find((artifact) => artifact.filename === selectedBackup) ?? null;
  const chosenRestore =
    restoreSource === "local"
      ? selectedArtifact
        ? { name: selectedArtifact.filename, size: selectedArtifact.size_bytes }
        : null
      : restoreFile
        ? { name: restoreFile.name, size: restoreFile.size }
        : null;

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

  useFocusTrap({
    active: restoreConfirmOpen,
    containerRef: restoreDialogRef,
    onClose: () => setRestoreConfirmOpen(false),
  });

  useFocusTrap({
    active: storageConfirmOpen,
    containerRef: storageDialogRef,
    onClose: closeStorageDialog,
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
  const location = backupsLocation(settings.storage_path);
  // Cuota vigente capturada tras validar `settings` (se conserva en el diálogo).
  const currentQuotaMb = settings.quota_mb;
  const downloadingFilename = downloadBackup.isPending
    ? downloadBackup.variables
    : undefined;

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

  /**
   * `CA-03`: abre el picker nativo. Sin entorno gráfico (`supported:false`) se
   * avisa y el campo sigue de solo lectura; nunca se habilita escritura libre.
   */
  async function handlePickStorageFolder() {
    setStorageSaved(false);
    setStorageSaveError(null);
    setStorageNotice(null);
    try {
      const result = await pickFolder.mutateAsync();
      if (!result.supported) {
        setStorageNotice("unsupported");
        return;
      }
      if (result.cancelled || !result.folder_path) {
        return;
      }
      if (sameFolder(result.folder_path, storagePath)) {
        setStorageNotice("same");
        return;
      }
      setPendingStoragePath(result.folder_path);
      setStorageConfirmOpen(true);
    } catch {
      setStorageNotice("error");
    }
  }

  function closeStorageDialog() {
    if (updateSettings.isPending) {
      return;
    }
    setStorageConfirmOpen(false);
    setPendingStoragePath(null);
    setStorageSaveError(null);
  }

  /** `CA-03`: confirma el cambio conservando la cuota vigente y refresca la vista. */
  async function handleStorageConfirm() {
    if (!pendingStoragePath) {
      return;
    }
    const quota = validateQuotaInput(quotaInput) === null ? Number(quotaInput) : currentQuotaMb;
    setStorageSaveError(null);
    setStorageSaved(false);
    try {
      await updateSettings.mutateAsync({
        storage_path: pendingStoragePath,
        quota_mb: quota,
      });
      setStoragePath(pendingStoragePath);
      setStorageConfirmOpen(false);
      setPendingStoragePath(null);
      setStorageNotice(null);
      setStorageSaved(true);
    } catch {
      // El diálogo permanece abierto para reintentar o cancelar.
      setStorageSaveError("settings.system.storagePath.saveError");
    }
  }

  async function handleBackupConfirm() {
    try {
      const result = await backup.mutateAsync({});
      setBackupResult(result);
      setFormError(null);
      await backups.refetch();
    } catch {
      setFormError("settings.system.backup.error");
    } finally {
      setConfirmOpen(false);
    }
  }

  async function handleDownload(filename: string) {
    setDownloaded(null);
    setDownloadError(null);
    try {
      const result = await downloadBackup.mutateAsync(filename);
      setDownloaded(result.filename);
    } catch {
      setDownloadError("settings.system.backup.list.downloadError");
    }
  }

  async function handleRestoreConfirm() {
    setRestoreError(null);
    try {
      const result =
        restoreSource === "local"
          ? selectedBackup
            ? await restoreBackup.mutateAsync({ backupName: selectedBackup })
            : null
          : restoreFile
            ? await restoreBackup.mutateAsync({ file: restoreFile })
            : null;
      if (!result) {
        return;
      }
      setRestoreResult(result);
      setSelectedBackup("");
      setRestoreFile(null);
      await backups.refetch();
    } catch (error) {
      setRestoreError(restoreErrorKey(error));
    } finally {
      setRestoreConfirmOpen(false);
    }
  }

  return (
    <section className="panel settings-panel-content">
      <h2>{t("settings.system.title")}</h2>

      <form className="settings-system-form" onSubmit={handleSave} noValidate>
        <div className="field">
          <label htmlFor="settings-storage-path">{t("settings.system.storagePath")}</label>
          {/* `CA-03`: solo lectura; el cambio pasa por el picker + confirmación. */}
          <div className="readonly-field-row">
            <input
              id="settings-storage-path"
              className="input-readonly"
              value={storagePath}
              readOnly
              aria-readonly="true"
              aria-describedby="settings-storage-path-hint"
            />
            <button
              className="button-secondary"
              type="button"
              data-testid="settings-storage-change"
              disabled={pickFolder.isPending}
              aria-busy={pickFolder.isPending}
              onClick={() => {
                void handlePickStorageFolder();
              }}
            >
              {pickFolder.isPending
                ? t("settings.system.storagePath.opening")
                : t("settings.system.storagePath.change")}
            </button>
          </div>
          <span id="settings-storage-path-hint" className="field-hint">
            {t("settings.system.storagePath.hint")}
          </span>
          {storageNotice === "unsupported" ? (
            <p
              className="field-hint"
              role="status"
              data-testid="settings-storage-unsupported"
            >
              {t("settings.system.storagePath.unsupported")}
            </p>
          ) : null}
          {storageNotice === "same" ? (
            <p className="field-hint" role="status" data-testid="settings-storage-same">
              {t("settings.system.storagePath.same")}
            </p>
          ) : null}
          {storageNotice === "error" ? (
            <p className="form-error" role="alert" data-testid="settings-storage-error">
              {t("settings.system.storagePath.error")}
            </p>
          ) : null}
          {storageSaved ? (
            <p className="form-success" role="status" data-testid="settings-storage-saved">
              {t("settings.system.storagePath.saved")}
            </p>
          ) : null}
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

      {storageConfirmOpen && pendingStoragePath ? (
        <div className="dialog-backdrop">
          <div
            className="dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="settings-storage-dialog-title"
            aria-describedby="settings-storage-dialog-description"
            tabIndex={-1}
            ref={storageDialogRef}
            data-testid="settings-storage-dialog"
          >
            <h3 id="settings-storage-dialog-title">
              {t("settings.system.storagePath.confirmTitle")}
            </h3>
            <p id="settings-storage-dialog-description">
              {t("settings.system.storagePath.confirmDescription")}
            </p>
            <dl className="settings-path-compare">
              <div>
                <dt>{t("settings.system.storagePath.current")}</dt>
                <dd className="cell-monospace">{storagePath}</dd>
              </div>
              <div>
                <dt>{t("settings.system.storagePath.new")}</dt>
                <dd className="cell-monospace">{pendingStoragePath}</dd>
              </div>
            </dl>
            {storageSaveError ? (
              <p className="form-error" role="alert">
                {t(storageSaveError)}
              </p>
            ) : null}
            <div className="form-actions">
              <button
                className="button-secondary"
                type="button"
                disabled={updateSettings.isPending}
                onClick={closeStorageDialog}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button-primary"
                type="button"
                disabled={updateSettings.isPending}
                aria-busy={updateSettings.isPending}
                onClick={() => {
                  void handleStorageConfirm();
                }}
              >
                {t("settings.system.storagePath.confirmAction")}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <section className="settings-subsection" aria-labelledby="settings-backup-heading">
        <h3 id="settings-backup-heading">{t("settings.system.backup.title")}</h3>
        <p>{t("settings.system.backup.description")}</p>
        <p className="cell-secondary">{t("settings.system.backup.excludes")}</p>
        <p className="settings-backup-location">
          {t("settings.system.backup.location")} <code className="cell-monospace">{location}</code>
        </p>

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

        {downloaded ? (
          <p className="form-success" role="status">
            {t("settings.system.backup.list.downloaded", { filename: downloaded })}
          </p>
        ) : null}
        {downloadError ? (
          <p className="form-error" role="alert">
            {t(downloadError)}
          </p>
        ) : null}

        <h4 className="backup-list-title">{t("settings.system.backup.list.title")}</h4>
        {backups.isPending ? (
          <p className="state-loading" role="status">
            {t("settings.system.backup.list.loading")}
          </p>
        ) : backups.isError ? (
          <p className="form-error" role="alert">
            {t("settings.system.backup.list.error")}
          </p>
        ) : backupItems.length === 0 ? (
          <p className="cell-secondary">{t("settings.system.backup.list.empty")}</p>
        ) : (
          <ul className="backup-list" data-testid="settings-backups">
            {backupItems.map((artifact) => {
              const date = formatUploadedAt(artifact.created_at) ?? artifact.created_at;
              const pending = downloadingFilename === artifact.filename;
              return (
                <li className="backup-row" key={artifact.filename}>
                  <div className="backup-meta">
                    <span className="backup-name cell-monospace">{artifact.filename}</span>
                    <span className="cell-secondary">
                      {date} · {formatFileSize(artifact.size_bytes, locale)}
                    </span>
                  </div>
                  <button
                    type="button"
                    className="button-secondary button-compact"
                    aria-label={t("settings.system.backup.list.downloadAria", {
                      filename: artifact.filename,
                    })}
                    disabled={downloadBackup.isPending}
                    aria-busy={pending}
                    onClick={() => {
                      void handleDownload(artifact.filename);
                    }}
                  >
                    {pending
                      ? t("settings.system.backup.list.downloading")
                      : t("settings.system.backup.list.download")}
                  </button>
                </li>
              );
            })}
          </ul>
        )}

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

      {canRestore ? (
        <section
          className="settings-subsection"
          aria-labelledby="settings-restore-heading"
          data-testid="settings-restore-section"
        >
          <h3 id="settings-restore-heading">{t("settings.system.restore.title")}</h3>
          <p>{t("settings.system.restore.description")}</p>

          <fieldset className="restore-source">
            <legend>{t("settings.system.restore.source.legend")}</legend>
            <label className="inline-check">
              <input
                type="radio"
                name="restore-source"
                value="local"
                checked={restoreSource === "local"}
                onChange={() => setRestoreSource("local")}
              />
              {t("settings.system.restore.source.local")}
            </label>
            <label className="inline-check">
              <input
                type="radio"
                name="restore-source"
                value="upload"
                checked={restoreSource === "upload"}
                onChange={() => setRestoreSource("upload")}
              />
              {t("settings.system.restore.source.upload")}
            </label>
          </fieldset>

          {restoreSource === "local" ? (
            <div className="field">
              <label htmlFor="settings-restore-backup">
                {t("settings.system.restore.local.label")}
              </label>
              <select
                id="settings-restore-backup"
                value={selectedBackup}
                onChange={(event) => setSelectedBackup(event.target.value)}
                disabled={backupItems.length === 0}
              >
                <option value="">
                  {backupItems.length === 0
                    ? t("settings.system.restore.local.empty")
                    : t("settings.system.restore.local.placeholder")}
                </option>
                {backupItems.map((artifact) => (
                  <option key={artifact.filename} value={artifact.filename}>
                    {artifact.filename} ·{" "}
                    {formatUploadedAt(artifact.created_at) ?? artifact.created_at} ·{" "}
                    {formatFileSize(artifact.size_bytes, locale)}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="field">
              <label htmlFor="settings-restore-file">
                {t("settings.system.restore.file.label")}
              </label>
              <input
                id="settings-restore-file"
                type="file"
                accept=".zip,application/zip"
                data-testid="settings-restore-file"
                onChange={(event) => {
                  setRestoreFile(event.target.files?.[0] ?? null);
                }}
              />
            </div>
          )}

          {chosenRestore ? (
            <p className="restore-selected" data-testid="restore-selected">
              {t("settings.system.restore.selected", {
                name: chosenRestore.name,
                size: formatFileSize(chosenRestore.size, locale),
              })}
            </p>
          ) : (
            <p className="field-hint">{t("settings.system.restore.none")}</p>
          )}

          <div className="form-actions">
            <button
              type="button"
              className="button-danger"
              disabled={!chosenRestore || restoreBackup.isPending}
              onClick={() => setRestoreConfirmOpen(true)}
            >
              {t("settings.system.restore.action")}
            </button>
          </div>

          {restoreError ? (
            <p className="form-error" role="alert">
              {t(restoreError)}
            </p>
          ) : null}

          {restoreResult ? (
            <div className="form-success" role="status">
              <p>
                {restoreResult.pre_restore_backup?.startsWith(".pre-restore")
                  ? t("settings.system.restore.success.preRestoreInternal", {
                      documents: restoreResult.restored_documents,
                      receipts: restoreResult.restored_receipts,
                    })
                  : restoreResult.pre_restore_backup
                    ? t("settings.system.restore.success", {
                        documents: restoreResult.restored_documents,
                        receipts: restoreResult.restored_receipts,
                        backup: restoreResult.pre_restore_backup,
                      })
                    : t("settings.system.restore.success.cleaned", {
                        documents: restoreResult.restored_documents,
                        receipts: restoreResult.restored_receipts,
                      })}
              </p>
              <p>{t("settings.system.restore.changed")}</p>
            </div>
          ) : null}

          {restoreConfirmOpen ? (
            <div className="dialog-backdrop">
              <div
                className="dialog dialog-wide"
                role="dialog"
                aria-modal="true"
                aria-labelledby="settings-restore-dialog-title"
                aria-describedby="settings-restore-dialog-description settings-restore-dialog-consequences settings-restore-dialog-question"
                tabIndex={-1}
                ref={restoreDialogRef}
              >
                <h3 id="settings-restore-dialog-title">
                  {t("settings.system.restore.confirmTitle")}
                </h3>
                <div
                  className="restore-warning"
                  data-testid="restore-overwrite-warning"
                >
                  <p className="restore-warning-title">
                    <AlertTriangle aria-hidden="true" size={18} />
                    <span>{t("settings.system.restore.warningTitle")}</span>
                  </p>
                  <p id="settings-restore-dialog-description">
                    {t("settings.system.restore.confirmDescription")}
                  </p>
                  <ul id="settings-restore-dialog-consequences" className="restore-warning-list">
                    <li>{t("settings.system.restore.confirmKeepSettings")}</li>
                    <li>{t("settings.system.restore.confirmPreventive")}</li>
                  </ul>
                </div>
                {chosenRestore ? (
                  <p className="restore-selected">
                    {t("settings.system.restore.selected", {
                      name: chosenRestore.name,
                      size: formatFileSize(chosenRestore.size, locale),
                    })}
                  </p>
                ) : null}
                <p id="settings-restore-dialog-question" className="restore-question">
                  {t("settings.system.restore.confirmQuestion")}
                </p>
                <div className="form-actions">
                  <button
                    className="button-secondary"
                    type="button"
                    onClick={() => setRestoreConfirmOpen(false)}
                  >
                    {t("common.cancel")}
                  </button>
                  <button
                    className="button-danger"
                    type="button"
                    disabled={restoreBackup.isPending}
                    onClick={() => {
                      void handleRestoreConfirm();
                    }}
                  >
                    {restoreBackup.isPending
                      ? t("settings.system.restore.starting")
                      : t("settings.system.restore.confirmAction")}
                  </button>
                </div>
              </div>
            </div>
          ) : null}
        </section>
      ) : null}
    </section>
  );
}
