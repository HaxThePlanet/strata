"""Site management endpoints."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, func

from app.api.deps import DbSession, CurrentUser, AdminUser
from app.models.site import Site
from app.models.miner import Miner, MinerStatus
from app.schemas.site import SiteCreate, SiteUpdate, SiteResponse, SiteSummary

router = APIRouter()


@router.get("", response_model=list[SiteResponse])
async def list_sites(
    current_user: CurrentUser,
    db: DbSession,
) -> list[Site]:
    """List all sites in organization."""
    result = await db.execute(
        select(Site).where(Site.org_id == current_user.org_id)
    )
    return list(result.scalars().all())


@router.post("", response_model=SiteResponse, status_code=status.HTTP_201_CREATED)
async def create_site(
    site_data: SiteCreate,
    current_user: AdminUser,
    db: DbSession,
) -> Site:
    """Create new site (admin only)."""
    site = Site(
        **site_data.model_dump(),
        org_id=current_user.org_id,
    )
    db.add(site)
    await db.commit()
    await db.refresh(site)

    return site


@router.get("/{site_id}", response_model=SiteResponse)
async def get_site(
    site_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> Site:
    """Get site by ID."""
    result = await db.execute(
        select(Site).where(Site.id == site_id, Site.org_id == current_user.org_id)
    )
    site = result.scalar_one_or_none()

    if not site:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site not found",
        )

    return site


@router.patch("/{site_id}", response_model=SiteResponse)
async def update_site(
    site_id: str,
    site_data: SiteUpdate,
    current_user: AdminUser,
    db: DbSession,
) -> Site:
    """Update site (admin only)."""
    result = await db.execute(
        select(Site).where(Site.id == site_id, Site.org_id == current_user.org_id)
    )
    site = result.scalar_one_or_none()

    if not site:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site not found",
        )

    update_data = site_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(site, field, value)

    await db.commit()
    await db.refresh(site)

    return site


@router.delete("/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_site(
    site_id: str,
    current_user: AdminUser,
    db: DbSession,
) -> None:
    """Delete site (admin only)."""
    result = await db.execute(
        select(Site).where(Site.id == site_id, Site.org_id == current_user.org_id)
    )
    site = result.scalar_one_or_none()

    if not site:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site not found",
        )

    await db.delete(site)
    await db.commit()


@router.get("/{site_id}/summary", response_model=SiteSummary)
async def get_site_summary(
    site_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> SiteSummary:
    """Get site summary with current metrics."""
    result = await db.execute(
        select(Site).where(Site.id == site_id, Site.org_id == current_user.org_id)
    )
    site = result.scalar_one_or_none()

    if not site:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site not found",
        )

    # Get miner stats
    total_result = await db.execute(
        select(func.count(Miner.id)).where(Miner.site_id == site_id)
    )
    total_miners = total_result.scalar() or 0

    online_result = await db.execute(
        select(func.count(Miner.id)).where(
            Miner.site_id == site_id,
            Miner.status == MinerStatus.ONLINE,
        )
    )
    online_miners = online_result.scalar() or 0

    offline_result = await db.execute(
        select(func.count(Miner.id)).where(
            Miner.site_id == site_id,
            Miner.status == MinerStatus.OFFLINE,
        )
    )
    offline_miners = offline_result.scalar() or 0

    warning_result = await db.execute(
        select(func.count(Miner.id)).where(
            Miner.site_id == site_id,
            Miner.status == MinerStatus.WARNING,
        )
    )
    warning_miners = warning_result.scalar() or 0

    # Get metrics
    metrics_result = await db.execute(
        select(
            func.sum(Miner.hashrate_th),
            func.avg(Miner.temperature_avg),
            func.max(Miner.temperature_max),
            func.sum(Miner.power_watts),
        ).where(
            Miner.site_id == site_id,
            Miner.status == MinerStatus.ONLINE,
        )
    )
    row = metrics_result.one()

    return SiteSummary(
        id=site.id,
        name=site.name,
        total_miners=total_miners,
        online_miners=online_miners,
        offline_miners=offline_miners,
        warning_miners=warning_miners,
        total_hashrate_th=row[0] or 0,
        avg_temperature=row[1] or 0,
        max_temperature=row[2] or 0,
        total_power_kw=(row[3] or 0) / 1000,
        total_accepted=0,  # Would come from TimescaleDB
        total_rejected=0,
        efficiency=None,
    )
