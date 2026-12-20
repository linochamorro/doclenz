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
import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { flushSync } from "react-dom";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import {
  useApplyUpdate,
  useBackup,
  useBackups,
  useDeleteBackup,
  useDownloadBackup,
  useInspectUpdate,
  usePickFolder,
  useQuota,
  useRestoreBackup,
  useSystemSettings,
  useUpdateStatus,
  useUpdateSystemSettings,
  requestHealthRefresh,
} from "../../../shared/api/hooks";
import { API_BASE, ApiError } from "../../../shared/api/client";
import type {
  BackupArtifact,
  BackupResponse,
  RestoreResponse,
  SystemSettingsUpdate,
  UpdateInspectionResponse,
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

/**
 * `IMP20-T02` (`CA-01`): código estable de error al eliminar un respaldo.
 * 401/403/404/422 tienen mensaje propio; el resto cae al genérico.
 */
export function deleteBackupErrorKey(error: unknown): TranslationKey {
  if (error instanceof ApiError) {
    if (error.code === "INVALID_BACKUP_NAME") {
      return "settings.system.backup.list.deleteError.invalid";
    }
    if (error.code === "BACKUP_NOT_FOUND") {
      return "settings.system.backup.list.deleteError.notFound";
    }
    switch (error.status) {
      case 401:
        return "settings.system.backup.list.deleteError.unauthorized";
      case 403:
        return "settings.system.backup.list.deleteError.forbidden";
      case 404:
        return "settings.system.backup.list.deleteError.notFound";
      case 422:
        return "settings.system.backup.list.deleteError.invalid";
      default:
        break;
    }
  }
  return "settings.system.backup.list.deleteError";
}

/**
 * `IMP20-T02` (`CA-04`): traduce los códigos estables del actualizador a
 * claves i18n ES/EN. Nunca muestra `str(exc)` ni rutas del host.
 */
export function updateErrorKey(error: unknown): TranslationKey {
  if (error instanceof ApiError) {
    switch (error.code) {
      case "INVALID_UPDATE_ARCHIVE":
        return "settings.system.update.error.invalidArchive";
      case "UPDATE_MANIFEST_INVALID":
        return "settings.system.update.error.manifestInvalid";
      case "UPDATE_HASH_MISMATCH":
        return "settings.system.update.error.hashMismatch";
      case "UPDATE_PROTECTED_PATH":
        return "settings.system.update.error.protectedPath";
      case "UPDATE_TOO_LARGE":
        return "settings.system.update.error.tooLarge";
      case "UPDATE_CONFIRMATION_REQUIRED":
        return "settings.system.update.error.confirmationRequired";
      default:
        break;
    }
    switch (error.status) {
      case 401:
        return "settings.system.update.error.unauthorized";
      case 403:
        return "settings.system.update.error.forbidden";
      case 413:
        return "settings.system.update.error.tooLarge";
      case 422:
        return "settings.system.update.error.invalid";
      default:
        break;
    }
  }
  return "settings.system.update.error.generic";
}

/** Nombre visible de un `.zip` de actualización: solo el basamento, sin rutas ni controles. */
export function sanitizeUpdateFilename(name: string): string {
  const printable = Array.from(name)
    .filter((char) => {
      const code = char.charCodeAt(0);
      return code >= 32 && code !== 127;
    })
    .join("");
  const base = printable.split(/[\\/]/).pop()?.trim() ?? "";
  if (base === "" || base === "." || base === "..") {
    return "actualizacion.zip";
  }
  return base;
}

/** Versión visible con prefijo `v` (idempotente si ya lo trae). */
export function formatVersion(version: string): string {
  const clean = version.trim();
  if (clean === "") {
    return "v—";
  }
  return /^v/i.test(clean) ? clean : `v${clean}`;
}

/**
 * `IMP25-T01` (`CA-03`): aviso pendiente de actualización aplicada que
 * sobrevive a la recarga automática del navegador (`sessionStorage`).
 */
export const UPDATE_APPLIED_NOTICE_KEY = "doclenz.updateAppliedNotice.v1";

/** Guarda la versión aplicada de forma tolerante a errores y SSR. */
export function saveUpdateAppliedNotice(version: string): void {
  const clean = version.trim();
  if (clean === "" || typeof sessionStorage === "undefined") {
    return;
  }
  try {
    sessionStorage.setItem(UPDATE_APPLIED_NOTICE_KEY, clean);
  } catch {
    // Sin storage el aviso simplemente no sobrevive a la recarga.
  }
}

/** Elimina el aviso pendiente de forma tolerante a errores y SSR. */
export function clearUpdateAppliedNotice(): void {
  if (typeof sessionStorage === "undefined") {
    return;
  }
  try {
    sessionStorage.removeItem(UPDATE_APPLIED_NOTICE_KEY);
  } catch {
    // Sin storage no hay nada que limpiar.
  }
}

/**
 * Lee y elimina una sola vez el aviso pendiente. Un valor vacío o corrupto se
 * consume igualmente y devuelve `null`.
 */
export function consumeUpdateAppliedNotice(): string | null {
  if (typeof sessionStorage === "undefined") {
    return null;
  }
  let raw: string | null;
  try {
    raw = sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY);
  } catch {
    return null;
  }
  if (raw === null) {
    return null;
  }
  clearUpdateAppliedNotice();
  const trimmed = raw.trim();
  if (trimmed === "") {
    return null;
  }
  if (trimmed.startsWith("{")) {
    try {
      const parsed = JSON.parse(trimmed) as { version?: unknown } | null;
      if (
        parsed !== null &&
        typeof parsed === "object" &&
        typeof parsed.version === "string" &&
        parsed.version.trim() !== ""
      ) {
        return parsed.version.trim();
      }
    } catch {
      return null;
    }
    return null;
  }
  return trimmed;
}

/** Recarga real del navegador; inyectable en pruebas unitarias. */
function reloadBrowserPage(): void {
  if (typeof window !== "undefined") {
    window.location.reload();
  }
}

export interface SystemTabProps {
  /** `IMP25-T01` (`CA-03`): recarga automática tras completar la actualización. */
  reload?: () => void;
}

/**
 * `IMP22-T02` (`CA-01`): ventana de ~90 s con intervalo de 1.5 s (60 intentos).
 * Los fallos transitorios de red durante el reinicio no abortan el sondeo: el
 * timeout solo se declara al agotar los intentos.
 */
export const UPDATE_HEALTH_POLL_INTERVAL_MS = 1500;
export const UPDATE_HEALTH_POLL_MAX_ATTEMPTS = 60;

/** `IMP24-T02` (`CA-01`): etapas visibles del progreso aproximado de actualización. */
export type UpdateProgressStage = "validating" | "applying" | "waiting" | "completed";

export interface UpdateProgressState {
  percent: number;
  stage: UpdateProgressStage;
}

/**
 * `IMP24-T02` (`CA-01`): porcentaje aproximado del sondeo de reconexión.
 * Primer intento 45 %, último intento 90 %, monótono y acotado.
 */
export function updateProgressPercentForAttempt(attempts: number): number {
  if (!Number.isFinite(attempts)) {
    return 45;
  }
  const bounded = Math.min(
    Math.max(Math.floor(attempts), 1),
    UPDATE_HEALTH_POLL_MAX_ATTEMPTS,
  );
  const span = Math.max(1, UPDATE_HEALTH_POLL_MAX_ATTEMPTS - 1);
  return Math.min(90, 45 + Math.floor(((bounded - 1) * 45) / span));
}

/** Sonda pública de salud usada tras reiniciar el servicio. */
export async function probeUpdateHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE}/health`, { credentials: "include" });
    return response.ok;
  } catch {
    return false;
  }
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

export function SystemTab({ reload = reloadBrowserPage }: SystemTabProps = {}) {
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
  const deleteBackup = useDeleteBackup();
  const pickFolder = usePickFolder();
  const statusQuery = useUpdateStatus(canRestore);
  const inspectUpdate = useInspectUpdate();
  const applyUpdate = useApplyUpdate();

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
  // `IMP20-T02` (`CA-01`): confirmación y estado del borrado de respaldos.
  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);
  const [deletingFilename, setDeletingFilename] = useState<string | null>(null);
  const [deleted, setDeleted] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<TranslationKey | null>(null);
  // `IMP20-T02` (`CA-04`): selección, inspección, aplicación y reinicio.
  const [updateFile, setUpdateFile] = useState<File | null>(null);
  const [inspection, setInspection] = useState<UpdateInspectionResponse | null>(null);
  const [inspecting, setInspecting] = useState(false);
  const [inspectError, setInspectError] = useState<TranslationKey | null>(null);
  const [applyConfirmOpen, setApplyConfirmOpen] = useState(false);
  const [applying, setApplying] = useState(false);
  const [applyError, setApplyError] = useState<TranslationKey | null>(null);
  const [appliedVersion, setAppliedVersion] = useState<string | null>(null);
  const [restarting, setRestarting] = useState(false);
  const [restartTargetVersion, setRestartTargetVersion] = useState<string | null>(null);
  const [updateProgress, setUpdateProgress] = useState<UpdateProgressState | null>(null);
  const [statusVersion, setStatusVersion] = useState<string | null>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const restoreDialogRef = useRef<HTMLDivElement>(null);
  const storageDialogRef = useRef<HTMLDivElement>(null);
  const deleteDialogRef = useRef<HTMLDivElement>(null);
  const updateDialogRef = useRef<HTMLDivElement>(null);
  const updateFileInputRef = useRef<HTMLInputElement>(null);
  const inspectRequestRef = useRef(0);
  const statusQueryRef = useRef(statusQuery);
  statusQueryRef.current = statusQuery;
  const refetchStatusRef = useRef<() => Promise<string | null>>(async () => null);
  refetchStatusRef.current = refetchStatusAndSync;
  const reloadRef = useRef(reload);
  reloadRef.current = reload;
  const reloadDispatchedRef = useRef(false);

  // `IMP25-T01` (`CA-03`): tras la recarga automática consume una sola vez el
  // aviso pendiente y restaura el banner de versión aplicada.
  useEffect(() => {
    const pendingVersion = consumeUpdateAppliedNotice();
    if (pendingVersion !== null) {
      setAppliedVersion((current) => current ?? pendingVersion);
    }
  }, []);

  function notifyUpdateAppliedAndReload(version: string): void {
    if (reloadDispatchedRef.current) {
      return;
    }
    reloadDispatchedRef.current = true;
    saveUpdateAppliedNotice(version);
    reloadRef.current();
  }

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

  useEffect(() => {
    const current = statusQuery.data?.current_version;
    if (current !== undefined) {
      setStatusVersion(current);
    }
  }, [statusQuery.data?.current_version]);

  // `IMP20-T02` (`CA-04` / Loop 2 `L05`) + `IMP22-T02` (`CA-01`): tras
  // `restarting`, espera al cierre limpio y sondea `/api/v1/health` cada
  // 1.5 s (máx. 60 intentos ≈ 90 s). Un `fetch` rechazado o un error de red
  // transitorio no marca error: se sigue sondeando hasta el máximo. Un 200
  // puede venir todavía del proceso anterior: solo se declara aplicada la
  // actualización cuando el `update/status` reconsultado devuelve la versión
  // objetivo; entonces se invalida `keys.health` para refrescar el Footer.
  // Cualquier desmontaje o cambio cancela el temporizador.
  useEffect(() => {
    if (!restarting) {
      return;
    }
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let attempts = 0;
    const tick = async () => {
      attempts += 1;
      setUpdateProgress((current) =>
        current?.stage === "completed"
          ? current
          : { percent: updateProgressPercentForAttempt(attempts), stage: "waiting" },
      );
      const healthy = await probeUpdateHealth();
      if (cancelled) {
        return;
      }
      if (healthy) {
        const confirmedVersion = await refetchStatusRef.current();
        if (cancelled) {
          return;
        }
        const versionMatches =
          confirmedVersion !== null &&
          restartTargetVersion !== null &&
          formatVersion(confirmedVersion) === formatVersion(restartTargetVersion);
        if (versionMatches) {
          flushSync(() => {
            setRestarting(false);
            setUpdateProgress({ percent: 100, stage: "completed" });
          });
          flushSync(() => {
            setAppliedVersion((current) => current ?? restartTargetVersion);
          });
          requestHealthRefresh();
          if (restartTargetVersion !== null) {
            notifyUpdateAppliedAndReload(restartTargetVersion);
          }
          return;
        }
        // Health 200 pero el status aún no refleja la versión objetivo (o no
        // se pudo reconsultar): se sigue sondeando hasta el máximo de intentos.
      }
      if (attempts >= UPDATE_HEALTH_POLL_MAX_ATTEMPTS) {
        setRestarting(false);
        setUpdateProgress(null);
        setApplyError("settings.system.update.error.restartTimeout");
        return;
      }
      timer = setTimeout(() => {
        void tick();
      }, UPDATE_HEALTH_POLL_INTERVAL_MS);
    };
    timer = setTimeout(() => {
      void tick();
    }, UPDATE_HEALTH_POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      if (timer !== null) {
        clearTimeout(timer);
      }
    };
  }, [restarting, restartTargetVersion]);

  useFocusTrap({
    active: deleteTarget !== null,
    containerRef: deleteDialogRef,
    onClose: closeDeleteDialog,
  });

  useFocusTrap({
    active: applyConfirmOpen,
    containerRef: updateDialogRef,
    onClose: closeUpdateDialog,
  });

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

  /** `CA-01`: cierra el diálogo de borrado salvo que haya una petición en curso. */
  function closeDeleteDialog() {
    if (deletingFilename !== null) {
      return;
    }
    setDeleteTarget(null);
  }

  /** `CA-01`: confirma el borrado, refresca la lista y limpia la selección coincidente. */
  async function handleDeleteConfirm() {
    if (!deleteTarget || deletingFilename !== null) {
      return;
    }
    const target = deleteTarget;
    setDeletingFilename(target);
    setDeleteError(null);
    setDeleted(null);
    try {
      await deleteBackup.mutateAsync(target);
      if (selectedBackup === target) {
        setSelectedBackup("");
      }
      setDeleted(target);
      await backups.refetch();
    } catch (error) {
      setDeleteError(deleteBackupErrorKey(error));
    } finally {
      setDeletingFilename(null);
      setDeleteTarget(null);
    }
  }

  /** `CA-04`: cierra la confirmación de actualización salvo que se esté aplicando. */
  function closeUpdateDialog() {
    if (applying) {
      return;
    }
    setApplyConfirmOpen(false);
  }

  /**
   * `CA-04`: refresca el estado y devuelve la `current_version` reconsultada
   * (o `null` si no se pudo obtener) para que el polling verifique `L05`.
   */
  async function refetchStatusAndSync(): Promise<string | null> {
    try {
      const result = await statusQueryRef.current.refetch();
      const nextVersion = result?.data?.current_version;
      if (nextVersion) {
        setStatusVersion(nextVersion);
        return nextVersion;
      }
      return null;
    } catch {
      // Se conserva la última versión confirmada.
      return null;
    }
  }

  /** `CA-04`: inspecciona el `.zip` elegido, descartando respuestas obsoletas. */
  async function handleUpdateFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    const requestId = inspectRequestRef.current + 1;
    inspectRequestRef.current = requestId;
    setUpdateFile(file);
    setInspection(null);
    setInspectError(null);
    setApplyError(null);
    setAppliedVersion(null);
    setUpdateProgress(null);
    reloadDispatchedRef.current = false;
    clearUpdateAppliedNotice();
    if (!file) {
      setInspecting(false);
      return;
    }
    setInspecting(true);
    try {
      const result = await inspectUpdate.mutateAsync(file);
      if (inspectRequestRef.current !== requestId) {
        return;
      }
      if (!result.valid) {
        setInspection(null);
        setInspectError("settings.system.update.error.invalid");
        return;
      }
      if (!result.sha256_verified) {
        setInspection(null);
        setInspectError("settings.system.update.inspect.integrityFailed");
        return;
      }
      setInspection(result);
    } catch (error) {
      if (inspectRequestRef.current !== requestId) {
        return;
      }
      setInspection(null);
      setInspectError(updateErrorKey(error));
    } finally {
      if (inspectRequestRef.current === requestId) {
        setInspecting(false);
      }
    }
  }

  /** `CA-04`: aplica el `File` inspeccionado y entra en `applied` o `restarting`. */
  async function handleApplyConfirm() {
    if (!updateFile || !inspection || applying) {
      return;
    }
    setApplying(true);
    setApplyError(null);
    setAppliedVersion(null);
    setUpdateProgress({ percent: 15, stage: "validating" });
    try {
      const result = await applyUpdate.mutateAsync(updateFile);
      setApplyConfirmOpen(false);
      if (result.restart_required || result.status === "restarting") {
        setRestartTargetVersion(result.target_version);
        setUpdateProgress({ percent: 40, stage: "applying" });
        setRestarting(true);
      } else {
        flushSync(() => {
          setUpdateProgress({ percent: 100, stage: "completed" });
        });
        flushSync(() => {
          setAppliedVersion(result.target_version);
        });
        notifyUpdateAppliedAndReload(result.target_version);
        await refetchStatusAndSync();
        // `IMP22-T02` (`CA-02`): la versión nueva se refleja en el Footer.
        requestHealthRefresh();
      }
    } catch (error) {
      setUpdateProgress(null);
      setApplyError(updateErrorKey(error));
      setApplyConfirmOpen(false);
    } finally {
      setApplying(false);
    }
  }

  const updateData = statusQuery.data;
  const updateReady =
    Boolean(updateData?.update_supported) && !statusQuery.isPending && !statusQuery.isError;
  const displayedVersion = statusVersion ?? updateData?.current_version ?? "";
  const updateBusy = inspecting || applying || restarting;
  const updateProgressLabel = updateProgress
    ? updateProgress.stage === "validating"
      ? t("settings.system.update.progress.validating")
      : updateProgress.stage === "applying"
        ? t("settings.system.update.restarting")
        : updateProgress.stage === "waiting"
          ? t("settings.system.update.progress.waiting", {
              percent: updateProgress.percent,
            })
          : t("settings.system.update.progress.completed", {
              percent: updateProgress.percent,
            })
    : "";
  const updateProgressShowsBadge =
    updateProgress?.stage === "validating" || updateProgress?.stage === "applying";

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
        {deleted ? (
          <p className="form-success" role="status" data-testid="delete-backup-success">
            {t("settings.system.backup.list.deleted", { filename: deleted })}
          </p>
        ) : null}
        {deleteError ? (
          <p className="form-error" role="alert">
            {t(deleteError)}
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
              const deleting = deletingFilename === artifact.filename;
              const deleteBusy = deletingFilename !== null || deleteBackup.isPending;
              return (
                <li className="backup-row" key={artifact.filename}>
                  <div className="backup-meta">
                    <span className="backup-name cell-monospace">{artifact.filename}</span>
                    <span className="cell-secondary">
                      {date} · {formatFileSize(artifact.size_bytes, locale)}
                    </span>
                  </div>
                  <div className="backup-actions">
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
                    {canRestore ? (
                      <button
                        type="button"
                        className="button-danger button-compact"
                        data-testid="settings-delete-backup"
                        aria-label={t("settings.system.backup.list.deleteAria", {
                          filename: artifact.filename,
                        })}
                        disabled={deleteBusy}
                        aria-busy={deleting}
                        onClick={() => {
                          setDeleteTarget(artifact.filename);
                          setDeleted(null);
                          setDeleteError(null);
                        }}
                      >
                        {deleting
                          ? t("settings.system.backup.list.deleting")
                          : t("settings.system.backup.list.delete")}
                      </button>
                    ) : null}
                  </div>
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

        {deleteTarget ? (
          <div className="dialog-backdrop">
            <div
              className="dialog"
              role="dialog"
              aria-modal="true"
              aria-labelledby="settings-delete-backup-dialog-title"
              aria-describedby="settings-delete-backup-dialog-description"
              tabIndex={-1}
              ref={deleteDialogRef}
              data-testid="settings-delete-backup-dialog"
            >
              <h3 id="settings-delete-backup-dialog-title">
                {t("settings.system.backup.list.deleteDialogTitle")}
              </h3>
              <p id="settings-delete-backup-dialog-description">
                {t("settings.system.backup.list.deleteDialogDescription", {
                  filename: deleteTarget,
                })}
              </p>
              <p className="restore-selected cell-monospace backup-name">{deleteTarget}</p>
              <div className="form-actions">
                <button
                  className="button-secondary"
                  type="button"
                  disabled={deletingFilename !== null}
                  onClick={closeDeleteDialog}
                >
                  {t("common.cancel")}
                </button>
                <button
                  className="button-danger"
                  type="button"
                  disabled={deletingFilename !== null}
                  aria-busy={deletingFilename !== null}
                  onClick={() => {
                    void handleDeleteConfirm();
                  }}
                >
                  {deletingFilename !== null
                    ? t("settings.system.backup.list.deleting")
                    : t("settings.system.backup.list.deleteConfirmAction")}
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

      {canRestore ? (
        <section
          className="settings-subsection settings-update-section"
          aria-labelledby="settings-update-heading"
          data-testid="settings-update-section"
        >
          <h3 id="settings-update-heading">{t("settings.system.update.title")}</h3>
          <p>{t("settings.system.update.description")}</p>

          {statusQuery.isPending ? (
            <p className="state-loading" role="status" data-testid="update-status-loading">
              {t("settings.system.update.loading")}
            </p>
          ) : statusQuery.isError || !updateData ? (
            <p className="form-error" role="alert" data-testid="update-status-error">
              {t("settings.system.update.statusError")}
            </p>
          ) : (
            <>
              <p className="settings-update-version" data-testid="update-current-version">
                {t("settings.system.update.currentVersion", {
                  version: formatVersion(displayedVersion),
                })}
              </p>
              {updateData.last_update_status === "failed" ? (
                <p className="form-error" role="status" data-testid="update-last-failed">
                  {t("settings.system.update.lastFailed")}
                </p>
              ) : null}
              {!updateData.update_supported ? (
                <p className="quota-warning" role="status" data-testid="update-unsupported">
                  {t("settings.system.update.unsupported")}
                </p>
              ) : null}
            </>
          )}

          <div className="settings-update-file-row">
            <button
              type="button"
              className="button-secondary"
              data-testid="update-select-file"
              aria-controls="settings-update-file"
              aria-describedby="settings-update-file-hint"
              disabled={!updateReady || updateBusy}
              onClick={() => {
                updateFileInputRef.current?.click();
              }}
            >
              {t("settings.system.update.selectFile")}
            </button>
            <input
              ref={updateFileInputRef}
              id="settings-update-file"
              data-testid="settings-update-file"
              className="visually-hidden-file"
              type="file"
              accept=".zip,application/zip"
              aria-hidden="true"
              tabIndex={-1}
              disabled={!updateReady || updateBusy}
              onChange={(event) => {
                void handleUpdateFileChange(event);
              }}
            />
            <span id="settings-update-file-hint" className="field-hint">
              {t("settings.system.update.fileHint")}
            </span>
          </div>

          {inspecting ? (
            <p className="state-loading" role="status" data-testid="update-inspecting">
              {t("settings.system.update.inspecting")}
            </p>
          ) : null}

          {inspectError ? (
            <p className="form-error" role="alert" data-testid="update-inspect-error">
              {t(inspectError)}
            </p>
          ) : null}

          {inspection && updateFile && !inspecting ? (
            <div className="update-inspect-card" data-testid="update-inspect-card">
              <div className="update-inspect-header">
                <span className="update-inspect-file cell-monospace">
                  {sanitizeUpdateFilename(updateFile.name)}
                </span>
              </div>
              <p className="update-inspect-versions">
                {t("settings.system.update.inspect.version", {
                  from: formatVersion(inspection.current_version),
                  to: formatVersion(inspection.target_version),
                })}
              </p>
              <p className="update-inspect-meta">
                {t("settings.system.update.inspect.files", {
                  count: inspection.file_count,
                  size: formatFileSize(inspection.total_bytes, locale),
                })}
              </p>
              {inspection.sha256_verified ? (
                <p className="update-inspect-integrity">
                  {t("settings.system.update.inspect.integrity")}
                </p>
              ) : (
                <p className="form-error" role="alert">
                  {t("settings.system.update.inspect.integrityFailed")}
                </p>
              )}
              {inspection.is_same_version ? (
                <p
                  className="update-inspect-warning"
                  role="status"
                  data-testid="update-same-version-warning"
                >
                  {t("settings.system.update.inspect.sameVersion")}
                </p>
              ) : null}
              {inspection.is_downgrade ? (
                <p
                  className="update-inspect-warning"
                  role="status"
                  data-testid="update-downgrade-warning"
                >
                  {t("settings.system.update.inspect.downgrade")}
                </p>
              ) : null}
            </div>
          ) : null}

          <div className="settings-update-actions">
            <button
              type="button"
              className="button-primary"
              data-testid="update-apply"
              disabled={
                !updateReady || !inspection || !updateFile || updateBusy || appliedVersion !== null
              }
              aria-busy={applying}
              onClick={() => setApplyConfirmOpen(true)}
            >
              {applying
                ? t("settings.system.update.applying")
                : t("settings.system.update.apply")}
            </button>
          </div>

          {applyError ? (
            <p className="form-error" role="alert" data-testid="update-apply-error">
              {t(applyError)}
            </p>
          ) : null}

          {updateProgress ? (
            <div
              className="update-progress"
              data-testid="update-restarting"
              data-stage={updateProgress.stage}
              role="status"
              aria-live="polite"
            >
              <div className="update-progress-head">
                <p className="update-progress-label" data-testid="update-progress-label">
                  {updateProgressLabel}
                </p>
                {updateProgressShowsBadge ? (
                  <span className="update-progress-value" data-testid="update-progress-percent">
                    {t("settings.system.update.progress.percent", {
                      percent: updateProgress.percent,
                    })}
                  </span>
                ) : null}
              </div>
              <progress
                className="update-progress-bar"
                data-testid="update-progress-bar"
                value={updateProgress.percent}
                max={100}
                aria-valuenow={updateProgress.percent}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label={t("settings.system.update.progress.label")}
              />
              {updateProgress.stage !== "completed" ? (
                <p className="field-hint">{t("settings.system.update.restartHint")}</p>
              ) : null}
            </div>
          ) : null}

          {appliedVersion && !restarting ? (
            <p className="form-success" role="status" data-testid="update-applied">
              {t("settings.system.update.applied", {
                version: formatVersion(appliedVersion),
              })}
            </p>
          ) : null}

          {applyConfirmOpen && updateFile && inspection ? (
            <div className="dialog-backdrop">
              <div
                className="dialog dialog-wide"
                role="dialog"
                aria-modal="true"
                aria-labelledby="settings-update-dialog-title"
                aria-describedby="settings-update-dialog-description settings-update-dialog-question"
                tabIndex={-1}
                ref={updateDialogRef}
                data-testid="settings-update-confirm-dialog"
              >
                <h3 id="settings-update-dialog-title">
                  {t("settings.system.update.confirmTitle")}
                </h3>
                <p id="settings-update-dialog-description">
                  {t("settings.system.update.confirmIntro", {
                    from: formatVersion(inspection.current_version),
                    to: formatVersion(inspection.target_version),
                  })}
                </p>
                <div className="restore-warning">
                  <p className="restore-warning-title">
                    <AlertTriangle aria-hidden="true" size={18} />
                    <span>{t("settings.system.update.confirmTitle")}</span>
                  </p>
                  <p>{t("settings.system.update.confirmBackup")}</p>
                  <p>{t("settings.system.update.confirmPreserved")}</p>
                </div>
                <p id="settings-update-dialog-question" className="restore-question">
                  {t("settings.system.update.confirmQuestion")}
                </p>
                <div className="form-actions">
                  <button
                    className="button-secondary"
                    type="button"
                    disabled={applying}
                    onClick={closeUpdateDialog}
                  >
                    {t("common.cancel")}
                  </button>
                  <button
                    className="button-danger"
                    type="button"
                    data-testid="update-confirm-apply"
                    disabled={applying}
                    aria-busy={applying}
                    onClick={() => {
                      void handleApplyConfirm();
                    }}
                  >
                    {applying
                      ? t("settings.system.update.applying")
                      : t("settings.system.update.confirmAction")}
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
