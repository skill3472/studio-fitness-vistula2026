from datetime import date

from fastapi import APIRouter, Depends, Query

from auth.dependencies import get_user
from auth.models import User
from common.db.dependencies import get_db
from config import settings
from passes.exceptions import PassCheckFailed
from passes.models import (
    ClientPassRead,
    ExtraEntryPrice,
    PassCheckResult,
    PassTypeRead,
)
from passes.service import PassService, client_pass_read, pass_type_read

router = APIRouter()


@router.get("/types")
def list_pass_types(db=Depends(get_db)) -> list[PassTypeRead]:
    """Pass types in the studio's offer (US-01-03). Public, also for guests."""
    return [pass_type_read(t) for t in PassService(db).list_pass_types()]


@router.get("/extra-entry-price")
def get_extra_entry_price() -> ExtraEntryPrice:
    """
    Price of one extra entry bought at the reception when a quantity pass runs
    out (US-01-08). Public; null when the studio has not set it.
    """
    return ExtraEntryPrice(price=settings.EXTRA_ENTRY_PRICE)


@router.get("/me")
def get_my_pass(
    db=Depends(get_db), user: User = Depends(get_user)
) -> ClientPassRead | None:
    """
    The logged-in client's pass (US-01-05), or null when they have none
    ("Nie masz aktywnego karnetu"). An expired pass has status "expired".
    """
    client_pass = PassService(db).get_current_pass(user.id)
    return client_pass_read(client_pass) if client_pass else None


@router.get("/me/all")
def list_my_passes(
    db=Depends(get_db), user: User = Depends(get_user)
) -> list[ClientPassRead]:
    """All of the logged-in client's passes, newest first, also ones assigned in advance."""
    return [client_pass_read(p) for p in PassService(db).list_client_passes(user.id)]


@router.get("/me/check")
def check_my_pass(
    on: date = Query(description="Day of the class (YYYY-MM-DD)."),
    db=Depends(get_db),
    user: User = Depends(get_user),
) -> PassCheckResult:
    """Checks whether the logged-in client's pass allows booking a class on that day (US-01-06)."""
    try:
        client_pass = PassService(db).check_pass(user.id, on)
        return PassCheckResult(allowed=True, pass_=client_pass_read(client_pass))
    except PassCheckFailed as e:
        return PassCheckResult(allowed=False, reason=str(e))
