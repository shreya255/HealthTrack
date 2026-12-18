from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import security, services
from app.database import get_db
from app.models import AuthSession, User
from app.schemas import AuthResponse, GoogleLoginRequest, LoginRequest, RegisterRequest, UserRead
from app.security import create_session, get_current_session, get_current_user

router = APIRouter(prefix="/api/auth", tags=["accounts"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=AuthResponse)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = services.register_user(db, data)
    return {"token": create_session(db, user), "user": user}


@router.post("/login", response_model=AuthResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = services.authenticate(db, data.email, data.password)
    if user is None:
        # Same message whether the email or the password is wrong.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    return {"token": create_session(db, user), "user": user}


@router.post("/google", response_model=AuthResponse)
def login_with_google(data: GoogleLoginRequest, db: Session = Depends(get_db)):
    if not security.GOOGLE_CLIENT_ID:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google login is not set up on this server.")
    try:
        claims = security.verify_google_id_token(data.id_token)
    except ValueError:
        # Bad signature, wrong audience, wrong issuer or expired: never trust it.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Google sign-in could not be verified. Please try again.")
    try:
        user = services.login_with_google(db, claims)
    except services.GoogleLoginRefused as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error))
    return {"token": create_session(db, user), "user": user}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(session: AuthSession = Depends(get_current_session), db: Session = Depends(get_db)):
    services.end_session(db, session)


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user
