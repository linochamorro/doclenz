/**
 * `IMP20-T02` · endpoints y hooks reales de `CA-01` y `CA-04`.
 *
 * RED → GREEN: `DELETE settings/backups/{filename}`, status/inspect/apply de
 * actualización (multipart con `file` y `confirm="true"`), invalidación de
 * caché y códigos de error estables. Datos 100 % sintéticos.
 */

import { act, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "../../frontend/node_modules/@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, API_BASE } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { keys, useApplyUpdate, useDeleteBackup, useInspectUpdate, useUpdateStatus } from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

const fetchMock = vi.fn();

function jsonResponse(payload: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers({ "Content-Type": "application/json" }),
    json: async () => payload,
    blob: async () => new Blob([JSON.stringify(payload)]),
  };
}

function rel(...parts: string[]): string {
  return `/${parts.join("/")}`;
}

function apiPath(...parts: string[]): string {
  return `${API_BASE}${rel(...parts)}`;
}

const statusPayload = {
  current_version: "1.0.0",
  update_supported: true,
  last_update_status: null,
};

const inspection = {
  valid: true,
  current_version: "1.0.0",
  target_version: "1.1.0",
  file_count: 12,
  total_bytes: 2048,
  sha256_verified: true,
  is_same_version: false,
  is_downgrade: false,
};

const applyPayload = {
  status: "applied",
  previous_version: "1.0.0",
  target_version: "1.1.0",
  backup_created: true,
  restart_required: false,
};

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("IMP20-T02 · endpoints de respaldo y actualización", () => {
  it("1. deleteBackup codifica el filename en la ruta y expone status/inspect/apply", () => {
    const filename = "doclenz-backup-20261214-01.zip";
    expect(endpoints.deleteBackup(filename)).toBe(rel("settings", "backups", filename));
    expect(endpoints.deleteBackup("nombre raro/archivo.zip")).toBe(
      rel("settings", "backups", encodeURIComponent("nombre raro/archivo.zip")),
    );
    expect(endpoints.deleteBackup("nombre raro/archivo.zip")).not.toContain("../");
    expect(endpoints.updateStatus()).toBe(rel("settings", "update", "status"));
    expect(endpoints.updateInspect()).toBe(rel("settings", "update", "inspect"));
    expect(endpoints.updateApply()).toBe(rel("settings", "update", "apply"));
  });
});

describe("IMP20-T02 · hooks de respaldo", () => {
  it("2. useDeleteBackup hace DELETE, devuelve void e invalida backups y quota", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    const filename = "doclenz-backup-20261214-01.zip";
    fetchMock.mockResolvedValue(jsonResponse(null, 204));
    const client = new QueryClient({
      defaultOptions: { queries: { retry: 0, refetchOnWindowFocus: false } },
    });
    const invalidate = vi.spyOn(client, "invalidateQueries");
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
    const { result } = renderHook(() => actual.useDeleteBackup(), { wrapper });

    let output: void | undefined;
    await act(async () => {
      output = await result.current.mutateAsync(filename);
    });

    expect(output).toBeUndefined();
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.deleteBackup(filename)}`);
    expect(init.method).toBe("DELETE");
    expect(init.credentials).toBe("include");
    expect(init.body).toBeUndefined();
    expect(invalidate).toHaveBeenCalledWith({ queryKey: keys.backups });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: keys.quota });
  });
});

describe("IMP20-T02 · hooks de actualización del sistema", () => {
  it("3. useUpdateStatus consulta el estado con cookie y respeta enabled=false", async () => {
    fetchMock.mockResolvedValue(jsonResponse(statusPayload));
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryProvider retry={0}>{children}</QueryProvider>
    );
    const { result, unmount } = renderHook(() => useUpdateStatus(true), { wrapper });

    await waitFor(() => expect(result.current.data).toEqual(statusPayload));
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(apiPath("settings", "update", "status"));
    expect(init.method).toBe("GET");
    expect(init.credentials).toBe("include");
    unmount();

    fetchMock.mockClear();
    const disabled = renderHook(() => useUpdateStatus(false), { wrapper });
    await act(async () => {
      await Promise.resolve();
    });
    expect(fetchMock).not.toHaveBeenCalled();
    expect(disabled.result.current.fetchStatus).toBe("idle");
  });

  it("4. useInspectUpdate envía multipart con `file` y devuelve la inspección", async () => {
    fetchMock.mockResolvedValue(jsonResponse(inspection));
    const { result } = renderHook(() => useInspectUpdate(), {
      wrapper: ({ children }: { children: ReactNode }) => (
        <QueryProvider retry={0}>{children}</QueryProvider>
      ),
    });
    const file = new File(["zip-sintetico"], "doclenz-update-v1.1.0.zip", {
      type: "application/zip",
    });

    let output: typeof inspection | undefined;
    await act(async () => {
      output = await result.current.mutateAsync(file);
    });

    expect(output).toEqual(inspection);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.updateInspect()}`);
    expect(init.method).toBe("POST");
    expect(init.credentials).toBe("include");
    const body = init.body as FormData;
    expect(body).toBeInstanceOf(FormData);
    expect(body.get("file")).toBeInstanceOf(File);
    expect((body.get("file") as File).name).toBe("doclenz-update-v1.1.0.zip");
    expect(body.get("confirm")).toBeNull();
  });

  it("5. useInspectUpdate propaga el código estable del backend en ApiError", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({ detail: { code: "UPDATE_HASH_MISMATCH" } }, 422),
    );
    const { result } = renderHook(() => useInspectUpdate(), {
      wrapper: ({ children }: { children: ReactNode }) => (
        <QueryProvider retry={0}>{children}</QueryProvider>
      ),
    });
    const file = new File(["zip-sintetico"], "doclenz-update.zip", {
      type: "application/zip",
    });

    await expect(result.current.mutateAsync(file)).rejects.toMatchObject({
      status: 422,
      code: "UPDATE_HASH_MISMATCH",
    });
  });

  it("6. useApplyUpdate envía `file` + `confirm=true` e invalida el status", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    fetchMock.mockResolvedValue(jsonResponse(applyPayload));
    const client = new QueryClient({
      defaultOptions: { queries: { retry: 0, refetchOnWindowFocus: false } },
    });
    const invalidate = vi.spyOn(client, "invalidateQueries");
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
    const { result } = renderHook(() => actual.useApplyUpdate(), { wrapper });
    const file = new File(["zip-sintetico"], "doclenz-update-v1.1.0.zip", {
      type: "application/zip",
    });

    let output: typeof applyPayload | undefined;
    await act(async () => {
      output = await result.current.mutateAsync(file);
    });

    expect(output).toEqual(applyPayload);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.updateApply()}`);
    expect(init.method).toBe("POST");
    expect(init.credentials).toBe("include");
    const body = init.body as FormData;
    expect(body).toBeInstanceOf(FormData);
    expect((body.get("file") as File).name).toBe("doclenz-update-v1.1.0.zip");
    expect(body.get("confirm")).toBe("true");
    expect(invalidate).toHaveBeenCalledWith({ queryKey: keys.updateStatus });
  });

  it("7. useUpdateStatus propaga errores HTTP como ApiError", async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: "No autorizado" }, 403));
    const { result } = renderHook(() => useUpdateStatus(true), {
      wrapper: ({ children }: { children: ReactNode }) => (
        <QueryProvider retry={0}>{children}</QueryProvider>
      ),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toBeInstanceOf(ApiError);
    expect((result.current.error as ApiError).status).toBe(403);
  });
});
