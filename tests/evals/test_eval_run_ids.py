"""IMP14-T01 (CA-02): IDs diarios ``AAAAMMDD-XX`` para las corridas de Evals."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
from app.adapters.db.models import EvalRun
from app.domain.evals import EvalsMetrics
from app.modules.evals import service
from app.modules.evals.harness import HarnessResult
from sqlalchemy import select

if TYPE_CHECKING:
    from eval_context import EvalApiContext
    from sqlalchemy.orm import Session

_DAILY_ID = re.compile(r"^\d{8}-\d{2,}$")


def _today() -> str:
    return datetime.now(UTC).strftime("%Y%m%d")


def _add_run(api: EvalApiContext, run_id: str, dataset: str = "synthetic-imp14") -> None:
    with api.sessions.begin() as session:
        session.add(EvalRun(id=run_id, dataset_name=dataset, status="completed"))


def _empty_harness(_dataset: object) -> HarnessResult:
    return HarnessResult(
        cases=(),
        summary=EvalsMetrics(),
        ocr_engine_loaded=False,
        ocr_used=False,
    )


def test_next_eval_run_id_sequence_pads_to_two_digits(eval_api: EvalApiContext) -> None:
    from app.modules.evals.ids import next_eval_run_id

    now = datetime(2026, 12, 7, 8, 0, tzinfo=UTC)
    with eval_api.sessions() as session:
        assert next_eval_run_id(session, now=now) == "20261207-01"

    _add_run(eval_api, "20261207-01")
    with eval_api.sessions() as session:
        assert next_eval_run_id(session, now=now) == "20261207-02"

    for sequence in range(2, 10):
        _add_run(eval_api, f"20261207-{sequence:02d}")
    with eval_api.sessions() as session:
        assert next_eval_run_id(session, now=now) == "20261207-10"


def test_next_eval_run_id_restarts_each_utc_day(eval_api: EvalApiContext) -> None:
    from app.modules.evals.ids import next_eval_run_id

    _add_run(eval_api, "20261206-09")
    _add_run(eval_api, "20261207-03")
    _add_run(eval_api, str(uuid4()))

    with eval_api.sessions() as session:
        assert next_eval_run_id(session, now=datetime(2026, 12, 7, 23, 59, tzinfo=UTC)) == (
            "20261207-04"
        )
        assert next_eval_run_id(session, now=datetime(2026, 12, 8, 0, 1, tzinfo=UTC)) == (
            "20261208-01"
        )


def test_execute_eval_run_assigns_daily_sequential_ids(
    eval_api: EvalApiContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(service, "run_harness", _empty_harness)
    day = _today()

    with eval_api.sessions() as session:
        first = service.execute_eval_run(session=session, created_by="admin-evals")
        second = service.execute_eval_run(session=session, created_by="admin-evals")

    assert first.id == f"{day}-01"
    assert second.id == f"{day}-02"


def test_execute_eval_run_retries_bounded_after_primary_key_collision(
    eval_api: EvalApiContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.modules.evals.ids import next_eval_run_id

    existing = "20261207-01"
    _add_run(eval_api, existing)
    monkeypatch.setattr(service, "run_harness", _empty_harness)

    with eval_api.sessions() as session:
        expected = next_eval_run_id(session)

    attempts: list[str] = []
    real_next = next_eval_run_id

    def flaky_next(session: Session, *, now: datetime | None = None) -> str:
        attempts.append(existing)
        if len(attempts) <= 2:
            return existing
        return real_next(session, now=now)

    monkeypatch.setattr(service, "next_eval_run_id", flaky_next)

    with eval_api.sessions() as session:
        run = service.execute_eval_run(session=session, created_by="admin-evals")

    assert run.id == expected
    assert run.id != existing
    assert len(attempts) == 3
    with eval_api.sessions() as session:
        ids = sorted(session.scalars(select(EvalRun.id)).all())
    assert ids.count(existing) == 1
    assert ids.count(expected) == 1


def test_execute_eval_run_stops_after_the_bounded_retry_limit(
    eval_api: EvalApiContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.modules.evals.ids import MAX_EVAL_RUN_ID_ATTEMPTS

    existing = "20261207-01"
    _add_run(eval_api, existing)
    monkeypatch.setattr(service, "run_harness", _empty_harness)
    attempts: list[int] = []

    def always_colliding(session: Session, *, now: datetime | None = None) -> str:
        del session, now
        attempts.append(1)
        return existing

    monkeypatch.setattr(service, "next_eval_run_id", always_colliding)

    with eval_api.sessions() as session, pytest.raises(Exception) as raised:
        service.execute_eval_run(session=session, created_by="admin-evals")

    from sqlalchemy.exc import IntegrityError

    assert isinstance(raised.value, IntegrityError)
    assert len(attempts) == MAX_EVAL_RUN_ID_ATTEMPTS
    with eval_api.sessions() as session:
        assert sorted(session.scalars(select(EvalRun.id)).all()) == [existing]


def test_list_runs_keeps_historical_uuid_ids(eval_api: EvalApiContext) -> None:
    historical = str(uuid4())
    _add_run(eval_api, historical, dataset="historical-uuid")

    response = eval_api.client.get("/api/v1/evals/runs", headers=eval_api.auth())
    detail = eval_api.client.get(
        f"/api/v1/evals/runs/{historical}", headers=eval_api.auth()
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == historical
    assert detail.status_code == 200
    assert detail.json()["id"] == historical


def test_created_run_id_matches_the_daily_format(eval_api: EvalApiContext) -> None:
    created = eval_api.client.post("/api/v1/evals/runs", headers=eval_api.auth(), json={})

    assert created.status_code == 201
    run_id = created.json()["id"]
    assert _DAILY_ID.fullmatch(run_id)
    assert run_id.startswith(f"{_today()}-")
