"""Organization management endpoints."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, func

from app.api.deps import DbSession, AdminUser, CurrentUser
from app.models.organization import Organization
from app.models.miner import Miner, MinerStatus
from app.models.site import Site
from app.models.agent import Agent
from app.schemas.organization import OrganizationUpdate, OrganizationResponse, OrganizationStats

router = APIRouter()


@router.get("/current", response_model=OrganizationResponse)
async def get_current_organization(
    current_user: CurrentUser,
    db: DbSession,
) -> Organization:
    """Get current user's organization."""
    result = await db.execute(
        select(Organization).where(Organization.id == current_user.org_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    return org


@router.patch("/current", response_model=OrganizationResponse)
async def update_current_organization(
    org_data: OrganizationUpdate,
    current_user: AdminUser,
    db: DbSession,
) -> Organization:
    """Update current organization (admin only)."""
    result = await db.execute(
        select(Organization).where(Organization.id == current_user.org_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    update_data = org_data.model_dump(exclude_unset=True)

    # Non-admin fields that require special permissions
    restricted_fields = ["tier", "max_miners", "max_sites", "max_users"]
    for field in restricted_fields:
        update_data.pop(field, None)

    for field, value in update_data.items():
        setattr(org, field, value)

    await db.commit()
    await db.refresh(org)

    return org


@router.get("/current/stats", response_model=OrganizationStats)
async def get_organization_stats(
    current_user: CurrentUser,
    db: DbSession,
) -> OrganizationStats:
    """Get organization statistics."""
    org_id = current_user.org_id

    # Get miner counts
    total_result = await db.execute(
        select(func.count(Miner.id)).where(Miner.org_id == org_id)
    )
    total_miners = total_result.scalar() or 0

    online_result = await db.execute(
        select(func.count(Miner.id)).where(
            Miner.org_id == org_id,
            Miner.status == MinerStatus.ONLINE,
        )
    )
    online_miners = online_result.scalar() or 0

    offline_result = await db.execute(
        select(func.count(Miner.id)).where(
            Miner.org_id == org_id,
            Miner.status == MinerStatus.OFFLINE,
        )
    )
    offline_miners = offline_result.scalar() or 0

    # Get site count
    site_result = await db.execute(
        select(func.count(Site.id)).where(Site.org_id == org_id)
    )
    total_sites = site_result.scalar() or 0

    # Get agent count
    agent_result = await db.execute(
        select(func.count(Agent.id)).where(Agent.org_id == org_id)
    )
    total_agents = agent_result.scalar() or 0

    # Get hashrate and power totals
    metrics_result = await db.execute(
        select(
            func.sum(Miner.hashrate_th),
            func.sum(Miner.power_watts),
        ).where(
            Miner.org_id == org_id,
            Miner.status == MinerStatus.ONLINE,
        )
    )
    row = metrics_result.one()
    total_hashrate_th = row[0] or 0
    total_power_watts = row[1] or 0

    return OrganizationStats(
        total_miners=total_miners,
        online_miners=online_miners,
        offline_miners=offline_miners,
        total_sites=total_sites,
        total_agents=total_agents,
        total_hashrate_ph=total_hashrate_th / 1000,
        total_power_mw=total_power_watts / 1_000_000,
    )
