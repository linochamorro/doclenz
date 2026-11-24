"""Pruebas de integración HTTP de los endpoints de Evals (CA-07)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from app.adapters.db.models import EvalCaseResult, EvalRun
from corpus import CORPUS

if TYPE_CHECKING:
    from eval_context import EvalApiContext

_METRIC_KEYS = {
    "ocr_cer",
    "ocr_wer",
    "extraction_accuracy",
    "recall_at_k",
    "mrr",
    "citation_accuracy",
}
_RUN_KEYS = {"id", "status", "created_at", "started_at", "finished_at", "summary"}


def test_get_runs_is_empty_for_admin(eval_api: EvalApiContext) -> None:
    response = eval_api.client.get("/api/v1/evals/runs", headers=eval_api.auth())

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_admin_can_create_run_and_summary_has_six_metrics(eval_api: EvalApiContext) -> None:
    response = eval_api.client.post(
        "/api/v1/evals/runs",
        headers=eval_api.auth(),
        json={"suite": "synthetic-receipts-evals-v1"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert set(payload) == _RUN_KEYS
    assert payload["status"] == "completed"
    assert set(payload["summary"]) == _METRIC_KEYS
    assert all(0.0 <= value <= 1.0 for value in payload["summary"].values())


def test_created_run_persists_case_results(eval_api: EvalApiContext) -> None:
    created = eval_api.client.post("/api/v1/evals/runs", headers=eval_api.auth(), json={})

    assert created.status_code == 201
    run_id = created.json()["id"]
    with eval_api.sessions() as session:
        row = session.get(EvalRun, run_id)
        assert row is not None
        assert row.status == "completed"
        assert set(row.metrics_json or {}) == _METRIC_KEYS
        cases = session.scalars(
            select(EvalCaseResult).where(EvalCaseResult.eval_run_id == run_id)
        ).all()
        count = session.scalar(
            select(func.count()).select_from(EvalCaseResult).where(EvalCaseResult.eval_run_id == run_id)
        )

    expected_cases = (
        len(CORPUS.ocr_samples)
        + len(CORPUS.extraction_samples)
        + len(CORPUS.receipt_samples)
        + len(CORPUS.retrieval_samples)
        + len(CORPUS.citation_samples)
    )
    assert len(cases) == count == expected_cases
    assert {case.case_id.split(":", 1)[0] for case in cases} == {
        "ocr",
        "extraction",
        "retrieval",
        "citation",
    }
    assert all(case.metrics_json for case in cases)


def test_list_runs_reflects_created_run(eval_api: EvalApiContext) -> None:
    eval_api.client.post("/api/v1/evals/runs", headers=eval_api.auth(), json={})

    response = eval_api.client.get("/api/v1/evals/runs", headers=eval_api.auth())
    payload = response.json()

    assert response.status_code == 200
    assert payload["total"] == 1
    assert len(payload["items"]) == 1
    assert set(payload) == {"items", "total"}
    assert set(payload["items"][0]) == _RUN_KEYS


def test_get_run_by_id_returns_exact_dto(eval_api: EvalApiContext) -> None:
    created = eval_api.client.post("/api/v1/evals/runs", headers=eval_api.auth(), json={})
    run_id = created.json()["id"]

    response = eval_api.client.get(f"/api/v1/evals/runs/{run_id}", headers=eval_api.auth())

    assert response.status_code == 200
    assert response.json() == created.json()


def test_user_can_read_runs_and_detail(eval_api: EvalApiContext) -> None:
    created = eval_api.client.post("/api/v1/evals/runs", headers=eval_api.auth(), json={})
    run_id = created.json()["id"]
    user_headers = eval_api.auth("user-evals")

    listing = eval_api.client.get("/api/v1/evals/runs", headers=user_headers)
    detail = eval_api.client.get(f"/api/v1/evals/runs/{run_id}", headers=user_headers)

    assert listing.status_code == detail.status_code == 200
    assert listing.json()["total"] == 1
    assert detail.json()["id"] == run_id


def test_user_post_is_forbidden(eval_api: EvalApiContext) -> None:
    response = eval_api.client.post(
        "/api/v1/evals/runs", headers=eval_api.auth("user-evals"), json={}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_unauthenticated_requests_return_401(eval_api: EvalApiContext) -> None:
    listing = eval_api.client.get("/api/v1/evals/runs")
    detail = eval_api.client.get("/api/v1/evals/runs/missing")
    creation = eval_api.client.post("/api/v1/evals/runs", json={})

    assert listing.status_code == detail.status_code == creation.status_code == 401


def test_get_unknown_run_returns_404(eval_api: EvalApiContext) -> None:
    response = eval_api.client.get("/api/v1/evals/runs/does-not-exist", headers=eval_api.auth())

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_eval_dtos_match_planned_types(eval_api: EvalApiContext) -> None:
    eval_api.client.post(
        "/api/v1/evals/runs",
        headers=eval_api.auth(),
        json={"suite": "synthetic-evals-v1", "profile_id": None},
    )
    payload = eval_api.client.get("/api/v1/evals/runs", headers=eval_api.auth()).json()
    run = payload["items"][0]

    assert set(run) == _RUN_KEYS
    assert set(run["summary"]) == _METRIC_KEYS
    assert isinstance(run["id"], str) and isinstance(run["status"], str)
    assert isinstance(run["created_at"], str)
    assert run["started_at"] is None or isinstance(run["started_at"], str)
    assert run["finished_at"] is None or isinstance(run["finished_at"], str)
    assert all(isinstance(value, (int, float)) for value in run["summary"].values())
