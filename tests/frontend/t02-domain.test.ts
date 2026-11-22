import { describe, expect, it } from "vitest";

import {
  MAX_UPLOAD_BYTES,
  QUOTA_ALERT_RATIO,
  quotaLevel,
  quotaPercent,
  validateUpload,
} from "../../frontend/src/shared/domain/quotas";
import {
  MAX_TEAM_MEMBERS,
  canAddTeamMember,
  canDeleteDocument,
  canEditProfiles,
  canManageSystem,
  canManageTeam,
  canRunEvals,
  isAdmin,
  type CurrentUser,
} from "../../frontend/src/shared/domain/rbac";
import {
  ALLOWED_EXTENSIONS,
  extensionOf,
  isAllowedExtension,
} from "../../frontend/src/shared/domain/upload";

const MB = 1024 * 1024;

const admin: CurrentUser = { id: "u-admin", role: "admin" };
const user: CurrentUser = { id: "u-user", role: "user" };

describe("dominio: cuota y validación de subida", () => {
  it("acepta un archivo de exactamente 50 MB", () => {
    expect(MAX_UPLOAD_BYTES).toBe(50 * MB);
    expect(validateUpload({ size: MAX_UPLOAD_BYTES, name: "exacto.pdf" }, 0, 512)).toEqual({
      ok: true,
    });
  });

  it("rechaza un archivo de más de 50 MB con file_too_large", () => {
    expect(validateUpload({ size: MAX_UPLOAD_BYTES + 1, name: "grande.pdf" }, 0, 512)).toEqual({
      ok: false,
      reason: "file_too_large",
    });
  });

  it("marca alerta al 85 % y bloqueo al 100 % de la cuota", () => {
    expect(QUOTA_ALERT_RATIO).toBe(0.85);
    expect(quotaPercent(435.2, 512)).toBe(85);
    expect(quotaLevel(435.2, 512)).toBe("alert");
    expect(quotaPercent(512, 512)).toBe(100);
    expect(quotaLevel(512, 512)).toBe("blocked");
    expect(quotaLevel(100, 512)).toBe("ok");
  });

  it("rechaza la subida cuando la cuota ya está agotada", () => {
    expect(validateUpload({ size: 1024, name: "pequeno.pdf" }, 512, 512)).toEqual({
      ok: false,
      reason: "quota_exceeded",
    });
  });

  it("aplica validación combinada con prioridad del tamaño de archivo", () => {
    expect(validateUpload({ size: MAX_UPLOAD_BYTES + 1, name: "grande.pdf" }, 512, 512)).toEqual({
      ok: false,
      reason: "file_too_large",
    });
  });
});

describe("dominio: RBAC", () => {
  it("el admin puede eliminar cualquier documento", () => {
    expect(isAdmin(admin)).toBe(true);
    expect(canDeleteDocument(admin, { uploaded_by: "u-user" })).toBe(true);
    expect(canDeleteDocument(admin, { uploaded_by: "otro" })).toBe(true);
  });

  it("el user solo elimina documentos propios", () => {
    expect(isAdmin(user)).toBe(false);
    expect(canDeleteDocument(user, { uploaded_by: "u-user" })).toBe(true);
    expect(canDeleteDocument(user, { uploaded_by: "u-admin" })).toBe(false);
  });

  it("el anónimo no elimina ningún documento", () => {
    expect(canDeleteDocument(null, { uploaded_by: "u-user" })).toBe(false);
    expect(canDeleteDocument(null, { uploaded_by: "u-admin" })).toBe(false);
  });

  it("reserva gestión de perfiles, evals, equipo y sistema al admin", () => {
    expect(canEditProfiles(admin)).toBe(true);
    expect(canRunEvals(admin)).toBe(true);
    expect(canManageTeam(admin)).toBe(true);
    expect(canManageSystem(admin)).toBe(true);
    expect(canEditProfiles(user)).toBe(false);
    expect(canRunEvals(user)).toBe(false);
    expect(canManageTeam(user)).toBe(false);
    expect(canManageSystem(user)).toBe(false);
    expect(canManageSystem(null)).toBe(false);
  });

  it("limita el equipo a 4 miembros activos y solo admin puede añadir", () => {
    expect(MAX_TEAM_MEMBERS).toBe(4);
    expect(canAddTeamMember(admin, 3)).toBe(true);
    expect(canAddTeamMember(admin, 4)).toBe(false);
    expect(canAddTeamMember(admin, 5)).toBe(false);
    expect(canAddTeamMember(user, 0)).toBe(false);
    expect(canAddTeamMember(null, 0)).toBe(false);
  });
});

describe("dominio: extensiones permitidas", () => {
  it("extrae la extensión en minúsculas sin punto", () => {
    expect(extensionOf("Factura.PDF")).toBe("pdf");
    expect(extensionOf("nota.md")).toBe("md");
    expect(extensionOf("sin_extension")).toBe("");
  });

  it("acepta todos los formatos declarados y rechaza el resto", () => {
    for (const ext of ALLOWED_EXTENSIONS) {
      expect(isAllowedExtension(`archivo.${ext.toUpperCase()}`)).toBe(true);
    }
    expect(isAllowedExtension("malware.exe")).toBe(false);
    expect(isAllowedExtension("vector.svg")).toBe(false);
    expect(isAllowedExtension("sin_extension")).toBe(false);
  });
});
