/** Biblioteca paginada con subida validada y barra de cuota. */

import { useState } from "react";

import {
  useDocuments,
  useImportFolder,
  useProfiles,
  useSystemSettings,
  useUploadDocument,
} from "../../shared/api/hooks";
import type {
  ImportFolderRequest,
  SystemSettings,
} from "../../shared/api/v1-planned-types";
import { quotaLevel } from "../../shared/domain/quotas";
import { canImportFolder } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";
import { DropZone } from "./components/DropZone";
import { IMPORT_NETWORK_ERROR_KEY } from "./importFolder";
import {
  ImportFolderDialog,
  type ImportFolderState,
} from "./components/ImportFolderDialog";
import { QuotaBar } from "./components/QuotaBar";

const DEFAULT_QUOTA_MB = 512;
const PAGE_SIZE = 10;

export function LibraryView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [profileId, setProfileId] = useState("");
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [importOpen, setImportOpen] = useState(false);
  const [importState, setImportState] = useState<ImportFolderState>({ kind: "idle" });

  const documentsQuery = useDocuments({ page, page_size: PAGE_SIZE });
  const settingsQuery = useSystemSettings();
  const profilesQuery = useProfiles();
  const upload = useUploadDocument();
  const importFolder = useImportFolder();
  const importAllowed = canImportFolder(user);

  const settings = settingsQuery.data as (SystemSettings & { used_mb?: number }) | undefined;
  const quotaMb = settings?.quota_mb && settings.quota_mb > 0 ? settings.quota_mb : DEFAULT_QUOTA_MB;
  const usedMb = settings && typeof settings.used_mb === "number" ? settings.used_mb : 0;
  const blocked = quotaLevel(usedMb, quotaMb) === "blocked";

  const profiles = profilesQuery.data?.items ?? [];
  const selectedProfile = profileId || profiles[0]?.id || "";
  const documents = documentsQuery.data?.items ?? [];
  const total = documentsQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  function handleFile(file: File) {
    setErrorKey(null);
    if (selectedProfile === "") {
      setErrorKey("state.error.title");
      return;
    }
    void upload
      .mutateAsync({ file, profile_id: selectedProfile, title: file.name })
      .catch(() => setErrorKey("state.error.title"));
  }

  function openImport() {
    setImportState({ kind: "idle" });
    setImportOpen(true);
  }

  function closeImport() {
    setImportOpen(false);
    setImportState({ kind: "idle" });
  }

  async function handleImport(payload: ImportFolderRequest) {
    setImportState({ kind: "loading" });
    try {
      const summary = await importFolder.mutateAsync(payload);
      setImportState({ kind: "success", summary });
    } catch {
      // El error del servidor nunca se muestra: solo un mensaje i18n estable.
      setImportState({ kind: "error", messageKey: IMPORT_NETWORK_ERROR_KEY });
    }
  }

  if (documentsQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (documentsQuery.isError) {
    return (
      <section className="view">
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      </section>
    );
  }

  return (
    <section className="view">
      <header className="view-header library-header">
        <div>
          <h1>{t("view.library.title")}</h1>
          <p className="view-subtitle">{t("view.library.subtitle")}</p>
        </div>
        {importAllowed ? (
          <button type="button" className="button-secondary" onClick={openImport}>
            {t("library.importFolder.action")}
          </button>
        ) : null}
      </header>

      <div className="library-grid">
        <QuotaBar usedMb={usedMb} quotaMb={quotaMb} />
        <div className="panel upload-panel">
          <div className="field">
            <label htmlFor="library-profile">{t("library.upload.profile")}</label>
            <select
              id="library-profile"
              value={selectedProfile}
              onChange={(event) => setProfileId(event.target.value)}
            >
              {profiles.map((profile) => (
                <option key={profile.id} value={profile.id}>
                  {profile.name}
                </option>
              ))}
            </select>
          </div>
          <DropZone
            usedMb={usedMb}
            quotaMb={quotaMb}
            disabled={upload.isPending}
            onFile={handleFile}
          />
          {upload.isPending ? (
            <p className="state-loading" role="status">
              {t("library.uploading")}
            </p>
          ) : null}
          {errorKey ? (
            <p className="form-error" role="alert">
              {t(errorKey)}
            </p>
          ) : null}
          {blocked ? (
            <p className="notice" role="note">
              {t("quota.blocked")}
            </p>
          ) : null}
        </div>
      </div>

      {documents.length === 0 ? (
        <div className="empty-state" role="status">
          <h2>{t("library.empty.title")}</h2>
          <p>{t("library.empty.description")}</p>
        </div>
      ) : (
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">{t("library.table.title")}</th>
                <th scope="col">{t("library.table.profile")}</th>
                <th scope="col">{t("library.table.date")}</th>
                <th scope="col">{t("library.table.status")}</th>
              </tr>
            </thead>
            <tbody>
              {documents.map((document) => (
                <tr key={document.id}>
                  <td>
                    <a href={`/documents/${encodeURIComponent(document.id)}`}>{document.title}</a>
                  </td>
                  <td>{document.profile_id}</td>
                  <td>{document.document_date ?? "—"}</td>
                  <td>{document.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {total > PAGE_SIZE ? (
        <nav className="pagination" aria-label={t("library.table.title")}>
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((current) => Math.max(1, current - 1))}
          >
            {t("library.pagination.prev")}
          </button>
          <span>
            {page} / {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((current) => Math.min(totalPages, current + 1))}
          >
            {t("library.pagination.next")}
          </button>
        </nav>
      ) : null}

      {importOpen ? (
        <ImportFolderDialog
          profiles={profiles}
          defaultProfileId={selectedProfile}
          state={importState}
          onImport={(payload) => void handleImport(payload)}
          onClose={closeImport}
        />
      ) : null}
    </section>
  );
}
