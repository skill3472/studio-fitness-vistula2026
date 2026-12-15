from fastapi import Depends, HTTPException, Security, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from auth.exceptions import UserException
from auth.models import User
from auth.service import AuthService
from common.db.dependencies import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")
optional_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="api/auth/login", auto_error=False
)


def get_optional_user(
    token: str | None = Security(optional_oauth2_scheme), db: Session = Depends(get_db)
) -> User | None:
    """
    The logged-in user, or None for a guest. For public pages (the schedule):
    an invalid or expired token is treated as a guest, so it never hides the page.
    """
    if token is None:
        return None
    try:
        return AuthService(db).get_current_user(token)
    except UserException:
        return None


def get_user(
    token: str = Security(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    try:
        return AuthService(db).get_current_user(token)
    except UserException as e:
        raise HTTPException(
            status_code=e.status_code,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_admin(user: User = Depends(get_user)) -> User:
    """Allows only admins (reception) through; anyone else gets 403."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Brak uprawnień"
        )
    return user
