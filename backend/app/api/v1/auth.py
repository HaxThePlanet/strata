"""Authentication endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, CurrentUser
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    create_refresh_token,
    decode_token,
)
from app.models.user import User
from app.models.organization import Organization
from app.schemas.auth import LoginRequest, Token
from app.schemas.user import UserCreate, UserResponse
from app.schemas.organization import OrganizationCreate

router = APIRouter()


@router.post("/auth/login", response_model=Token)
async def login(request: LoginRequest, db: DbSession):
    """Authenticate user and return access token."""
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    
    # Update last login
    user.last_login = datetime.now(timezone.utc)
    await db.commit()
    
    # Create tokens
    token_data = {
        "sub": str(user.id),
        "org_id": str(user.organization_id),
        "role": user.role.value,
    }
    
    return Token(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.post("/auth/refresh", response_model=Token)
async def refresh_token(refresh_token: str, db: DbSession):
    """Refresh access token using refresh token."""
    payload = decode_token(refresh_token)
    
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    
    token_data = {
        "sub": str(user.id),
        "org_id": str(user.organization_id),
        "role": user.role.value,
    }
    
    return Token(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    org_data: OrganizationCreate,
    user_data: UserCreate,
    db: DbSession,
):
    """Register a new organization and owner user."""
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Check if org slug already exists
    result = await db.execute(select(Organization).where(Organization.slug == org_data.slug))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization slug already taken",
        )
    
    # Create organization
    org = Organization(
        name=org_data.name,
        slug=org_data.slug,
        description=org_data.description,
        timezone=org_data.timezone,
        currency=org_data.currency,
    )
    db.add(org)
    await db.flush()  # Get org.id
    
    # Create owner user
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name or user_data.email,
        org_id=org.id,
        roles=["owner"],
        is_verified=False,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return user


@router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: CurrentUser):
    """Get current user information."""
    return current_user


@router.post("/auth/change-password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: CurrentUser,
    db: DbSession,
):
    """Change current user's password."""
    if not verify_password(current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password",
        )
    
    current_user.hashed_password = get_password_hash(new_password)
    await db.commit()
    
    return {"message": "Password changed successfully"}
