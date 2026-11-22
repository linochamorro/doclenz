from __future__ import annotations

import hashlib
import io
import sys
import types
from pathlib import Path

import pytest

from app.adapters.ocr.model_assets import (
    LATIN_DICTIONARY_SHA256,
    LATIN_MODEL_SHA256,
    ModelProvisionError,
    dictionary_path,
    ensure_latin_model,
    model_path,
    provision_latin_dictionary,
    provision_latin_model,
)

_VALID_MODEL = b"official latin model bytes"


def test_runtime_uses_provisioned_model_without_network(tmp_path, monkeypatch) -> None:
    target = model_path(tmp_path)
    target.parent.mkdir(parents=True)
    target.write_bytes(_VALID_MODEL)
    monkeypatch.setattr(
        "app.adapters.ocr.model_assets.LATIN_MODEL_SHA256",
        hashlib.sha256(_VALID_MODEL).hexdigest(),
    )
    monkeypatch.setattr(
        "app.adapters.ocr.model_assets.urlopen",
        lambda *args, **kwargs: pytest.fail("runtime must stay offline"),
    )

    assert ensure_latin_model(tmp_path) == target


def test_missing_model_fails_closed_without_network(tmp_path) -> None:
    with pytest.raises(ModelProvisionError, match="not provisioned"):
        ensure_latin_model(tmp_path)


def test_provision_downloads_only_fixed_source_and_atomically_verifies_hash(
    tmp_path, monkeypatch
) -> None:
    calls: list[str] = []

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    def fake_urlopen(url, timeout):
        calls.append(url)
        return Response(_VALID_MODEL)

    monkeypatch.setattr("app.adapters.ocr.model_assets.urlopen", fake_urlopen)
    expected = hashlib.sha256(_VALID_MODEL).hexdigest()
    monkeypatch.setattr("app.adapters.ocr.model_assets.LATIN_MODEL_SHA256", expected)

    result = provision_latin_model(tmp_path)

    assert calls == [
        "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile.onnx"
    ]
    assert result == model_path(tmp_path)
    assert result.read_bytes() == _VALID_MODEL
    assert not list(result.parent.glob("*.part"))


def test_corrupt_download_is_removed_and_never_published(tmp_path, monkeypatch) -> None:
    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    monkeypatch.setattr(
        "app.adapters.ocr.model_assets.urlopen",
        lambda *args, **kwargs: Response(b"tampered"),
    )

    with pytest.raises(ModelProvisionError, match="SHA-256 mismatch"):
        provision_latin_model(tmp_path)

    assert not model_path(tmp_path).exists()
    assert not list(model_path(tmp_path).parent.glob("*.part"))


@pytest.mark.parametrize(
    ("provision", "target", "limit"),
    [
        (provision_latin_model, model_path, 20 * 1024 * 1024),
        (provision_latin_dictionary, dictionary_path, 64 * 1024),
    ],
)
def test_oversized_stream_is_removed_and_never_published(
    tmp_path, monkeypatch, provision, target, limit
) -> None:
    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    monkeypatch.setattr(
        "app.adapters.ocr.model_assets.urlopen",
        lambda *args, **kwargs: Response(b"x" * (limit + 1)),
    )

    with pytest.raises(ModelProvisionError, match="exceeds maximum size"):
        provision(tmp_path)

    assert not target(tmp_path).exists()
    assert not list(target(tmp_path).parent.glob("*.part"))


def test_model_hash_constant_matches_approved_rapidocr_registry() -> None:
    assert LATIN_MODEL_SHA256 == "e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf"


def test_official_latin_dictionary_download_is_fixed_and_hash_checked(
    tmp_path, monkeypatch
) -> None:
    dictionary = "a\nb\n\u00f1\n\u00f3\n".encode()
    calls: list[str] = []

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    def fake_urlopen(url, timeout):
        calls.append(url)
        return Response(dictionary)

    monkeypatch.setattr("app.adapters.ocr.model_assets.urlopen", fake_urlopen)
    expected = hashlib.sha256(dictionary).hexdigest()
    monkeypatch.setattr("app.adapters.ocr.model_assets.LATIN_DICTIONARY_SHA256", expected)

    result = provision_latin_dictionary(tmp_path)

    expected_url = (
        "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
        "paddle/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile/latin_dict.txt"
    )
    assert calls == [expected_url]
    assert result == dictionary_path(tmp_path)
    assert result.read_bytes() == dictionary
    assert not list(result.parent.glob("*.part"))


def test_dictionary_hash_constant_matches_pinned_official_download() -> None:
    assert (
        LATIN_DICTIONARY_SHA256
        == "8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c"
    )


def test_adapter_passes_only_provisioned_v6_assets_to_rapidocr(monkeypatch) -> None:
    from app.adapters.ocr import local_ocr

    expected = Path("data/models/ocr/PP-OCRv6_rec_small.onnx")
    expected_dictionary = Path("data/models/ocr/ppocrv6_dict.txt")
    captured: dict[str, str] = {}

    class FakeRapidOCR:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(local_ocr.LocalOcrAdapter, "_shared_engine", None)
    monkeypatch.setattr(local_ocr, "ensure_ppocrv6_model", lambda: expected)
    monkeypatch.setattr(local_ocr, "ensure_ppocrv6_dictionary", lambda: expected_dictionary)
    monkeypatch.setitem(
        sys.modules,
        "rapidocr_onnxruntime",
        types.SimpleNamespace(RapidOCR=FakeRapidOCR),
    )

    engine = local_ocr.LocalOcrAdapter()._rapidocr()

    assert isinstance(engine, FakeRapidOCR)
    assert captured == {
        "rec_model_path": str(expected),
        "rec_keys_path": str(expected_dictionary),
    }


def test_v6_assets_are_hash_pinned_and_official() -> None:
    from app.adapters.ocr.model_assets import (
        PPOCRV6_DICTIONARY_SHA256,
        PPOCRV6_MODEL_SHA256,
        PPOCRV6_MODEL_URL,
    )

    assert PPOCRV6_MODEL_SHA256 == (
        "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884"
    )
    assert PPOCRV6_MODEL_URL == (
        "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
        "onnx/PP-OCRv6/rec/PP-OCRv6_rec_small.onnx"
    )
    assert len(PPOCRV6_DICTIONARY_SHA256) == 64


def test_v6_provisioner_fetches_only_fixed_model_and_dictionary_urls(tmp_path, monkeypatch) -> None:
    from app.adapters.ocr import model_assets

    assets = {
        model_assets.PPOCRV6_MODEL_URL: b"v6 onnx bytes",
        model_assets.PPOCRV6_DICTIONARY_URL: b"v6 dictionary bytes",
    }
    calls: list[str] = []

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    def fake_urlopen(url, timeout):
        calls.append(url)
        return Response(assets[url])

    monkeypatch.setattr(model_assets, "urlopen", fake_urlopen)
    monkeypatch.setattr(
        model_assets,
        "PPOCRV6_MODEL_SHA256",
        hashlib.sha256(assets[model_assets.PPOCRV6_MODEL_URL]).hexdigest(),
    )
    monkeypatch.setattr(
        model_assets,
        "PPOCRV6_DICTIONARY_SHA256",
        hashlib.sha256(assets[model_assets.PPOCRV6_DICTIONARY_URL]).hexdigest(),
    )

    model, dictionary = model_assets.provision_ppocrv6_assets(tmp_path)

    assert calls == [
        model_assets.PPOCRV6_MODEL_URL,
        model_assets.PPOCRV6_DICTIONARY_URL,
    ]
    assert model.read_bytes() == assets[model_assets.PPOCRV6_MODEL_URL]
    assert dictionary.read_bytes() == assets[model_assets.PPOCRV6_DICTIONARY_URL]
    assert not list(model.parent.glob("*.part"))


def test_adapter_uses_v6_model_and_matching_dictionary_offline(monkeypatch) -> None:
    from app.adapters.ocr import local_ocr

    expected_model = Path("data/models/ocr/PP-OCRv6_rec_small.onnx")
    expected_dictionary = Path("data/models/ocr/ppocrv6_dict.txt")
    captured: dict[str, str] = {}

    class FakeRapidOCR:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(local_ocr.LocalOcrAdapter, "_shared_engine", None)
    monkeypatch.setattr(local_ocr, "ensure_ppocrv6_model", lambda: expected_model)
    monkeypatch.setattr(local_ocr, "ensure_ppocrv6_dictionary", lambda: expected_dictionary)
    monkeypatch.setitem(
        sys.modules,
        "rapidocr_onnxruntime",
        types.SimpleNamespace(RapidOCR=FakeRapidOCR),
    )

    engine = local_ocr.LocalOcrAdapter()._rapidocr()

    assert isinstance(engine, FakeRapidOCR)
    assert captured == {
        "rec_model_path": str(expected_model),
        "rec_keys_path": str(expected_dictionary),
    }
