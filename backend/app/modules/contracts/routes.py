from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.adapters.db.models import Document, User
from app.core.dependencies import current_user, database_session
from app.domain.rbac import can_delete_document

router = APIRouter(prefix="/documents", tags=["documents"])


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> None:
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND"})
    if not can_delete_document(
        user.role, current_user_id=user.id, uploaded_by=document.uploaded_by
    ):
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN"})
    session.delete(document)
    session.commit()
