"""A07: endpoint de cuota ligero para admin y user (CA-02/C-07)."""

from __future__ import annotations

from app.adapters.db.models import SystemSettings


def _headers(api, user: str = "admin-test") -> dict[str, str]:
    return api.auth(user)


def test_admin_and_user_read_the_same_narrow_quota_schema(f02_api) -> None:
    admin = f02_api.client.get("/api/v1/settings/quota", headers=_headers(f02_api))
    user = f02_api.client.get(
        "/api/v1/settings/quota", headers=_headers(f02_api, "user-test")
    )

    assert admin.status_code == user.status_code == 200
    payload = admin.json()
    assert set(payload) == {
        "used_bytes",
        "quota_bytes",
        "used_mb",
        "quota_mb",
        "usage_ratio",
        "alert_threshold",
        "blocked",
    }
    assert user.json() == payload
    assert payload["quota_bytes"] == 2048 * 1024**2
    assert payload["quota_mb"] == 2048
    assert payload["used_bytes"] >= 0
    assert payload["usage_ratio"] >= 0
    assert payload["alert_threshold"] == 0.85
    assert payload["blocked"] is False
    serialized = admin.text
    for forbidden in ("storage_path", "disk_free_bytes", "reserve_bytes", "llm_"):
        assert forbidden not in serialized


def test_quota_requires_authentication(f02_api) -> None:
    response = f02_api.client.get("/api/v1/settings/quota")

    assert response.status_code == 401


def test_quota_does_not_create_system_settings_row(f02_api) -> None:
    with f02_api.sessions.begin() as session:
        session.query(SystemSettings).delete()

    response = f02_api.client.get("/api/v1/settings/quota", headers=_headers(f02_api))

    assert response.status_code == 200
    with f02_api.sessions() as session:
        assert session.query(SystemSettings).count() == 0


def test_quota_returns_503_without_internal_paths(f02_api, monkeypatch) -> None:
    from app.adapters.storage.local_quota import StorageMetricsError
    from app.modules.settings import routes as settings_routes

    def _broken_metrics(self):
        raise StorageMetricsError("synthetic metrics failure")

    monkeypatch.setattr(
        settings_routes.LocalQuotaStorageAdapter, "metrics", _broken_metrics
    )

    response = f02_api.client.get("/api/v1/settings/quota", headers=_headers(f02_api))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "STORAGE_METRICS_UNAVAILABLE"
    assert str(f02_api.storage_root) not in response.text
