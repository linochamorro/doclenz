"""Corrida real del harness de Evals con impresión legible de métricas.

Uso (workdir ``backend/``): ``uv run python ../tests/evals/run_evals.py``.
No realiza llamadas de red: el OCR es local y la BD es en memoria.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Permite ejecutar el script directamente sin depender del pythonpath de pytest.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.modules.evals.harness import run_harness  # noqa: E402
from corpus import CORPUS, citation_expected_accuracy, corpus_fingerprint  # noqa: E402

_FAMILIES = ("ocr", "extraction", "retrieval", "citation")


def main() -> int:
    result = run_harness(CORPUS)
    print("=== DocLenz evals: correlativa synthetic-receipts-evals-v1 ===")
    print(f"corpus_fingerprint={corpus_fingerprint(CORPUS)}")
    print(f"cases={len(result.cases)}")
    print(f"ocr_engine_loaded={result.ocr_engine_loaded} ocr_used={result.ocr_used}")
    for family in _FAMILIES:
        print(f"--- {family} ---")
        for case in result.cases:
            if case.family == family:
                rendered = ", ".join(f"{key}={value:.4f}" for key, value in sorted(case.metrics.items()))
                print(f"  {case.case_id} [{case.detail}]: {rendered}")
    print("--- summary ---")
    for key, value in result.summary.as_dict().items():
        print(f"  {key}={value:.6f}")
    expected = citation_expected_accuracy(CORPUS)
    print(f"citation_expected_accuracy={expected:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
