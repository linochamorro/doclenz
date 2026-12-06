/**
 * Gestión de equipo: límite de 4 cuentas **activas** y controles exclusivos de
 * admin. `M04`: el contador y el bloqueo de alta usan solo cuentas activas y
 * las inactivas quedan en una sección aparte (no cuentan para el límite).
 * `B03`: cabecera única con columna «Activo» y una sola «Acciones».
 */

import { useState, type FormEvent } from "react";

import {
  useCreateUser,
  useDeleteUser,
  useUpdateUser,
  useUsers,
} from "../../shared/api/hooks";
import type { UserResponse } from "../../shared/api/v1-planned-types";
import {
  MAX_TEAM_MEMBERS,
  canAddTeamMember,
  canManageTeam,
} from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { BackButton } from "../../shared/ui/BackButton";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";

/** Misma regla que `NewPassword` del backend (`min_length=12`). */
export const MIN_PASSWORD_LENGTH = 12;

function roleLabelKey(member: UserResponse): TranslationKey {
  return member.role === "admin" ? "team.role.admin" : "team.role.user";
}

interface MemberRowProps {
  member: UserResponse;
  adminCount: number;
  onDelete: (id: string) => void;
}

function MemberRow({ member, adminCount, onDelete }: MemberRowProps) {
  const { t } = useI18n();
  const updateUser = useUpdateUser(member.id);
  const soloAdmin = member.role === "admin" && adminCount === 1;

  return (
    <tr>
      <td>
        <strong>{member.display_name}</strong>
        <span className="cell-secondary">@{member.username}</span>
      </td>
      <td>{member.email ?? "-"}</td>
      <td>
        <select
          aria-label={t("team.field.role")}
          value={member.role}
          disabled={soloAdmin || updateUser.isPending}
          onChange={(event) => {
            void updateUser.mutateAsync({ role: event.target.value });
          }}
        >
          <option value="user">{t("team.role.user")}</option>
          <option value="admin">{t("team.role.admin")}</option>
        </select>
      </td>
      <td>
        <label className="inline-check">
          <input
            type="checkbox"
            checked={member.is_active}
            disabled={updateUser.isPending}
            onChange={(event) => {
              void updateUser.mutateAsync({ is_active: event.target.checked });
            }}
          />
          <span>{member.is_active ? t("common.yes") : t("common.no")}</span>
        </label>
      </td>
      <td className="table-actions">
        <button
          className="button-danger"
          type="button"
          disabled={soloAdmin}
          title={soloAdmin ? t("team.soloAdmin") : undefined}
          onClick={() => onDelete(member.id)}
        >
          {t("common.delete")}
        </button>
      </td>
    </tr>
  );
}

interface InactiveMemberRowProps {
  member: UserResponse;
  adminCount: number;
  onDelete: (id: string) => void;
}

/** Las cuentas desactivadas se listan aparte y se pueden reactivar. */
function InactiveMemberRow({ member, adminCount, onDelete }: InactiveMemberRowProps) {
  const { t } = useI18n();
  const updateUser = useUpdateUser(member.id);
  const soloAdmin = member.role === "admin" && adminCount === 1;

  return (
    <li className="team-inactive-item">
      <div>
        <strong>{member.display_name}</strong>
        <span className="cell-secondary">
          @{member.username} · {t(roleLabelKey(member))}
        </span>
      </div>
      <label className="inline-check">
        <input
          type="checkbox"
          checked={false}
          disabled={updateUser.isPending}
          aria-label={`${t("team.reactivate")}: ${member.display_name}`}
          onChange={() => {
            void updateUser.mutateAsync({ is_active: true });
          }}
        />
        <span>{t("team.reactivate")}</span>
      </label>
      <button
        className="button-danger button-compact"
        type="button"
        disabled={soloAdmin}
        title={soloAdmin ? t("team.soloAdmin") : undefined}
        onClick={() => onDelete(member.id)}
      >
        {t("common.delete")}
      </button>
    </li>
  );
}

export function TeamView() {
  const { t } = useI18n();
  const { user } = useAuth();
  // FIX-05 (`D04`): `GET /users` es solo `admin`; para `user` la consulta se
  // deshabilita y la vista queda en solo lectura (sin 403 ni error genérico).
  const canManage = canManageTeam(user);
  const usersQuery = useUsers(canManage);
  const createUser = useCreateUser();
  const deleteUser = useDeleteUser();

  const [showAdd, setShowAdd] = useState(false);
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [formError, setFormError] = useState<TranslationKey | null>(null);

  const members = usersQuery.data ?? [];
  // `M04`: solo las cuentas activas ocupan cupo del equipo.
  const activeMembers = members.filter((member) => member.is_active);
  const inactiveMembers = members.filter((member) => !member.is_active);
  const adminCount = activeMembers.filter((member) => member.role === "admin").length;
  const canAdd = canAddTeamMember(user, activeMembers.length);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    if (username.trim() === "" || displayName.trim() === "" || password === "") {
      setFormError("auth.error.required");
      return;
    }
    if (password.length < MIN_PASSWORD_LENGTH) {
      // `M04`: mensaje específico en vez del error genérico del backend (422).
      setFormError("team.password.short");
      return;
    }
    try {
      await createUser.mutateAsync({
        username: username.trim(),
        display_name: displayName.trim(),
        password,
      });
      setUsername("");
      setDisplayName("");
      setPassword("");
      setShowAdd(false);
    } catch {
      setFormError("state.error.title");
    }
  }

  if (!canManage) {
    return (
      <section className="view">
        <header className="view-header">
          <BackButton fallback="/library" testId="team-back" />
          <h1>{t("view.team.title")}</h1>
          <p className="view-subtitle">{t("view.team.subtitle")}</p>
        </header>
        <p className="notice" role="note">
          {t("team.readonly.notice")}
        </p>
        <div className="form-actions">
          <a className="button-secondary" href="/">
            {t("nav.home")}
          </a>
        </div>
      </section>
    );
  }

  if (usersQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (usersQuery.isError) {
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
      <header className="view-header">
        <BackButton fallback="/library" testId="team-back" />
        <h1>{t("view.team.title")}</h1>
        <p className="view-subtitle">{t("view.team.subtitle")}</p>
      </header>

      <div className="toolbar">
        <span className="counter" aria-live="polite">
          <span>{t("team.counter", { count: activeMembers.length, max: MAX_TEAM_MEMBERS })}</span>
          {inactiveMembers.length > 0 ? (
            <span className="cell-secondary">
              {t("team.counter.inactive", { count: inactiveMembers.length })}
            </span>
          ) : null}
        </span>
        <button
          className="button-primary"
          type="button"
          disabled={!canAdd}
          title={canAdd ? undefined : t("team.limit")}
          onClick={() => setShowAdd((open) => !open)}
        >
          {t("team.add")}
        </button>
      </div>

      {showAdd ? (
        <form className="panel inline-form" onSubmit={handleCreate} noValidate>
          <div className="field">
            <label htmlFor="team-username">{t("team.field.username")}</label>
            <input
              id="team-username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="team-display-name">{t("team.field.displayName")}</label>
            <input
              id="team-display-name"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="team-password">{t("team.field.password")}</label>
            <input
              id="team-password"
              type="password"
              value={password}
              aria-describedby="team-password-hint"
              onChange={(event) => setPassword(event.target.value)}
            />
            <span id="team-password-hint" className="field-hint">
              {t("team.password.hint")}
            </span>
          </div>
          {formError ? (
            <p className="form-error" role="alert">
              {t(formError)}
            </p>
          ) : null}
          <div className="form-actions">
            <button className="button-primary" type="submit" disabled={createUser.isPending}>
              {t("common.create")}
            </button>
            <button className="button-secondary" type="button" onClick={() => setShowAdd(false)}>
              {t("common.cancel")}
            </button>
          </div>
        </form>
      ) : null}

      <h2 className="team-section-title">{t("team.active.title")}</h2>
      {members.length === 0 ? (
        <div className="empty-state" role="status">
          <h2>{t("state.empty.title")}</h2>
          <p>{t("state.empty.description")}</p>
        </div>
      ) : activeMembers.length === 0 ? (
        <p className="notice" role="note">
          {t("team.active.empty")}
        </p>
      ) : (
        <div className="table-scroll">
          <table className="data-table" aria-label={t("team.active.title")}>
            <thead>
              <tr>
                <th scope="col">{t("team.field.displayName")}</th>
                <th scope="col">{t("team.field.email")}</th>
                <th scope="col">{t("team.field.role")}</th>
                <th scope="col">{t("team.field.active")}</th>
                <th scope="col">{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {activeMembers.map((member) => (
                <MemberRow
                  key={member.id}
                  member={member}
                  adminCount={adminCount}
                  onDelete={(id) => {
                    void deleteUser.mutateAsync(id);
                  }}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {inactiveMembers.length > 0 ? (
        <section
          className="panel team-inactive"
          aria-labelledby="team-inactive-title"
        >
          <h2 id="team-inactive-title">{t("team.inactive.title")}</h2>
          <p className="cell-secondary">{t("team.inactive.description")}</p>
          <ul className="team-inactive-list">
            {inactiveMembers.map((member) => (
              <InactiveMemberRow
                key={member.id}
                member={member}
                adminCount={adminCount}
                onDelete={(id) => {
                  void deleteUser.mutateAsync(id);
                }}
              />
            ))}
          </ul>
        </section>
      ) : null}
    </section>
  );
}
