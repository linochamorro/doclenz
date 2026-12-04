"""Provision the isolated SQLite database and SUNAT receipt fixtures for the E2E run.

Executed with the backend virtualenv (``uv run --project backend python ...``) so it
can reuse the real persistence, hashing, seed and OCR libraries without installing
anything. It never writes outside the harness work directory.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SCRIPT_DIR.parents[2]
sys.path.insert(0, str(_PROJECT_ROOT / "backend"))
# IMP2-T03: los cuatro layouts SUNAT y la constancia negativa se toman del corpus
# sintético canónico de Evals (tests/evals/synthetic_receipts.py y su dataset).
sys.path.insert(0, str(_PROJECT_ROOT / "tests" / "evals"))

from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Base, SystemSettings
from app.adapters.db.seed import seed_database
from app.modules.auth.security import hash_password
from app.modules.evals.dataset import (
    PAYMENT_GATEWAY_NOTICE,
    THERMAL_POS,
)
from sqlalchemy import update
from synthetic_receipts import (
    SYNTHETIC_BINARY_FIXTURES,
    render_layout_pdf,
    render_thermal_png,
)

FTS_STATEMENTS = (
    "CREATE VIRTUAL TABLE document_chunks_fts USING "
    "fts5(document_chunk_id UNINDEXED, content)",
    "CREATE TRIGGER document_chunks_fts_insert AFTER INSERT ON document_chunks "
    "BEGIN INSERT INTO document_chunks_fts(document_chunk_id, content) "
    "VALUES (new.id, new.content); END",
    "CREATE TRIGGER document_chunks_fts_update AFTER UPDATE OF content "
    "ON document_chunks BEGIN DELETE FROM document_chunks_fts "
    "WHERE document_chunk_id=old.id; INSERT INTO document_chunks_fts "
    "(document_chunk_id, content) VALUES (new.id, new.content); END",
    "CREATE TRIGGER document_chunks_fts_delete AFTER DELETE ON document_chunks "
    "BEGIN DELETE FROM document_chunks_fts "
    "WHERE document_chunk_id=old.id; END",
    # Invariantes de cuenta: viven en la migración Alembic, no en create_all.
    "CREATE TRIGGER users_insert_invariants BEFORE INSERT ON users WHEN NEW.is_active=1 "
    "BEGIN "
    "SELECT CASE WHEN (SELECT count(*) FROM users WHERE is_active=1)>=4 "
    "THEN RAISE(ABORT, 'four active accounts maximum') END; "
    "SELECT CASE WHEN NEW.role='admin' AND (SELECT count(*) FROM users WHERE is_active=1 AND role='admin')>=1 "
    "THEN RAISE(ABORT, 'single active admin') END; "
    "SELECT CASE WHEN NEW.role='user' AND (SELECT count(*) FROM users WHERE is_active=1 AND role='user')>=3 "
    "THEN RAISE(ABORT, 'maximum three active users') END; "
    "SELECT CASE WHEN NEW.role='user' AND (SELECT count(*) FROM users WHERE is_active=1 AND role='admin')=0 "
    "THEN RAISE(ABORT, 'active admin required') END; END",
    "CREATE TRIGGER users_update_invariants BEFORE UPDATE OF role, is_active ON users "
    "WHEN NEW.is_active=1 BEGIN "
    "SELECT CASE WHEN (SELECT count(*) FROM users WHERE is_active=1 AND id<>OLD.id)>=4 "
    "THEN RAISE(ABORT, 'four active accounts maximum') END; "
    "SELECT CASE WHEN NEW.role='admin' AND (SELECT count(*) FROM users WHERE is_active=1 AND role='admin' AND id<>OLD.id)>=1 "
    "THEN RAISE(ABORT, 'single active admin') END; "
    "SELECT CASE WHEN NEW.role='user' AND (SELECT count(*) FROM users WHERE is_active=1 AND role='user' AND id<>OLD.id)>=3 "
    "THEN RAISE(ABORT, 'maximum three active users') END; "
    "SELECT CASE WHEN NEW.role='user' AND (SELECT count(*) FROM users WHERE is_active=1 AND role='admin' AND id<>OLD.id)=0 "
    "THEN RAISE(ABORT, 'active admin required') END; END",
    "CREATE TRIGGER users_delete_last_admin BEFORE DELETE ON users "
    "WHEN OLD.is_active=1 AND OLD.role='admin' AND "
    "(SELECT count(*) FROM users WHERE is_active=1 AND role='admin' AND id<>OLD.id)=0 "
    "BEGIN SELECT RAISE(ABORT, 'active admin required'); END",
    "CREATE TRIGGER users_update_last_admin BEFORE UPDATE OF role, is_active ON users "
    "WHEN OLD.is_active=1 AND OLD.role='admin' AND "
    "(NEW.is_active=0 OR NEW.role<>'admin') AND "
    "(SELECT count(*) FROM users WHERE is_active=1 AND role='admin' AND id<>OLD.id)=0 "
    "BEGIN SELECT RAISE(ABORT, 'active admin required'); END",
)

# Comprobantes sintéticos peruanos (100 % ficticios). Se imprimen con tipografía
# real para que el OCR local (RapidOCR) lea tildes y eñe exactamente igual que en
# una corrida humana; el PDF digital conserva la capa de texto nativa.
FACTURA = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Inversiones Ñandú S.A.C.
DIRECCION: Av. Los Álamos 123, Ñuñoa
FECHA DE EMISION: 14/05/2026
HORA: 10:35
VENCIMIENTO: 2026-05-25
MONEDA: PEN
FORMA DE PAGO: Contado
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 1000.00
IGV: 180.00
TOTAL: 1180.00
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1000.00
"""

BOLETA = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Dirección: Jr. Ángeles 45, Ñuñoa
Fecha de emisión: 2026-05-15
Hora: 11:20
MONEDA: PEN
Serie B002-00000077
CLIENTE: DNI 12345678 Ana Núñez
Subtotal: 50.00
IGV: 9.00
Total: 59.00
1 UNI Cuaderno ágil 25.00 25.00
2 UNI Lápiz fino 12.00 24.00
"""

CARTA = """\
Estimados señores:
Les escribo para confirmar la reunión de trabajo del próximo lunes en nuestras
oficinas de Ñuñoa y revisar el estado del proyecto con el equipo.
Quedo atento a su respuesta.
Atentamente,
Ana Núñez
"""

# IMP3-T03 (CA-06): comprobante sintético con IGV(18.00) entre paréntesis sin
# símbolo de porcentaje. Debe extraer subtotal 233.73, IGV 42.07 y total 275.80
# sin falso TOTAL_MISMATCH.
IGV_BOLETA = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Dirección: Jr. Las Gardenias 123, Lima
Fecha de emisión: 2026-05-16
Hora: 12:45
MONEDA: PEN
Serie B003-00000100
CLIENTE: DNI 11223344 Luis Torres
Gravada: S/ 233.73
IGV(18.00): S/ 42.07
TOTAL A PAGAR: S/ 275.80
1 UNI Producto sintético A 100.00 100.00
2 UNI Producto sintético B 133.73 133.73
"""

# IMP3-T03 (CA-06): boleta sintética importada con éxito pero con alerta de
# validación TOTAL_MISMATCH (subtotal + IGV != total) para la página /import-review.
ALERTA_BOLETA = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Fecha de emisión: 2026-05-16
MONEDA: PEN
Serie B003-00000103
CLIENTE: DNI 11223344 Luis Torres
Subtotal: S/ 100.00
IGV: S/ 18.00
TOTAL: S/ 999.00
1 UNI Producto de prueba 100.00 100.00
"""

# IMP5-T04 (`A02`/`A05`): factura sintética de DOS páginas. La segunda página
# lleva un token único que permite verificar que `?page=2` devuelve otra imagen
# y que la cita de búsqueda abre página y fragmento exactos.
FACTURA_MULTIPAGINA = FACTURA.replace(
    "SERIE: F001  CORRELATIVO: 00012345", "SERIE: F001  CORRELATIVO: 00077777"
)
ANEXO_MULTIPAGINA = """\
ANEXO DE LA FACTURA F001-00077777
ZZMP2026PAGINA2
Detalle adicional de la operacion registrada en la segunda pagina del comprobante.
"""

# IMP10-T02 (S66 / CA-04): factura sintética con logotipo de DOS líneas y
# eslogan por encima de la razón social completa. El parser debe devolver la
# razón social societaria ubicada justo encima de `RUC:` y nunca una línea del
# logo ni el eslogan. 100 % ficticia; el RUC es válido módulo 11.
EMISOR_LOGO = """\
SALUD TOTAL
CLINICA INTEGRAL
Cuidamos tu bienestar
INVERSIONES SALUD TOTAL S.A.C.
RUC: 20123456786
FACTURA ELECTRONICA
DIRECCION: Av. Los Jardines 456, Lima
FECHA DE EMISION: 2026-06-10
SERIE: F010  CORRELATIVO: 00042424
CLIENTE: DNI 44556677 Rosa Medina
SUBTOTAL: 500.00
IGV: 90.00
TOTAL: 590.00
1 UNI Consulta medica 300.00 300.00
2 UNI Examen de laboratorio 200.00 200.00
"""

# IMP10-T02 (S68/S69 / CA-05): boleta sintética con un token único en el texto
# para que la búsqueda real (FTS) localice exactamente los comprobantes creados
# por cada escenario. `correlative` y `token` se parametrizan por archivo.
BULK_BOLETA = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Direccion: Jr. Los Olivos 321, Lima
Fecha de emision: 2026-06-12
Hora: 09:30
MONEDA: PEN
Serie B010-{correlative}
CLIENTE: DNI 70123456 Marta Quispe
Subtotal: 120.00
IGV: 21.60
Total: 141.60
1 UNI Servicio de prueba temporal 120.00 120.00
{token}
"""


def _font(size: int):
    from PIL import ImageFont

    windir = os.environ.get("WINDIR", "")
    for candidate in (
        Path(windir) / "Fonts" / "arial.ttf" if windir else None,
        Path(windir) / "Fonts" / "segoeui.ttf" if windir else None,
    ):
        if candidate is not None and candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _render_text_image(lines: list[str], size: tuple[int, int] = (1500, 900)) -> bytes:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = _font(30)
    y = 20
    for line in lines:
        draw.text((30, y), line, fill="black", font=font)
        y += 52
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _digital_pdf(text: str) -> bytes:
    import pymupdf

    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    y = 40
    for line in text.splitlines():
        # `helv` conserva tildes y eñe en la capa de texto extraíble.
        page.insert_text((40, y), line, fontname="helv", fontsize=11)
        y += 22
    payload = document.tobytes()
    document.close()
    return payload


def _multipage_pdf(pages: list[str]) -> bytes:
    """PDF digital sintético con una página por bloque de texto."""

    import pymupdf

    document = pymupdf.open()
    for text in pages:
        page = document.new_page(width=595, height=842)
        y = 40
        for line in text.splitlines():
            page.insert_text((40, y), line, fontname="helv", fontsize=11)
            y += 22
    payload = document.tobytes()
    document.close()
    return payload


def _render_thermal_ticket(text: str) -> bytes:
    """Ticket térmico sintético en PNG: layout vertical, estrecho y con ruido.

    Parte del mismo fixture canónico ``THERMAL_POS`` que consume
    ``tests/evals/synthetic_receipts.py``. Se renderiza a mayor resolución con
    tipografía TrueType para que el OCR local lea tildes y ``ñ`` y pueda
    verificar la extracción completa en pantalla; el PNG canónico de Evals se
    genera igualmente como ``thermal_canonical_png`` para trazabilidad.
    """

    from PIL import Image, ImageDraw

    lines = text.splitlines()
    image = Image.new("RGB", (1100, 70 + 54 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    font = _font(30)
    for index, line in enumerate(lines):
        draw.text((28, 24 + index * 54), line, fill="black", font=font)
    # Ruido visual tenue en el margen derecho (simula impresión térmica): no
    # interpela las líneas de texto, de modo que el OCR conserva los campos.
    for index in range(len(lines)):
        y = 30 + index * 54
        draw.line((995, y, 1060 + (index % 3) * 8, y), fill=(232, 232, 232), width=2)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _make_fixtures(fixtures: Path) -> dict[str, str]:
    from PIL import Image, ImageDraw

    fixtures.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, str] = {}

    factura = fixtures / "factura-sunat.pdf"
    factura.write_bytes(_digital_pdf(FACTURA))
    manifest["factura_pdf"] = factura.name

    boleta = fixtures / "boleta-sunat.png"
    boleta.write_bytes(_render_text_image(BOLETA.splitlines()))
    manifest["boleta_png"] = boleta.name

    carta = fixtures / "carta-no-comprobante.pdf"
    carta.write_bytes(_digital_pdf(CARTA))
    manifest["carta_pdf"] = carta.name

    # Imagen casi en blanco: sin señal alfanumérica legible para el OCR.
    borrosa = fixtures / "imagen-borrosa.png"
    blurred = Image.new("RGB", (900, 600), "white")
    draw = ImageDraw.Draw(blurred)
    draw.rectangle((160, 240, 740, 360), fill=(248, 248, 248))
    buffer = io.BytesIO()
    blurred.save(buffer, format="PNG")
    borrosa.write_bytes(buffer.getvalue())
    manifest["borrosa_png"] = borrosa.name

    nota = fixtures / "nota.txt"
    nota.write_text("Suiza Labs: nota de prueba que no es un comprobante.\n", encoding="utf-8")
    manifest["text_txt"] = nota.name

    fake_pdf = fixtures / "falso.pdf"
    fake_pdf.write_text("Este texto no es un PDF real; solo tiene la extension.\n", encoding="utf-8")
    manifest["fake_pdf"] = fake_pdf.name

    oversized = fixtures / "demasiado-grande.pdf"
    with oversized.open("wb") as sink:
        sink.write(b"%PDF-1.7\n")
        remaining = 50_000_100 - 9
        while remaining > 0:
            chunk = min(remaining, 1024 * 1024)
            sink.write(b"0" * chunk)
            remaining -= chunk
    manifest["oversized_pdf"] = oversized.name

    empty = fixtures / "empty-folder"
    empty.mkdir(exist_ok=True)
    manifest["empty_folder"] = empty.name

    nested = fixtures / "nested-folder"
    nested.mkdir(exist_ok=True)
    shutil.copy2(factura, nested / "factura-nivel-alto.pdf")
    sub = nested / "sub"
    sub.mkdir(exist_ok=True)
    shutil.copy2(boleta, sub / "boleta-anidada.png")
    manifest["nested_folder"] = nested.name

    mixed = fixtures / "mixed-folder"
    mixed.mkdir(exist_ok=True)
    shutil.copy2(factura, mixed / "factura-valida.pdf")
    shutil.copy2(boleta, mixed / "boleta-valida.png")
    shutil.copy2(carta, mixed / "carta-no-comprobante.pdf")
    shutil.copy2(borrosa, mixed / "imagen-borrosa.png")
    shutil.copy2(nota, mixed / "nota.txt")
    manifest["mixed_folder"] = mixed.name

    # IMP3-T03 (CA-06): comprobante IGV(18.00) para subida individual al visor.
    igv = fixtures / "boleta-igv-18.pdf"
    igv.write_bytes(_digital_pdf(IGV_BOLETA))
    manifest["igv_pdf"] = igv.name

    # IMP5-T04 (`A04`): factura sintética de reemplazo para «Volver a cargar».
    reemplazo = fixtures / "factura-reemplazo.pdf"
    reemplazo.write_bytes(
        _digital_pdf(
            FACTURA.replace(
                "SERIE: F001  CORRELATIVO: 00012345",
                "SERIE: F009  CORRELATIVO: 00088888",
            )
        )
    )
    manifest["factura_reemplazo_pdf"] = reemplazo.name

    # IMP5-T04 (`A02`/`A05`): factura de dos páginas con token único en la
    # segunda página para verificar `?page=2` y las citas `?page&chunk`.
    multipagina = fixtures / "factura-multipagina.pdf"
    multipagina.write_bytes(_multipage_pdf([FACTURA_MULTIPAGINA, ANEXO_MULTIPAGINA]))
    manifest["multipage_pdf"] = multipagina.name

    # IMP10-T02 (S66 / CA-04): logotipo en dos líneas + eslogan + razón social
    # completa justo encima del RUC del emisor.
    emisor_logo = fixtures / "factura-emisor-logo.pdf"
    emisor_logo.write_bytes(_digital_pdf(EMISOR_LOGO))
    manifest["issuer_logo_pdf"] = emisor_logo.name

    # IMP10-T02 (S68/S69 / CA-05): comprobantes temporales con token único para
    # marcar y borrar en lote desde Biblioteca y Búsqueda.
    for key, filename, correlative, token in (
        ("bulk_library_a_pdf", "bulk-library-a.pdf", "00091001", "ZZIM10LIB2026BULK"),
        ("bulk_library_b_pdf", "bulk-library-b.pdf", "00091002", "ZZIM10LIB2026BULK"),
        ("bulk_search_a_pdf", "bulk-search-a.pdf", "00092001", "ZZIM10SEARCH2026BULK"),
        ("bulk_search_b_pdf", "bulk-search-b.pdf", "00092002", "ZZIM10SEARCH2026BULK"),
    ):
        bulk = fixtures / filename
        bulk.write_bytes(
            _digital_pdf(BULK_BOLETA.format(correlative=correlative, token=token))
        )
        manifest[key] = bulk.name

    # IMP3-T03 (CA-06): carpeta sintética mixta para /import-review:
    # 2 correctos + 1 con alerta de validación + 1 ilegible + 1 omitido.
    review = fixtures / "review-folder"
    review.mkdir(exist_ok=True)
    shutil.copy2(factura, review / "factura-valida.pdf")
    shutil.copy2(boleta, review / "boleta-valida.png")
    alerta = review / "boleta-con-alerta.pdf"
    alerta.write_bytes(_digital_pdf(ALERTA_BOLETA))
    shutil.copy2(carta, review / "carta-no-comprobante.pdf")
    shutil.copy2(borrosa, review / "imagen-borrosa.png")
    shutil.copy2(nota, review / "nota.txt")
    manifest["review_folder"] = review.name

    # IMP2-T03 (CA-06): cuatro layouts SUNAT sintéticos del corpus de Evals más
    # el negativo de pasarela de pago. Todos los RUCs son ficticios y válidos
    # módulo 11; no se usa ningún dato privado ni archivo real.
    thermal = fixtures / "boleta-ticket-termico.png"
    thermal.write_bytes(_render_thermal_ticket(THERMAL_POS))
    manifest["thermal_png"] = thermal.name

    canonical = fixtures / "boleta-ticket-termico-evals.png"
    canonical.write_bytes(render_thermal_png(THERMAL_POS))
    manifest["thermal_canonical_png"] = canonical.name

    ose = fixtures / "boleta-ose-efact.pdf"
    ose.write_bytes(SYNTHETIC_BINARY_FIXTURES["ose"])
    manifest["ose_pdf"] = ose.name

    retail = fixtures / "boleta-retail-bh37.pdf"
    retail.write_bytes(SYNTHETIC_BINARY_FIXTURES["retail"])
    manifest["retail_pdf"] = retail.name

    a4 = fixtures / "factura-a4-sunat-sol.pdf"
    a4.write_bytes(SYNTHETIC_BINARY_FIXTURES["a4"])
    manifest["a4_pdf"] = a4.name

    gateway = fixtures / "constancia-pasarela.pdf"
    gateway.write_bytes(render_layout_pdf(PAYMENT_GATEWAY_NOTICE))
    manifest["gateway_pdf"] = gateway.name

    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--storage", required=True)
    parser.add_argument("--db-file", required=True)
    args = parser.parse_args()

    project_root = Path(args.project_root)
    workdir = Path(args.workdir)
    storage = Path(args.storage)
    db_file = Path(args.db_file)
    storage.mkdir(parents=True, exist_ok=True)
    workdir.mkdir(parents=True, exist_ok=True)

    manifest = _make_fixtures(workdir / "fixtures")
    database_url = f"sqlite:///{db_file.as_posix()}"
    engine = make_engine(database_url)
    Base.metadata.create_all(engine)
    if engine.dialect.name == "sqlite":
        with engine.begin() as connection:
            for statement in FTS_STATEMENTS:
                connection.exec_driver_sql(statement)

    sessions = make_session_factory(engine)
    seed_database(
        sessions,
        hash_password(os.environ["DOCLENZ_E2E_ADMIN_PASSWORD"]),
        hash_password(os.environ["DOCLENZ_E2E_USER_PASSWORD"]),
    )
    with sessions.begin() as session:
        session.execute(
            update(SystemSettings)
            .where(SystemSettings.id == "default")
            .values(
                storage_path=str(storage),
                quota_bytes=2048 * 1024 * 1024,
                llm_enabled=False,
                llm_provider="disabled",
                semantic_enabled=True,
            )
        )
    engine.dispose(close=True)

    payload = {
        "fixtures": manifest,
        "fixtures_dir": (workdir / "fixtures").relative_to(project_root).as_posix(),
        "imports_dir": (workdir / "imports").relative_to(project_root).as_posix(),
        "db_file": db_file.relative_to(project_root).as_posix(),
    }
    print("E2E_MANIFEST=" + json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
