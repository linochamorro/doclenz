/**
 * Matriz de permisos de la UI (spec §2), reforzada en backend por F01.
 * `null` representa una sesión anónima y nunca otorga permisos.
 */

export type Role = "admin" | "user";

export interface CurrentUser {
  id: string;
  role: string;
}

export interface OwnedDoc {
  uploaded_by: string;
}

/** Capacidad máxima de cuentas activas: 1 admin + 3 users. */
export const MAX_TEAM_MEMBERS = 4;

export function isAdmin(user: CurrentUser | null): boolean {
  return user?.role === "admin";
}

/** Admin siempre; user únicamente sobre los documentos que subió. */
export function canDeleteDocument(user: CurrentUser | null, doc: OwnedDoc): boolean {
  if (!user) {
    return false;
  }
  if (isAdmin(user)) {
    return true;
  }
  return doc.uploaded_by === user.id;
}

export function canEditProfiles(user: CurrentUser | null): boolean {
  return isAdmin(user);
}

export function canRunEvals(user: CurrentUser | null): boolean {
  return isAdmin(user);
}

export function canManageTeam(user: CurrentUser | null): boolean {
  return isAdmin(user);
}

export function canManageSystem(user: CurrentUser | null): boolean {
  return isAdmin(user);
}

/**
 * RF-02b (decisión de Lino 2026-11-22): la importación por carpeta está
 * disponible para `admin` y `user`. Solo una sesión anónima la ve bloqueada;
 * no se introduce ninguna ruta ni control exclusivo de administrador.
 */
export function canImportFolder(user: CurrentUser | null): boolean {
  return user !== null && (user.role === "admin" || user.role === "user");
}

export function canAddTeamMember(user: CurrentUser | null, activeCount: number): boolean {
  return isAdmin(user) && activeCount < MAX_TEAM_MEMBERS;
}
