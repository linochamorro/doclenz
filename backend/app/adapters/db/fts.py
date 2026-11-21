"""SQLite FTS5 maintenance helpers."""

from sqlalchemy.engine import Connection


def rebuild_fts5(connection: Connection) -> None:
    connection.exec_driver_sql("DELETE FROM document_chunks_fts")
    connection.exec_driver_sql(
        "INSERT INTO document_chunks_fts (document_chunk_id, content) "
        "SELECT id, content FROM document_chunks"
    )
