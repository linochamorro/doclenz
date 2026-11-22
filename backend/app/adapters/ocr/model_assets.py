"""Hash-verified OCR assets in ignored local data.

The runtime selects only the approved PP-OCRv6_rec_small ONNX recognizer and its
official `ppocrv6_dict.txt` vocabulary from RapidOCR v3.10.0. The ONNX SHA-256
is published by RapidOCR and its model license notice declares Apache-2.0 with
PaddleOCR/Baidu attribution. The registry treats dictionaries as resources, not
model artifacts; PaddleOCR's upstream repository is Apache-2.0, and the exact
dictionary source URL and independently pinned digest are recorded below.

Provision once with `uv run --project backend python -m app.adapters.ocr.model_assets`.
Inference verifies these local assets and supplies paths explicitly; the already
installed `rapidocr-onnxruntime` wheel supplies its detector and classifier. No
runtime download or network connection is used after provisioning.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import BinaryIO
from urllib.request import urlopen

LATIN_MODEL_FILENAME = "latin_PP-OCRv3_rec_mobile.onnx"
LATIN_MODEL_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "onnx/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile.onnx"
)
LATIN_MODEL_SHA256 = "e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf"
LATIN_DICTIONARY_FILENAME = "latin_dict.txt"
LATIN_DICTIONARY_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "paddle/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile/latin_dict.txt"
)
# The official registry supplies no dictionary digest; this digest is pinned from
# the official URL above and verified on every provision/runtime check.
LATIN_DICTIONARY_SHA256 = "8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c"
LATIN_MODEL_LICENSE = "Apache-2.0"
LATIN_MODEL_ATTRIBUTION = "PaddleOCR/Baidu rights holders; distributed via RapidOCR"
LATIN_DICTIONARY_LICENSE = "Apache-2.0 (PaddleOCR upstream)"
PPOCRV6_MODEL_LICENSE = "Apache-2.0"
PPOCRV6_MODEL_ATTRIBUTION = "PaddleOCR/Baidu rights holders; distributed via RapidOCR"
PPOCRV6_DICTIONARY_LICENSE = "Apache-2.0 (PaddleOCR upstream)"
RAPIDOCR_LICENSE_URL = "https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/"
RAPIDOCR_MODEL_REGISTRY_URL = (
    "https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml"
)
PADDLEOCR_LICENSE_URL = "https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE"
_DOWNLOAD_TIMEOUT_SECONDS = 60
_READ_CHUNK_BYTES = 1024 * 1024
_MAX_MODEL_BYTES = 20 * 1024 * 1024
_MAX_DICTIONARY_BYTES = 64 * 1024

# The approved PP-OCRv6 recognition model uses a matching, separately published
# character dictionary. Detector/classifier remain the already-installed local
# assets from rapidocr-onnxruntime; this package does not download them at runtime.
PPOCRV6_MODEL_FILENAME = "PP-OCRv6_rec_small.onnx"
PPOCRV6_MODEL_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "onnx/PP-OCRv6/rec/PP-OCRv6_rec_small.onnx"
)
PPOCRV6_MODEL_SHA256 = "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884"
PPOCRV6_DICTIONARY_FILENAME = "ppocrv6_dict.txt"
PPOCRV6_DICTIONARY_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "paddle/PP-OCRv6/rec/PP-OCRv6_rec_small/ppocrv6_dict.txt"
)
PPOCRV6_DICTIONARY_SHA256 = "b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d"
_MAX_V6_MODEL_BYTES = 24 * 1024 * 1024
_MAX_V6_DICTIONARY_BYTES = 128 * 1024


class ModelProvisionError(RuntimeError):
    """Raised when the approved local OCR model is absent or fails verification."""


def project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def model_path(root: Path | None = None) -> Path:
    return (root or project_root()) / "data" / "models" / "ocr" / LATIN_MODEL_FILENAME


def dictionary_path(root: Path | None = None) -> Path:
    return (root or project_root()) / "data" / "models" / "ocr" / LATIN_DICTIONARY_FILENAME


def ppocrv6_model_path(root: Path | None = None) -> Path:
    return (root or project_root()) / "data" / "models" / "ocr" / PPOCRV6_MODEL_FILENAME


def ppocrv6_dictionary_path(root: Path | None = None) -> Path:
    return (root or project_root()) / "data" / "models" / "ocr" / PPOCRV6_DICTIONARY_FILENAME


def _require_confined(root: Path, target: Path) -> None:
    resolved_root = root.resolve()
    resolved_target = target.resolve(strict=False)
    try:
        resolved_target.relative_to(resolved_root)
    except ValueError as error:
        raise ModelProvisionError("model path escapes project root") from error


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(_READ_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_latin_model(root: Path | None = None) -> Path:
    """Return a verified model path without attempting any network access."""
    resolved_root = (root or project_root()).resolve()
    target = model_path(resolved_root)
    _require_confined(resolved_root, target)
    if not target.is_file():
        raise ModelProvisionError(
            "approved Latin OCR model is not provisioned; run the model provisioner"
        )
    actual_hash = _sha256(target)
    if actual_hash != LATIN_MODEL_SHA256:
        raise ModelProvisionError("provisioned Latin OCR model SHA-256 mismatch")
    return target


def ensure_latin_dictionary(root: Path | None = None) -> Path:
    """Return the official character dictionary only when its pinned digest matches."""
    resolved_root = (root or project_root()).resolve()
    target = dictionary_path(resolved_root)
    _require_confined(resolved_root, target)
    if not target.is_file():
        raise ModelProvisionError(
            "official Latin OCR dictionary is not provisioned; run the model provisioner"
        )
    if _sha256(target) != LATIN_DICTIONARY_SHA256:
        raise ModelProvisionError("provisioned Latin OCR dictionary SHA-256 mismatch")
    return target


def ensure_ppocrv6_model(root: Path | None = None) -> Path:
    """Return the locally provisioned PP-OCRv6 model after SHA-256 verification."""
    resolved_root = (root or project_root()).resolve()
    target = ppocrv6_model_path(resolved_root)
    _require_confined(resolved_root, target)
    if not target.is_file():
        raise ModelProvisionError("approved PP-OCRv6 model is not provisioned")
    if _sha256(target) != PPOCRV6_MODEL_SHA256:
        raise ModelProvisionError("provisioned PP-OCRv6 model SHA-256 mismatch")
    return target


def ensure_ppocrv6_dictionary(root: Path | None = None) -> Path:
    """Return the locally provisioned PP-OCRv6 dictionary after hash verification."""
    resolved_root = (root or project_root()).resolve()
    target = ppocrv6_dictionary_path(resolved_root)
    _require_confined(resolved_root, target)
    if not target.is_file():
        raise ModelProvisionError("approved PP-OCRv6 dictionary is not provisioned")
    if _sha256(target) != PPOCRV6_DICTIONARY_SHA256:
        raise ModelProvisionError("provisioned PP-OCRv6 dictionary SHA-256 mismatch")
    return target


def _copy_verified_download(response: BinaryIO, temporary_path: Path, maximum_bytes: int) -> str:
    digest = hashlib.sha256()
    bytes_written = 0
    with temporary_path.open("xb") as destination:
        while chunk := response.read(_READ_CHUNK_BYTES):
            if bytes_written + len(chunk) > maximum_bytes:
                raise ModelProvisionError("download exceeds maximum size")
            destination.write(chunk)
            digest.update(chunk)
            bytes_written += len(chunk)
        destination.flush()
        os.fsync(destination.fileno())
    return digest.hexdigest()


def provision_latin_model(root: Path | None = None) -> Path:
    """Download only the approved official artifact, verify it, then atomically publish."""
    resolved_root = (root or project_root()).resolve()
    target = model_path(resolved_root)
    _require_confined(resolved_root, target.parent)
    target.parent.mkdir(parents=True, exist_ok=True)
    _require_confined(resolved_root, target)
    if target.is_file():
        try:
            return ensure_latin_model(resolved_root)
        except ModelProvisionError:
            pass

    temporary_path = target.with_name(f".{target.name}.download.part")
    _require_confined(resolved_root, temporary_path)
    temporary_path.unlink(missing_ok=True)
    try:
        with urlopen(LATIN_MODEL_URL, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            actual_hash = _copy_verified_download(response, temporary_path, _MAX_MODEL_BYTES)
        if actual_hash != LATIN_MODEL_SHA256:
            raise ModelProvisionError("downloaded Latin OCR model SHA-256 mismatch")
        os.replace(temporary_path, target)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise
    return ensure_latin_model(resolved_root)


def provision_latin_dictionary(root: Path | None = None) -> Path:
    """Download only the matching official Latin dictionary and publish atomically."""
    resolved_root = (root or project_root()).resolve()
    target = dictionary_path(resolved_root)
    _require_confined(resolved_root, target.parent)
    target.parent.mkdir(parents=True, exist_ok=True)
    _require_confined(resolved_root, target)
    if target.is_file():
        try:
            return ensure_latin_dictionary(resolved_root)
        except ModelProvisionError:
            pass

    temporary_path = target.with_name(f".{target.name}.download.part")
    _require_confined(resolved_root, temporary_path)
    temporary_path.unlink(missing_ok=True)
    try:
        with urlopen(LATIN_DICTIONARY_URL, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            actual_hash = _copy_verified_download(response, temporary_path, _MAX_DICTIONARY_BYTES)
        if actual_hash != LATIN_DICTIONARY_SHA256:
            raise ModelProvisionError("downloaded Latin OCR dictionary SHA-256 mismatch")
        os.replace(temporary_path, target)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise
    return ensure_latin_dictionary(resolved_root)


def provision_latin_assets(root: Path | None = None) -> tuple[Path, Path]:
    """Provision and verify both approved assets for offline runtime use."""
    resolved_root = (root or project_root()).resolve()
    provision_latin_model(resolved_root)
    provision_latin_dictionary(resolved_root)
    return ensure_latin_model(resolved_root), ensure_latin_dictionary(resolved_root)


def _provision_v6_asset(
    root: Path,
    target: Path,
    url: str,
    expected_hash: str,
    maximum_bytes: int,
    description: str,
) -> Path:
    _require_confined(root, target.parent)
    target.parent.mkdir(parents=True, exist_ok=True)
    _require_confined(root, target)
    if target.is_file():
        try:
            if _sha256(target) == expected_hash:
                return target
        except OSError:
            pass
    temporary_path = target.with_name(f".{target.name}.download.part")
    _require_confined(root, temporary_path)
    temporary_path.unlink(missing_ok=True)
    try:
        with urlopen(url, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            actual_hash = _copy_verified_download(response, temporary_path, maximum_bytes)
        if actual_hash != expected_hash:
            raise ModelProvisionError(f"downloaded {description} SHA-256 mismatch")
        os.replace(temporary_path, target)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise
    return target


def provision_ppocrv6_assets(root: Path | None = None) -> tuple[Path, Path]:
    """Provision only the approved V6 recognizer and its official matching dictionary."""
    resolved_root = (root or project_root()).resolve()
    model = ppocrv6_model_path(resolved_root)
    dictionary = ppocrv6_dictionary_path(resolved_root)
    _provision_v6_asset(
        resolved_root,
        model,
        PPOCRV6_MODEL_URL,
        PPOCRV6_MODEL_SHA256,
        _MAX_V6_MODEL_BYTES,
        "PP-OCRv6 model",
    )
    _provision_v6_asset(
        resolved_root,
        dictionary,
        PPOCRV6_DICTIONARY_URL,
        PPOCRV6_DICTIONARY_SHA256,
        _MAX_V6_DICTIONARY_BYTES,
        "PP-OCRv6 dictionary",
    )
    return ensure_ppocrv6_model(resolved_root), ensure_ppocrv6_dictionary(resolved_root)


def main() -> None:
    model, dictionary = provision_ppocrv6_assets()
    print(f"Provisioned {model.relative_to(project_root())}")
    print(f"SHA-256: {PPOCRV6_MODEL_SHA256}")
    print(f"License: {PPOCRV6_MODEL_LICENSE}; source: RapidAI/RapidOCR")
    print(f"Dictionary: {dictionary.relative_to(project_root())}")
    print(f"Dictionary SHA-256: {PPOCRV6_DICTIONARY_SHA256}")
    print(f"Dictionary license: {PPOCRV6_DICTIONARY_LICENSE}; source: PaddleOCR")


if __name__ == "__main__":
    main()
