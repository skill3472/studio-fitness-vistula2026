from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from auth.dependencies import get_user
from auth.exceptions import UserException
from auth.models import Token, User, UserLogin, UserRead, UserRegister
from auth.service import AuthService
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
