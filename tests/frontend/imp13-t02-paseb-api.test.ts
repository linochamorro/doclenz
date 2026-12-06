/**
 * `IMP13-T02` · Pase B · hooks/API reales de respaldo y recuperación.
 *
 * RED → GREEN: `GET settings/backups`, descarga del `.zip` con nombre real y
 * `POST settings/restore` multipart (`backup_name` o `file`). Datos sintéticos.
 */

import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { API_BASE } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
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

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("IMP13-T02 · CA-03 · hooks de respaldo", () => {
  it("1. useBackups consulta la lista real con cookie", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    const payload = {
      backups: [
        {
          filename: "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
          created_at: "2026-12-06T10:00:00+00:00",
          size_bytes: 2048,
        },
      ],
    };
    fetchMock.mockResolvedValue(jsonResponse(payload));

    const { result } = renderHook(() => actual.useBackups(), { wrapper: QueryProvider });

    await waitFor(() => expect(result.current.data).toEqual(payload));
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.backups()}`);
    expect(init.credentials).toBe("include");
  });

  it("2. useDownloadBackup descarga el zip y conserva el nombre real", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    const filename = "doclenz-backup-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.zip";
    const blob = new Blob(["zip"], { type: "application/zip" });
    fetchMock.mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ "Content-Disposition": `attachment; filename="${filename}"` }),
      blob: async () => blob,
    });
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:backup");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    const { result } = renderHook(() => actual.useDownloadBackup(), {
      wrapper: QueryProvider,
    });

    let output: { filename: string } | undefined;
    await act(async () => {
      output = await result.current.mutateAsync(filename);
    });

    expect(output?.filename).toBe(filename);
    expect(click).toHaveBeenCalledTimes(1);
    const [url] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.downloadBackup(filename)}`);
  });

  it("3. useRestoreBackup envía multipart con `backup_name`", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    const response = {
      restored_documents: 3,
      restored_receipts: 4,
      pre_restore_backup: "doclenz-backup-preventivo.zip",
    };
    fetchMock.mockResolvedValue(jsonResponse(response));

    const { result } = renderHook(() => actual.useRestoreBackup(), {
      wrapper: QueryProvider,
    });

    await act(async () => {
      await result.current.mutateAsync({
        backupName: "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
      });
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.restore()}`);
    expect(init.method).toBe("POST");
    const body = init.body as FormData;
    expect(body).toBeInstanceOf(FormData);
    expect(body.get("backup_name")).toBe(
      "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
    );
    expect(body.get("file")).toBeNull();
  });

  it("4. useRestoreBackup envía multipart con `file`", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    fetchMock.mockResolvedValue(
      jsonResponse({
        restored_documents: 1,
        restored_receipts: 1,
        pre_restore_backup: "doclenz-backup-preventivo.zip",
      }),
    );

    const { result } = renderHook(() => actual.useRestoreBackup(), {
      wrapper: QueryProvider,
    });
    const file = new File(["zip-sintetico"], "respaldo.zip", {
      type: "application/zip",
    });

    await act(async () => {
      await result.current.mutateAsync({ file });
    });

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const body = init.body as FormData;
    expect(body.get("file")).toBeInstanceOf(File);
    expect((body.get("file") as File).name).toBe("respaldo.zip");
    expect(body.get("backup_name")).toBeNull();
  });
});
