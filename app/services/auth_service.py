from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import audit_service


def register(db: Session, data: RegisterRequest) -> User:
    settings = get_settings()
    count = db.query(func.count(User.id)).scalar() or 0

    if count == 0 and settings.allow_bootstrap_register:
        role = data.role or UserRole.ADMIN
    elif settings.allow_public_registration:
        role = UserRole.VIEWER
        if data.role is not None and data.role != UserRole.VIEWER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Public registration is limited to viewer role",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration is disabled. Ask an administrator to create your account.",
        )

    existing = db.query(User).filter(User.email == str(data.email).lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(
        email=str(data.email).lower(),
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    audit_service.write_audit(
        db,
        user_id=user.id,
        action="user.register",
        entity_type="user",
        entity_id=str(user.id),
        details={"email": user.email, "role": user.role.value},
    )
    db.commit()
    db.refresh(user)
    return user


def login(db: Session, data: LoginRequest) -> tuple[str, User]:
    user = db.query(User).filter(User.email == str(data.email).lower()).first()
    if user is None or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    token = create_access_token(
        str(user.id),
        extra_claims={"role": user.role.value, "email": user.email},
    )
    audit_service.write_audit(
        db,
        user_id=user.id,
        action="auth.login",
        entity_type="user",
        entity_id=str(user.id),
        details=None,
    )
    db.commit()
    return token, user
