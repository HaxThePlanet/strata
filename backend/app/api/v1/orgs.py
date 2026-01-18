"""Organization endpoints."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, CurrentUser, AdminUser
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from app.schemas.organization import OrganizationUpdate, OrganizationResponse
from app.schemas.user import UserCreate, UserUpdate, UserResponse

router = APIRouter()


@router.get("/organizations/current", response_model=OrganizationResponse)
async def get_current_organization(current_user: CurrentUser, db: DbSession):
    """Get the current user's organization."""
    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


@router.patch("/organizations/current", response_model=OrganizationResponse)
async def update_current_organization(
    data: OrganizationUpdate,
    current_user: AdminUser,
    db: DbSession,
):
    """Update the current user's organization (admin only)."""
    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(org, field, value)
    
    await db.commit()
    await db.refresh(org)
    return org


# User management within organization
@router.get("/users", response_model=list[UserResponse])
async def list_users(current_user: CurrentUser, db: DbSession):
    """List all users in the current organization."""
    result = await db.execute(
        select(User).where(User.organization_id == current_user.organization_id)
    )
    return result.scalars().all()


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(data: UserCreate, current_user: AdminUser, db: DbSession):
    """Create a new user in the organization (admin only)."""
    # Check email uniqueness
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Check user limit
    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = result.scalar_one()
    
    result = await db.execute(
        select(User).where(User.organization_id == current_user.organization_id)
    )
    user_count = len(result.scalars().all())
    
    if user_count >= org.max_users:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User limit reached ({org.max_users})",
        )
    
    user = User(
        email=data.email,
        hashed_password=get_password_hash(data.password),
        full_name=data.full_name,
        phone=data.phone,
        organization_id=current_user.organization_id,
        role=data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: UUID, current_user: CurrentUser, db: DbSession):
    """Get a specific user."""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.organization_id == current_user.organization_id,
        )
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    data: UserUpdate,
    current_user: AdminUser,
    db: DbSession,
):
    """Update a user (admin only)."""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.organization_id == current_user.organization_id,
        )
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prevent demoting the last owner
    if user.role == UserRole.OWNER and data.role and data.role != UserRole.OWNER:
        result = await db.execute(
            select(User).where(
                User.organization_id == current_user.organization_id,
                User.role == UserRole.OWNER,
            )
        )
        owners = result.scalars().all()
        if len(owners) == 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the last owner",
            )
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: UUID, current_user: AdminUser, db: DbSession):
    """Delete a user (admin only)."""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.organization_id == current_user.organization_id,
        )
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prevent deleting self
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete yourself",
        )
    
    # Prevent deleting the last owner
    if user.role == UserRole.OWNER:
        result = await db.execute(
            select(User).where(
                User.organization_id == current_user.organization_id,
                User.role == UserRole.OWNER,
            )
        )
        owners = result.scalars().all()
        if len(owners) == 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the last owner",
            )
    
    await db.delete(user)
    await db.commit()
