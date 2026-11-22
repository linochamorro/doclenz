"""Provision the isolated SQLite database and realistic fixtures for the E2E run.

Executed with the backend virtualenv (`uv run --project backend python ...`) so it
can reuse the real persistence, hashing, seed and OCR-adjacent libraries without
installing anything. It never writes outside the harness work directory.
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

from sqlalchemy import update  # noqa: E402

from app.adapters.db.engine import make_engine, make_session_factory  # noqa: E402
from app.adapters.db.models import Base, SystemSettings  # noqa: E402
from app.adapters.db.seed import seed_database  # noqa: E402
from app.modules.auth.security import hash_password  # noqa: E402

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


def _render_text_image(lines: list[str], size: tuple[int, int] = (1200, 360)) -> bytes:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = _font(34)
    y = 24
    for line in lines:
        draw.text((28, y), line, fill="black", font=font)
        y += 56
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _make_fixtures(fixtures: Path) -> dict[str, str]:
    import pymupdf

    fixtures.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, str] = {}

    digital = fixtures / "digital.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((60, 90), "Suiza Labs", fontsize=22)
    page.insert_text((60, 130), "Factura 2026-001: atencion al cliente", fontsize=13)
    page.insert_text((60, 160), "Total: 129,50 EUR", fontsize=13)
    doc.save(str(digital))
    doc.close()
    manifest["digital_pdf"] = digital.name

    spanish_png = fixtures / "suiza-labs-atencion-nino-factura.png"
    spanish_png.write_bytes(
        _render_text_image(
            ["Suiza Labs: atencion, nino y factura", "Cliente: Ana Nunez", "Total: 48,75 EUR"]
        )
    )
    manifest["spanish_png"] = spanish_png.name

    scanned_pdf = fixtures / "scanned.pdf"
    image_bytes = spanish_png.read_bytes()
    doc = pymupdf.open()
    for number in range(3):
        page = doc.new_page(width=595, height=842)
        page.insert_image(pymupdf.Rect(0, 40, 595, 400), stream=image_bytes)
        page.insert_text((60, 470), f"Pagina escaneada {number + 1}", fontsize=12)
    doc.save(str(scanned_pdf))
    doc.close()
    manifest["scanned_pdf"] = scanned_pdf.name

    # POST-01: 100-page scanned PDF inside the verified product limits
    # (<=100 pages, <=40 Mpx/page, <=50 MB, <=200 files, <=512 MiB batch).
    intensive = fixtures / "intensive-scanned.pdf"
    small_image = _render_text_image(["Suiza Labs", "Factura intensiva"], size=(760, 240))
    doc = pymupdf.open()
    for _ in range(100):
        page = doc.new_page(width=595, height=842)
        page.insert_image(pymupdf.Rect(20, 20, 575, 200), stream=small_image)
    doc.save(str(intensive), deflate=True, garbage=3)
    doc.close()
    manifest["intensive_pdf"] = intensive.name

    note_txt = fixtures / "nota suiza ñ tildes espacios.txt"
    note_txt.write_text(
        "Suiza Labs\nAtencion al cliente: nino y factura\nImporte: 48,75 EUR\n",
        encoding="utf-8",
    )
    manifest["accent_txt"] = note_txt.name

    note_md = fixtures / "informe.md"
    note_md.write_text(
        "# Suiza Labs\n\nAtencion al cliente y factura.\n\n- Region: Canton de Zurich\n",
        encoding="utf-8",
    )
    manifest["markdown"] = note_md.name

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
    (nested / "top.txt").write_text("Suiza Labs top level\n", encoding="utf-8")
    sub = nested / "sub"
    sub.mkdir(exist_ok=True)
    (sub / "deep.txt").write_text("Suiza Labs nested level\n", encoding="utf-8")
    manifest["nested_folder"] = nested.name

    mixed = fixtures / "mixed-folder"
    mixed.mkdir(exist_ok=True)
    shutil.copy2(digital, mixed / "buena.pdf")
    shutil.copy2(note_md, mixed / "nota.md")
    shutil.copy2(fake_pdf, mixed / "falso.pdf")
    (mixed / "saltar.docx").write_text("formato no soportado", encoding="utf-8")
    (mixed / "vacio.txt").write_text("", encoding="utf-8")
    manifest["mixed_folder"] = mixed.name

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
