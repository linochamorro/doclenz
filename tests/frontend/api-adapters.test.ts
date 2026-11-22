/** CA-09: adaptadores de la respuesta real de la API v1 a los DTO de la UI. */

import { describe, expect, it } from "vitest";

import {
  adaptDocumentDetail,
  adaptFieldPatches,
  adaptProfileList,
} from "../../frontend/src/shared/api/adapters";

describe("adaptadores de contratos reales -> UI", () => {
  it("convierte el detalle con extracted_text/key en pages.text/fields.name", () => {
    const detail = adaptDocumentDetail({
      id: "d1",
      title: "Suiza Labs",
      profile_id: "invoice",
      uploaded_by: "admin",
      document_date: null,
      ocr_status: "ready",
      page_count: 1,
      created_at: "2026-11-22T00:00:00",
      pages: [{ page_number: 1, extracted_text: "Suiza Labs factura" }],
      fields: [
        { key: "total", extracted_value: "48,75", corrected_value: "48,80" },
      ],
    });
    expect(detail.pages[0].text).toBe("Suiza Labs factura");
    expect(detail.fields[0]).toMatchObject({ name: "total", value: "48,80" });
    expect(detail.status).toBe("ready");
  });

  it("normaliza perfiles en lista o envelope y mapea campos a reglas", () => {
    const list = adaptProfileList([
      {
        id: "p1",
        slug: "invoice",
        name_es: "Factura",
        name_en: "Invoice",
        description: null,
        is_system_default: true,
        fields: [
          {
            key: "total",
            label_es: "Total",
            label_en: "Total",
            field_type: "currency",
            required: true,
          },
        ],
      },
    ]);
    expect(list.total).toBe(1);
    expect(list.items[0].name).toBe("Factura");
    expect(list.items[0].rules[0]).toMatchObject({ name: "total", type: "currency", required: true });
  });

  it("traduce las correcciones de la UI al contrato key/corrected_value", () => {
    expect(adaptFieldPatches([{ name: "total", value: "48,80" }])).toEqual([
      { key: "total", corrected_value: "48,80" },
    ]);
  });
});
