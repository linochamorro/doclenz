"""Contexto HTTP aislado para las pruebas de integración de Evals (CA-07)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker


@dataclass
class EvalApiContext:
    """Cliente HTTP, sesiones y material de firma de una BD temporal aislada."""

    client: TestClient
    sessions: sessionmaker
    signing_key: str
    test_root: Path

    def auth(self, user_id: str = "admin-evals") -> dict[str, str]:
        """Bearer token determinista con los claims que exige la app."""

        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": user_id,
                "jti": str(uuid4()),
                "iat": now,
                "exp": now + timedelta(minutes=10),
                "iss": "doclenz.local",
                "aud": "doclenz.api",
                "sv": 0,
            },
            self.signing_key,
            algorithm="HS256",
        )
        return {"Authorization": f"Bearer {token}"}


__all__ = ["EvalApiContext"]
