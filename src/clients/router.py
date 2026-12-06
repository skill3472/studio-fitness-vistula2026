from fastapi import APIRouter, Depends, HTTPException

from auth.dependencies import get_admin
from auth.models import User, UserRead
from common.db.dependencies import get_db
from passes.exceptions import PassException
from passes.models import ClientPassRead, PassAssign
from passes.service import PassService, client_pass_read

# Every endpoint here is for the admin (reception) only.
router = APIRouter(dependencies=[Depends(get_admin)])


@router.get("")
def list_clients(db=Depends(get_db)) -> list[UserRead]:
    """All client accounts."""
    return [UserRead.model_validate(u) for u in PassService(db).list_clients()]


@router.get("/{user_id}")
def get_client(user_id: int, db=Depends(get_db)) -> UserRead:
    try:
        return UserRead.model_validate(PassService(db).get_client(user_id))
    except PassException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))


@router.get("/{user_id}/passes")
def list_client_passes(user_id: int, db=Depends(get_db)) -> list[ClientPassRead]:
    """A client's pass history, newest first."""
    service = PassService(db)
    try:
        service.get_client(user_id)
    except PassException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return [client_pass_read(p) for p in service.list_client_passes(user_id)]


@router.post("/{user_id}/passes", status_code=201)
def assign_pass(
    user_id: int,
    data: PassAssign,
    db=Depends(get_db),
    admin: User = Depends(get_admin),
) -> ClientPassRead:
    """Assigns a pass to a client (US-01-04)."""
    try:
        client_pass = PassService(db).assign_pass(
            user_id, data, assigned_by_id=admin.id
        )
        return client_pass_read(client_pass)
    except PassException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
