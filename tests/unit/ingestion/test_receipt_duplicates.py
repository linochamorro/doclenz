"""IMP7/CA-03: normalización y agrupación de duplicados por tupla SUNAT."""

from __future__ import annotations

from app.modules.ingestion.duplicates import (
    batch_duplicate_ids,
    normalize_receipt_key,
)


def test_normalize_receipt_key_lowercases_type_uppercases_series_and_trims() -> None:
    assert normalize_receipt_key(" Factura ", " f001 ", " 00012345 ") == (
        "factura",
        "F001",
        "00012345",
    )
    assert normalize_receipt_key("BOLETA", "b001\t", " 7 ") == ("boleta", "B001", "7")


def test_normalize_receipt_key_requires_all_three_values() -> None:
    assert normalize_receipt_key(None, "F001", "00012345") is None
    assert normalize_receipt_key("factura", None, "00012345") is None
    assert normalize_receipt_key("factura", "F001", None) is None
    assert normalize_receipt_key("", "F001", "00012345") is None
    assert normalize_receipt_key("factura", "   ", "00012345") is None
    assert normalize_receipt_key("factura", "F001", "\t ") is None


def test_normalize_receipt_key_keeps_type_correlative_and_series_distinct() -> None:
    base = normalize_receipt_key("factura", "F001", "00012345")
    assert base is not None
    assert base != normalize_receipt_key("boleta", "F001", "00012345")
    assert base != normalize_receipt_key("factura", "F002", "00012345")
    assert base != normalize_receipt_key("factura", "F001", "00012346")
    assert base == normalize_receipt_key("FACTURA", "f001", "00012345")


def test_batch_duplicate_ids_groups_complete_keys_in_input_order() -> None:
    result = batch_duplicate_ids(
        [
            ("a", normalize_receipt_key("factura", "F001", "1")),
            ("b", normalize_receipt_key("boleta", "B001", "9")),
            ("c", normalize_receipt_key(" factura ", " f001 ", " 1 ")),
            ("d", normalize_receipt_key("boleta", "B001", "9")),
            ("e", normalize_receipt_key("factura", "F001", "2")),
        ]
    )

    assert result == {
        "a": ["c"],
        "b": ["d"],
        "c": ["a"],
        "d": ["b"],
        "e": [],
    }


def test_batch_duplicate_ids_ignores_incomplete_keys_and_singletons() -> None:
    result = batch_duplicate_ids(
        [
            ("a", None),
            ("b", normalize_receipt_key("factura", "", "1")),
            ("c", normalize_receipt_key("factura", "F001", "1")),
            ("d", normalize_receipt_key("factura", "F001", "2")),
        ]
    )

    assert result == {"a": [], "b": [], "c": [], "d": []}


def test_batch_duplicate_ids_is_deterministic_for_repeated_input_ids() -> None:
    entries = [
        ("a", normalize_receipt_key("factura", "F001", "1")),
        ("b", normalize_receipt_key("factura", "F001", "1")),
        ("a", normalize_receipt_key("factura", "F001", "1")),
    ]

    first = batch_duplicate_ids(entries)
    second = batch_duplicate_ids(entries)

    assert first == second == {"a": ["b"], "b": ["a"]}
    assert list(first) == ["a", "b"]
