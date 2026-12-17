"""IMP23-T01 (CA-01): caché FastEmbed confinado, runtime offline y provisión idempotente."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any, ClassVar

import app.adapters.embeddings.fastembed_adapter as fastembed_adapter_module
import app.core.config as config_module
import pytest
from app.adapters.embeddings import (
    DEFAULT_CACHE_DIR,
    FastEmbedAdapter,
    NullEmbeddingAdapter,
    make_embedding_adapter,
)
from app.adapters.embeddings import model_assets as embeddings_assets
from app.core.config import Settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class _FakeTextEmbedding:
    calls: ClassVar[list[dict[str, Any]]] = []
    offline_failures: ClassVar[int] = 0

    def __init__(
        self,
        *,
        model_name: str,
        cache_dir: str,
        local_files_only: bool = False,
        **kwargs: Any,
    ) -> None:
        del kwargs
        self.model_name = model_name
        self.cache_dir = cache_dir
        self.local_files_only = local_files_only
        self.__class__.calls.append(
            {
                "model_name": model_name,
                "cache_dir": cache_dir,
                "local_files_only": local_files_only,
            }
        )
        marker = Path(cache_dir) / "model_ready.marker"
        if local_files_only:
            if not marker.is_file():
                self.__class__.offline_failures += 1
                raise FileNotFoundError("synthetic local cache is missing")
        else:
            Path(cache_dir).mkdir(parents=True, exist_ok=True)
            marker.write_text("synthetic model present\n", encoding="utf-8")

    def embed(self, documents: list[str], **_: Any) -> list[list[float]]:
        return [[1.0, 2.0, 3.0] for _ in documents]


def _install_fake_fastembed(monkeypatch: pytest.MonkeyPatch) -> None:
    _FakeTextEmbedding.calls = []
    _FakeTextEmbedding.offline_failures = 0
    module = types.SimpleNamespace(
        TextEmbedding=_FakeTextEmbedding,
        __version__="synthetic-fastembed",
    )
    monkeypatch.setitem(sys.modules, "fastembed", module)
    monkeypatch.delenv("FASTEMBED_CACHE_PATH", raising=False)


def test_fastembed_cache_path_from_env_file_reaches_settings_and_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "FASTEMBED_CACHE_PATH=data/models/embeddings-from-env-file\n",
        encoding="utf-8",
    )
    loaded = Settings(_env_file=env_file)  # type: ignore[call-arg]
    assert loaded.fastembed_cache_path == "data/models/embeddings-from-env-file"

    monkeypatch.setattr(config_module, "settings", loaded)
    adapter = FastEmbedAdapter()

    assert adapter.cache_dir == "data/models/embeddings-from-env-file"
    assert Path(adapter._cache_path()).resolve() == (
        PROJECT_ROOT / "data/models/embeddings-from-env-file"
    ).resolve()


def test_environment_cache_path_overrides_default_and_explicit_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    configured = tmp_path / "custom-cache"
    monkeypatch.setenv("FASTEMBED_CACHE_PATH", str(configured))

    adapter = FastEmbedAdapter()

    assert adapter.cache_dir == str(configured)
    assert adapter._cache_path() == str(configured)


def test_runtime_adapter_uses_local_files_only_and_memoizes_missing_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    missing = tmp_path / "offline-missing-cache"

    adapter = FastEmbedAdapter(cache_dir=str(missing))

    assert adapter.available() is False
    assert adapter.available() is False
    assert len(_FakeTextEmbedding.calls) == 1
    call = _FakeTextEmbedding.calls[0]
    assert call["local_files_only"] is True
    assert call["cache_dir"] == str(missing)
    assert _FakeTextEmbedding.offline_failures == 1


def test_factory_falls_back_to_null_when_cache_missing_without_downloading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    missing = tmp_path / "factory-missing-cache"

    adapter = make_embedding_adapter(semantic_enabled=True, cache_dir=str(missing))

    assert isinstance(adapter, NullEmbeddingAdapter)
    assert _FakeTextEmbedding.calls
    assert all(call["local_files_only"] is True for call in _FakeTextEmbedding.calls)
    assert all(call["cache_dir"] == str(missing) for call in _FakeTextEmbedding.calls)


def test_adapter_keeps_default_cache_dir_and_injected_model_compatibility(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    monkeypatch.setattr(config_module, "settings", Settings(_env_file=None))  # type: ignore[call-arg]

    adapter = FastEmbedAdapter()
    assert adapter.cache_dir == DEFAULT_CACHE_DIR

    class _InjectedModel:
        def embed(self, documents: list[str], **_: Any) -> list[list[float]]:
            return [[float(len(item)), 0.0] for item in documents]

    adapter._model = _InjectedModel()
    assert adapter.embed(["uno"]) == [[3.0, 0.0]]
    assert _FakeTextEmbedding.calls == []


def test_embeddings_provision_offline_without_cache_fails_without_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")

    with pytest.raises(embeddings_assets.EmbeddingProvisionError, match="offline"):
        embeddings_assets.provision_embeddings_model(root=tmp_path)

    assert all(call["local_files_only"] is True for call in _FakeTextEmbedding.calls)
    assert not (tmp_path / "data" / "models" / "embeddings").exists()


def test_embeddings_provision_downloads_once_and_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_fastembed(monkeypatch)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)

    first = embeddings_assets.provision_embeddings_model(root=tmp_path)
    second = embeddings_assets.provision_embeddings_model(root=tmp_path)

    cache = tmp_path / "data" / "models" / "embeddings"
    assert first == cache.resolve()
    assert second == cache.resolve()
    download_calls = [
        call for call in _FakeTextEmbedding.calls if call["local_files_only"] is False
    ]
    assert len(download_calls) == 1
    assert download_calls[0]["cache_dir"] == str(cache.resolve())
    assert (cache / "model_ready.marker").is_file()


def test_embeddings_provision_cli_reports_relative_path_and_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install_fake_fastembed(monkeypatch)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.setenv("FASTEMBED_CACHE_PATH", "data/models/embeddings-cli")
    monkeypatch.setattr(embeddings_assets, "project_root", lambda: tmp_path)

    code = embeddings_assets.main([])

    captured = capsys.readouterr()
    assert code == 0
    assert "data/models/embeddings-cli" in captured.out
    assert str(tmp_path) not in captured.out
    assert (tmp_path / "data" / "models" / "embeddings-cli" / "model_ready.marker").is_file()


def test_embeddings_provision_cli_offline_failure_is_nonzero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install_fake_fastembed(monkeypatch)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setattr(embeddings_assets, "project_root", lambda: tmp_path)

    code = embeddings_assets.main([])

    captured = capsys.readouterr()
    assert code == 1
    assert "offline" in captured.err.lower()
    assert str(tmp_path) not in captured.err
    assert not (tmp_path / "data" / "models" / "embeddings").exists()


def test_fastembed_adapter_still_defers_fastembed_import() -> None:
    source = Path(fastembed_adapter_module.__file__).read_text(encoding="utf-8")
    prefix = source.split("def _ensure_model")[0]
    assert "from fastembed" not in prefix
    assert "import fastembed" not in prefix
    assert "local_files_only" in source
