from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm

from auth.dependencies import get_user
from auth.exceptions import UserException
from auth.models import (
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetVerify,
    Token,
    User,
    UserLogin,
    UserRead,
    UserRegister,
)
from auth.service import AuthService
from common import mail
from common.db.dependencies import get_db

router = APIRouter()


@router.post("/register", status_code=201)
def register(user: UserRegister, db=Depends(get_db)) -> UserRead:
    """Registers a new client account (US-01-01)."""
    try:
        created_user: User = AuthService(db).create_user(user)
        return UserRead.model_validate(created_user)
    except UserException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))


@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db=Depends(get_db)
) -> Token:
    try:
        user_data = UserLogin(username=form_data.username, password=form_data.password)
        return AuthService(db).login(user_data)
    except UserException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))


@router.post("/password-reset", status_code=202)
def request_password_reset(
    data: PasswordResetRequest, background_tasks: BackgroundTasks, db=Depends(get_db)
) -> Response:
    """
    Step 1 of password recovery (US-01-09): e-mails a one-time code. Always 202,
    whether or not the account exists, so the form does not reveal who has one.
    """
    message = AuthService(db).request_password_reset(data.email)
    if message is not None:
        background_tasks.add_task(mail.send, [message])
    return Response(status_code=202)


@router.post("/password-reset/verify", status_code=204)
def verify_password_reset_code(
    data: PasswordResetVerify, db=Depends(get_db)
) -> Response:
    """Step 2: checks the code; 400 "Niepoprawny lub wygasły kod" when it is not valid."""
    try:
        AuthService(db).verify_reset_code(data.email, data.code)
    except UserException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return Response(status_code=204)


@router.post("/password-reset/confirm", status_code=204)
def confirm_password_reset(data: PasswordResetConfirm, db=Depends(get_db)) -> Response:
    """Step 3: sets the new password with the same code, which then stops working."""
    try:
        AuthService(db).reset_password(data.email, data.code, data.password)
    except UserException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return Response(status_code=204)


@router.get("/me")
def get_me(user: User = Depends(get_user)) -> UserRead:
    """Returns the logged-in user's own data (US-01-02)."""
    return UserRead.model_validate(user)


@router.get("/{id}")
def get_user_by_id(id: int, db=Depends(get_db), user=Depends(get_user)) -> UserRead:
    """Finds a user by their ID. Clients may only read themselves; admins anyone."""
    try:
        found_user: User = AuthService(db).get_user_for(user, id)
        return UserRead.model_validate(found_user)
    except UserException as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
