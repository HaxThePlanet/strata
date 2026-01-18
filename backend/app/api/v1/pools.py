"""Pool template management endpoints."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, CurrentUser, OperatorUser
from app.models.pool import PoolTemplate
from app.schemas.pool import (
    PoolTemplateCreate,
    PoolTemplateUpdate,
    PoolTemplateResponse,
)

router = APIRouter()


@router.get("/templates", response_model=list[PoolTemplateResponse])
async def list_pool_templates(
    current_user: CurrentUser,
    db: DbSession,
) -> list[PoolTemplate]:
    """List all pool templates."""
    result = await db.execute(
        select(PoolTemplate).where(PoolTemplate.org_id == current_user.org_id)
    )
    return list(result.scalars().all())


@router.post("/templates", response_model=PoolTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_pool_template(
    template_data: PoolTemplateCreate,
    current_user: OperatorUser,
    db: DbSession,
) -> PoolTemplate:
    """Create new pool template."""
    template = PoolTemplate(
        **template_data.model_dump(),
        org_id=current_user.org_id,
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    return template


@router.get("/templates/{template_id}", response_model=PoolTemplateResponse)
async def get_pool_template(
    template_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> PoolTemplate:
    """Get pool template by ID."""
    result = await db.execute(
        select(PoolTemplate).where(
            PoolTemplate.id == template_id,
            PoolTemplate.org_id == current_user.org_id,
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pool template not found",
        )

    return template


@router.patch("/templates/{template_id}", response_model=PoolTemplateResponse)
async def update_pool_template(
    template_id: str,
    template_data: PoolTemplateUpdate,
    current_user: OperatorUser,
    db: DbSession,
) -> PoolTemplate:
    """Update pool template."""
    result = await db.execute(
        select(PoolTemplate).where(
            PoolTemplate.id == template_id,
            PoolTemplate.org_id == current_user.org_id,
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pool template not found",
        )

    update_data = template_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(template, field, value)

    await db.commit()
    await db.refresh(template)

    return template


@router.delete("/templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pool_template(
    template_id: str,
    current_user: OperatorUser,
    db: DbSession,
) -> None:
    """Delete pool template."""
    result = await db.execute(
        select(PoolTemplate).where(
            PoolTemplate.id == template_id,
            PoolTemplate.org_id == current_user.org_id,
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pool template not found",
        )

    await db.delete(template)
    await db.commit()
