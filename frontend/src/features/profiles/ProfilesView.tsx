/** Perfiles documentales y reglas: solo el administrador puede editar. */

import { useRef, useState, type FormEvent } from "react";

import { useFocusTrap } from "../../shared/a11y/useFocusTrap";
import {
  useCreateProfile,
  useDeleteProfile,
  useProfiles,
  useUpdateProfile,
} from "../../shared/api/hooks";
import type {
  Profile,
  ProfileCreate,
  ProfileFieldRule,
  ProfileUpdate,
} from "../../shared/api/v1-planned-types";
import { canEditProfiles } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";

const FIELD_TYPES = [
  "text",
  "date",
  "time",
  "number",
  "currency",
  "identity_doc",
  "boolean",
  "enum",
] as const;

type FieldType = (typeof FIELD_TYPES)[number];

interface RuleDraft {
  name: string;
  label: string;
  type: FieldType;
  required: boolean;
  pattern: string;
}

interface ProfileDraft {
  name: string;
  description: string;
  rules: RuleDraft[];
}

function emptyDraft(): ProfileDraft {
  return {
    name: "",
    description: "",
    rules: [{ name: "", label: "", type: "text", required: false, pattern: "" }],
  };
}

function draftFrom(profile: Profile): ProfileDraft {
  return {
    name: profile.name,
    description: profile.description ?? "",
    rules: profile.rules.map((rule) => ({
      name: rule.name,
      label: rule.label,
      type: (FIELD_TYPES.includes(rule.type as FieldType) ? rule.type : "text") as FieldType,
      required: rule.required,
      pattern: rule.pattern ?? "",
    })),
  };
}

interface ProfileDialogProps {
  profile: Profile | null;
  canEdit: boolean;
  saving: boolean;
  onSave: (payload: ProfileCreate | ProfileUpdate) => void;
  onClose: () => void;
}

function ProfileDialog({ profile, canEdit, saving, onSave, onClose }: ProfileDialogProps) {
  const { t } = useI18n();
  const [draft, setDraft] = useState<ProfileDraft>(() =>
    profile ? draftFrom(profile) : emptyDraft(),
  );
  const dialogRef = useRef<HTMLDivElement>(null);

  useFocusTrap({
    active: true,
    containerRef: dialogRef,
    onClose,
    initialFocus: "container",
  });

  function changeRule(index: number, patch: Partial<RuleDraft>) {
    setDraft((current) => ({
      ...current,
      rules: current.rules.map((rule, i) => (i === index ? { ...rule, ...patch } : rule)),
    }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canEdit) {
      return;
    }
    const rules: ProfileFieldRule[] = draft.rules
      .filter((rule) => rule.name.trim() !== "")
      .map((rule) => ({
        name: rule.name.trim(),
        label: rule.label.trim() || rule.name.trim(),
        type: rule.type,
        required: rule.required,
        pattern: rule.pattern.trim() || null,
      }));
    onSave({
      name: draft.name.trim(),
      description: draft.description.trim() || null,
      rules,
    });
  }

  return (
    <div className="dialog-backdrop">
      <div
        className="alertdialog profile-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="profile-dialog-title"
        tabIndex={-1}
        ref={dialogRef}
      >
        <h2 id="profile-dialog-title">
          {profile ? t("profiles.edit") : t("profiles.new")}
        </h2>
        <p className="cell-secondary">{t("profiles.rules.notice")}</p>

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="profile-name">{t("profiles.field.name")}</label>
            <input
              id="profile-name"
              type="text"
              value={draft.name}
              disabled={!canEdit}
              onChange={(event) => setDraft((current) => ({ ...current, name: event.target.value }))}
            />
          </div>
          <div className="field">
            <label htmlFor="profile-description">{t("profiles.field.description")}</label>
            <textarea
              id="profile-description"
              value={draft.description}
              disabled={!canEdit}
              onChange={(event) =>
                setDraft((current) => ({ ...current, description: event.target.value }))
              }
            />
          </div>

          <fieldset className="rules-fieldset">
            <legend>{t("profiles.rules.title")}</legend>
            {draft.rules.length === 0 ? (
              <p className="cell-secondary">{t("profiles.rules.empty")}</p>
            ) : (
              draft.rules.map((rule, index) => (
                <div className="rule-row" key={index}>
                  <div className="field">
                    <label htmlFor={`rule-name-${index}`}>{t("profiles.rule.name")}</label>
                    <input
                      id={`rule-name-${index}`}
                      type="text"
                      value={rule.name}
                      disabled={!canEdit}
                      onChange={(event) => changeRule(index, { name: event.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor={`rule-label-${index}`}>{t("profiles.rule.label")}</label>
                    <input
                      id={`rule-label-${index}`}
                      type="text"
                      value={rule.label}
                      disabled={!canEdit}
                      onChange={(event) => changeRule(index, { label: event.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor={`rule-type-${index}`}>{t("profiles.rule.type")}</label>
                    <select
                      id={`rule-type-${index}`}
                      value={rule.type}
                      disabled={!canEdit}
                      onChange={(event) =>
                        changeRule(index, { type: event.target.value as FieldType })
                      }
                    >
                      {FIELD_TYPES.map((type) => (
                        <option key={type} value={type}>
                          {t(`profiles.type.${type}` as TranslationKey)}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor={`rule-pattern-${index}`}>{t("profiles.rule.pattern")}</label>
                    <input
                      id={`rule-pattern-${index}`}
                      type="text"
                      value={rule.pattern}
                      disabled={!canEdit}
                      onChange={(event) => changeRule(index, { pattern: event.target.value })}
                    />
                  </div>
                  <label className="inline-check" htmlFor={`rule-required-${index}`}>
                    <input
                      id={`rule-required-${index}`}
                      type="checkbox"
                      checked={rule.required}
                      disabled={!canEdit}
                      onChange={(event) => changeRule(index, { required: event.target.checked })}
                    />
                    <span>{t("profiles.rule.required")}</span>
                  </label>
                  <button
                    className="button-danger"
                    type="button"
                    disabled={!canEdit}
                    onClick={() =>
                      setDraft((current) => ({
                        ...current,
                        rules: current.rules.filter((_rule, i) => i !== index),
                      }))
                    }
                  >
                    {t("profiles.rules.remove")}
                  </button>
                </div>
              ))
            )}
          </fieldset>

          <button
            className="button-secondary"
            type="button"
            disabled={!canEdit}
            onClick={() =>
              setDraft((current) => ({
                ...current,
                rules: [
                  ...current.rules,
                  { name: "", label: "", type: "text", required: false, pattern: "" },
                ],
              }))
            }
          >
            {t("profiles.rules.add")}
          </button>

          <div className="form-actions">
            <button className="button-primary" type="submit" disabled={!canEdit || saving}>
              {t("common.save")}
            </button>
            <button className="button-secondary" type="button" onClick={onClose}>
              {t("common.cancel")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export function ProfilesView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const profilesQuery = useProfiles();
  const createProfile = useCreateProfile();
  const deleteProfile = useDeleteProfile();

  const [editing, setEditing] = useState<Profile | null | undefined>(undefined);
  const [deleting, setDeleting] = useState<Profile | null>(null);
  const deleteDialogRef = useRef<HTMLDivElement>(null);

  useFocusTrap({
    active: deleting !== null,
    containerRef: deleteDialogRef,
    onClose: () => setDeleting(null),
  });

  const canEdit = canEditProfiles(user);
  const updateProfile = useUpdateProfile(editing?.id ?? "");
  const profiles = profilesQuery.data?.items ?? [];

  async function save(payload: ProfileCreate | ProfileUpdate) {
    if (editing) {
      await updateProfile.mutateAsync(payload as ProfileUpdate);
    } else {
      await createProfile.mutateAsync(payload as ProfileCreate);
    }
    setEditing(undefined);
  }

  return (
    <section className="view">
      <header className="view-header">
        <h1>{t("view.profiles.title")}</h1>
        <p className="view-subtitle">{t("view.profiles.subtitle")}</p>
      </header>

      {!canEdit ? (
        <p className="notice" role="note">
          {t("profiles.readonly.notice")}
        </p>
      ) : null}

      <div className="toolbar">
        <span className="counter" aria-live="polite">
          {profiles.length}
        </span>
        <button
          className="button-primary"
          type="button"
          disabled={!canEdit}
          title={canEdit ? undefined : t("profiles.readonly.notice")}
          onClick={() => setEditing(null)}
        >
          {t("profiles.new")}
        </button>
      </div>

      {profilesQuery.isPending ? (
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      ) : profilesQuery.isError ? (
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      ) : profiles.length === 0 ? (
        <div className="empty-state" role="status">
          <h2>{t("state.empty.title")}</h2>
          <p>{t("state.empty.description")}</p>
        </div>
      ) : (
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">{t("profiles.field.name")}</th>
                <th scope="col">{t("profiles.field.description")}</th>
                <th scope="col">{t("profiles.table.rules")}</th>
                <th scope="col">{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {profiles.map((profile) => (
                <tr key={profile.id}>
                  <td>
                    <strong>{profile.name}</strong>
                  </td>
                  <td>{profile.description ?? "—"}</td>
                  <td>{profile.rules.length}</td>
                  <td className="table-actions">
                    <button
                      className="button-secondary"
                      type="button"
                      disabled={!canEdit}
                      title={canEdit ? undefined : t("profiles.readonly.notice")}
                      onClick={() => setEditing(profile)}
                    >
                      {t("common.edit")}
                    </button>{" "}
                    <button
                      className="button-danger"
                      type="button"
                      disabled={!canEdit}
                      title={canEdit ? undefined : t("profiles.readonly.notice")}
                      onClick={() => setDeleting(profile)}
                    >
                      {t("common.delete")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editing !== undefined ? (
        <ProfileDialog
          profile={editing}
          canEdit={canEdit}
          saving={createProfile.isPending || updateProfile.isPending}
          onSave={(payload) => {
            void save(payload);
          }}
          onClose={() => setEditing(undefined)}
        />
      ) : null}

      {deleting ? (
        <div className="dialog-backdrop">
          <div
            className="alertdialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="profile-delete-title"
            aria-describedby="profile-delete-description"
            tabIndex={-1}
            ref={deleteDialogRef}
          >
            <h2 id="profile-delete-title">{t("profiles.delete.title")}</h2>
            <p id="profile-delete-description">{t("profiles.delete.description")}</p>
            <div className="form-actions">
              <button
                className="button-danger"
                type="button"
                onClick={() => {
                  void deleteProfile.mutateAsync(deleting.id);
                  setDeleting(null);
                }}
              >
                {t("common.delete")}
              </button>
              <button className="button-secondary" type="button" onClick={() => setDeleting(null)}>
                {t("common.cancel")}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
