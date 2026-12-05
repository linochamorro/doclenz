"""IMP12-T01 (CA-02): contrato HTTP del selector nativo de carpeta."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _local_client(api) -> TestClient:
    return TestClient(api.client.app, client=("127.0.0.1", 50000))


def test_pick_folder_requires_authentication(f02_api) -> None:
    response = f02_api.client.post("/api/v1/system/pick-folder")

    assert response.status_code == 401


def test_pick_folder_requires_allowed_origin_for_cookie_writes(f02_api) -> None:
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    without_origin = f02_api.client.post(
        "/api/v1/system/pick-folder", cookies={"doclenz_session": token}
    )
    forged = f02_api.client.post(
        "/api/v1/system/pick-folder",
        cookies={"doclenz_session": token},
        headers={"Origin": "http://attacker.invalid"},
    )
    allowed = f02_api.client.post(
        "/api/v1/system/pick-folder",
        cookies={"doclenz_session": token},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert forged.status_code == 403
    assert allowed.status_code == 200


def test_pick_folder_degrades_safely_for_remote_or_headless_clients(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/system/pick-folder", headers=f02_api.auth("admin-test")
    )

    assert response.status_code == 200
    assert response.json() == {
        "supported": False,
        "cancelled": False,
        "folder_path": None,
    }


def test_pick_folder_degrades_safely_when_display_is_unavailable(
    f02_api, monkeypatch
) -> None:
    from app.modules.system import routes as system_routes

    monkeypatch.setattr(system_routes, "_native_picker_available", lambda _settings: False)
    with _local_client(f02_api) as client:
        response = client.post(
            "/api/v1/system/pick-folder", headers=f02_api.auth("admin-test")
        )

    assert response.status_code == 200
    assert response.json() == {
        "supported": False,
        "cancelled": False,
        "folder_path": None,
    }


def test_pick_folder_returns_the_selected_folder(f02_api, monkeypatch) -> None:
    from app.modules.system import routes as system_routes

    selected = str(f02_api.folder_root)
    monkeypatch.setattr(system_routes, "_native_picker_available", lambda _settings: True)
    monkeypatch.setattr(system_routes, "run_native_folder_picker", lambda: selected)
    with _local_client(f02_api) as client:
        response = client.post(
            "/api/v1/system/pick-folder", headers=f02_api.auth("admin-test")
        )

    assert response.status_code == 200
    assert response.json() == {
        "supported": True,
        "cancelled": False,
        "folder_path": selected,
    }


def test_pick_folder_reports_cancellation_without_a_path(f02_api, monkeypatch) -> None:
    from app.modules.system import routes as system_routes

    monkeypatch.setattr(system_routes, "_native_picker_available", lambda _settings: True)
    monkeypatch.setattr(system_routes, "run_native_folder_picker", lambda: None)
    with _local_client(f02_api) as client:
        response = client.post(
            "/api/v1/system/pick-folder", headers=f02_api.auth("admin-test")
        )

    assert response.status_code == 200
    assert response.json() == {
        "supported": True,
        "cancelled": True,
        "folder_path": None,
    }


def test_pick_folder_contains_runner_exceptions_without_leaking_details(
    f02_api, monkeypatch
) -> None:
    from app.modules.system import routes as system_routes

    def failing_picker() -> str | None:
        raise RuntimeError("synthetic stack trace details")

    monkeypatch.setattr(system_routes, "_native_picker_available", lambda _settings: True)
    monkeypatch.setattr(system_routes, "run_native_folder_picker", failing_picker)
    with _local_client(f02_api) as client:
        response = client.post(
            "/api/v1/system/pick-folder", headers=f02_api.auth("admin-test")
        )

    assert response.status_code == 200
    assert response.json() == {
        "supported": False,
        "cancelled": False,
        "folder_path": None,
    }
    assert "synthetic stack trace details" not in response.text
    assert "RuntimeError" not in response.text
    assert "Traceback" not in response.text
