from fastapi import APIRouter, Depends, HTTPException

from auth.dependencies import get_admin
from auth.models import User, UserRead
from common.db.dependencies import get_db
from passes.exceptions import PassException
from passes.models import ClientPassRead, PassAssign, PassTopUpCreate, PassTopUpRead
from passes.service import PassService, client_pass_read, top_up_read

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


@router.post("/{user_id}/passes/{pass_id}/top-ups", status_code=201)
def top_up_pass(
    user_id: int,
    pass_id: int,
    data: PassTopUpCreate,
    db=Depends(get_db),
    admin: User = Depends(get_admin),
) -> PassTopUpRead:
    """
    Adds extra entries to a client's used-up quantity pass (US-01-08). The price
    per entry comes from EXTRA_ENTRY_PRICE; the reception takes the payment.
    """
    try:
        top_up = PassService(db).top_up(
            user_id, pass_id, data.entries, added_by_id=admin.id
        )
        return top_up_read(top_up)
    except PassException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))


@router.get("/{user_id}/passes/{pass_id}/top-ups")
def list_pass_top_ups(
    user_id: int, pass_id: int, db=Depends(get_db)
) -> list[PassTopUpRead]:
    """Extra entries added to a client's pass, oldest first."""
    service = PassService(db)
    try:
        service.get_client(user_id)
    except PassException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    passes = {p.id for p in service.list_client_passes(user_id)}
    if pass_id not in passes:
        raise HTTPException(status_code=404, detail="Nie znaleziono karnetu")
    return [top_up_read(t) for t in service.list_top_ups(pass_id)]
