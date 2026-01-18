"""Miner endpoints for miner management."""

from datetime import datetime, timezone
from uuid import UUID
import json

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select, or_, and_, func

from app.api.deps import DbSession, CurrentUser, OperatorUser, CurrentAgent
from app.core.redis import get_redis
from app.models.miner import Miner, MinerStatus, MinerGroup, MinerGroupAssignment
from app.models.site import Site
from app.models.agent import Agent
from app.models.command import Command, CommandType, CommandStatus
from app.schemas.miner import (
    MinerCreate, MinerUpdate, MinerResponse, MinerWithMetrics,
    MinerBulkAction, MinerFilter, SimulatedMinerCreate,
)
from app.schemas.command import CommandCreate, CommandResponse
from app.services.simulator import simulator_client
from app.config import settings

router = APIRouter()


@router.get("/miners", response_model=list[MinerResponse])
async def list_miners(
    current_user: CurrentUser,
    db: DbSession,
    site_id: UUID | None = None,
    agent_id: UUID | None = None,
    status_filter: MinerStatus | None = Query(None, alias="status"),
    manufacturer: str | None = None,
    model: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 50,
):
    """List miners with optional filtering."""
    # Use JOIN to filter by organization in a single query
    query = (
        select(Miner)
        .join(Site)
        .where(Site.organization_id == current_user.organization_id)
    )

    # Apply filters
    if site_id:
        query = query.where(Miner.site_id == site_id)
    if agent_id:
        query = query.where(Miner.agent_id == agent_id)
    if status_filter:
        query = query.where(Miner.status == status_filter)
    if manufacturer:
        query = query.where(Miner.manufacturer == manufacturer)
    if model:
        query = query.where(Miner.model.ilike(f"%{model}%"))
    if search:
        query = query.where(
            or_(
                Miner.ip_address.ilike(f"%{search}%"),
                Miner.hostname.ilike(f"%{search}%"),
                Miner.serial_number.ilike(f"%{search}%"),
                Miner.mac_address.ilike(f"%{search}%"),
            )
        )

    # Pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/miners/stats")
async def get_miner_stats(current_user: CurrentUser, db: DbSession):
    """Get miner statistics for the organization."""
    # Count by status using SQL aggregation with JOIN
    status_result = await db.execute(
        select(Miner.status, func.count())
        .join(Site)
        .where(Site.organization_id == current_user.organization_id)
        .group_by(Miner.status)
    )
    status_counts = {row[0]: row[1] for row in status_result.all()}

    # Count by manufacturer using SQL aggregation
    manufacturer_result = await db.execute(
        select(Miner.manufacturer, func.count())
        .join(Site)
        .where(Site.organization_id == current_user.organization_id)
        .group_by(Miner.manufacturer)
    )
    by_manufacturer = {row[0].value: row[1] for row in manufacturer_result.all()}

    # Count by model using SQL aggregation
    model_result = await db.execute(
        select(Miner.model, func.count())
        .join(Site)
        .where(
            Site.organization_id == current_user.organization_id,
            Miner.model.isnot(None)
        )
        .group_by(Miner.model)
    )
    by_model = {row[0]: row[1] for row in model_result.all()}

    total = sum(status_counts.values())

    return {
        "total": total,
        "online": status_counts.get(MinerStatus.ONLINE, 0),
        "offline": status_counts.get(MinerStatus.OFFLINE, 0),
        "warning": status_counts.get(MinerStatus.WARNING, 0),
        "error": status_counts.get(MinerStatus.ERROR, 0),
        "by_manufacturer": by_manufacturer,
        "by_model": by_model,
    }


@router.post("/miners", response_model=MinerResponse, status_code=status.HTTP_201_CREATED)
async def create_miner(data: MinerCreate, current_user: OperatorUser, db: DbSession):
    """Manually create a miner."""
    # Validate site ownership
    result = await db.execute(
        select(Site).where(
            Site.id == data.site_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Site not found")
    
    # Check for duplicate IP
    result = await db.execute(
        select(Miner).where(
            Miner.site_id == data.site_id,
            Miner.ip_address == data.ip_address,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Miner with this IP already exists at this site",
        )
    
    miner = Miner(
        site_id=data.site_id,
        agent_id=data.agent_id,
        ip_address=data.ip_address,
        mac_address=data.mac_address,
        hostname=data.hostname,
        manufacturer=data.manufacturer,
        model=data.model,
        serial_number=data.serial_number,
        firmware_version=data.firmware_version,
        location=data.location,
        api_port=data.api_port,
        web_port=data.web_port,
        api_password=data.api_password,
        tags=json.dumps(data.tags) if data.tags else None,
        notes=data.notes,
    )
    db.add(miner)
    await db.commit()
    await db.refresh(miner)
    return miner


# Mapping from (manufacturer, model) to simulator miner type
SIMULATOR_MODEL_MAP = {
    ("bitmain", "S9"): "antminer_s9",
    ("bitmain", "S19"): "antminer_s19",
    ("bitmain", "S19 Pro"): "antminer_s19_pro",
    ("bitmain", "S19 XP"): "antminer_s19_xp",
    ("bitmain", "S21"): "antminer_s21",
    ("microbt", "M30S++"): "whatsminer_m30s",
    ("microbt", "M50S"): "whatsminer_m50",
    ("microbt", "M60S"): "whatsminer_m60",
}

# Model display names for the database
SIMULATOR_MODEL_NAMES = {
    "antminer_s9": "Antminer S9",
    "antminer_s19": "Antminer S19",
    "antminer_s19_pro": "Antminer S19 Pro",
    "antminer_s19_xp": "Antminer S19 XP",
    "antminer_s21": "Antminer S21",
    "whatsminer_m30s": "Whatsminer M30S++",
    "whatsminer_m50": "Whatsminer M50S",
    "whatsminer_m60": "Whatsminer M60S",
}


def _generate_simulated_ip(site_id: UUID, existing_count: int) -> str:
    """Generate a unique IP address for a simulated miner."""
    # Use 10.x.x.x range for simulated miners
    base = 10
    site_octet = hash(str(site_id)) % 256
    miner_octet = (existing_count + 1) % 256
    subnet_octet = ((existing_count + 1) // 256) % 256
    return f"{base}.{site_octet}.{subnet_octet}.{miner_octet}"


@router.post("/miners/simulated", response_model=MinerResponse, status_code=status.HTTP_201_CREATED)
async def create_simulated_miner(
    data: SimulatedMinerCreate,
    current_user: OperatorUser,
    db: DbSession,
):
    """Create a simulated miner via the simulator."""
    # Check if simulator is enabled
    if not settings.simulator_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Simulator is not enabled",
        )

    # Validate site ownership
    result = await db.execute(
        select(Site).where(
            Site.id == data.site_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    site = result.scalar_one_or_none()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    # Map model name to simulator type
    miner_type = SIMULATOR_MODEL_MAP.get((data.manufacturer.lower(), data.model))
    if not miner_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown miner model: {data.manufacturer} {data.model}",
        )

    # Generate unique miner ID
    from uuid import uuid4
    miner_id = uuid4()

    # Generate IP if not provided
    if not data.ip_address:
        # Count existing miners for this site to generate unique IP
        count_result = await db.execute(
            select(func.count()).select_from(Miner).where(Miner.site_id == data.site_id)
        )
        existing_count = count_result.scalar() or 0
        ip_address = _generate_simulated_ip(data.site_id, existing_count)
    else:
        ip_address = data.ip_address

    # Check for duplicate IP
    result = await db.execute(
        select(Miner).where(
            Miner.site_id == data.site_id,
            Miner.ip_address == ip_address,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Miner with this IP already exists at this site",
        )

    # Build simulator config
    sim_config = {
        "id": str(miner_id),
        "miner_type": miner_type,
        "ip_address": ip_address,
        "hostname": data.hostname or f"sim-{miner_type.replace('_', '-')}-{str(miner_id)[:8]}",
    }

    # Add pool config if provided
    if data.pool_url:
        sim_config["pools"] = [{
            "url": data.pool_url,
            "user": data.pool_worker or "worker.001",
            "password": "x",
            "priority": 0,
        }]

    # Create miner in simulator
    try:
        await simulator_client.create_miner(sim_config)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to create simulated miner: {str(e)}",
        )

    # Determine manufacturer enum
    from app.models.miner import MinerManufacturer
    manufacturer_enum = (
        MinerManufacturer.BITMAIN if data.manufacturer.lower() == "bitmain"
        else MinerManufacturer.MICROBT if data.manufacturer.lower() == "microbt"
        else MinerManufacturer.OTHER
    )

    # Create miner record in database
    miner = Miner(
        id=miner_id,
        site_id=data.site_id,
        agent_id=data.agent_id,
        ip_address=ip_address,
        hostname=sim_config["hostname"],
        manufacturer=manufacturer_enum,
        model=SIMULATOR_MODEL_NAMES.get(miner_type, data.model),
        status=MinerStatus.ONLINE,
        tags=json.dumps(["simulated"]),
    )
    db.add(miner)
    await db.commit()
    await db.refresh(miner)

    return miner


@router.get("/miners/{miner_id}", response_model=MinerWithMetrics)
async def get_miner(miner_id: UUID, current_user: CurrentUser, db: DbSession):
    """Get a specific miner with current metrics."""
    # Get miner with site validation
    result = await db.execute(
        select(Miner).join(Site).where(
            Miner.id == miner_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    miner = result.scalar_one_or_none()
    if not miner:
        raise HTTPException(status_code=404, detail="Miner not found")
    
    # TODO: Get current metrics from cache/TimescaleDB
    return miner


@router.patch("/miners/{miner_id}", response_model=MinerResponse)
async def update_miner(
    miner_id: UUID,
    data: MinerUpdate,
    current_user: OperatorUser,
    db: DbSession,
):
    """Update a miner."""
    result = await db.execute(
        select(Miner).join(Site).where(
            Miner.id == miner_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    miner = result.scalar_one_or_none()
    if not miner:
        raise HTTPException(status_code=404, detail="Miner not found")
    
    update_data = data.model_dump(exclude_unset=True)
    
    if "tags" in update_data:
        update_data["tags"] = json.dumps(update_data["tags"])
    
    for field, value in update_data.items():
        setattr(miner, field, value)
    
    await db.commit()
    await db.refresh(miner)
    return miner


@router.delete("/miners/{miner_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_miner(miner_id: UUID, current_user: OperatorUser, db: DbSession):
    """Delete a miner."""
    result = await db.execute(
        select(Miner).join(Site).where(
            Miner.id == miner_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    miner = result.scalar_one_or_none()
    if not miner:
        raise HTTPException(status_code=404, detail="Miner not found")
    
    await db.delete(miner)
    await db.commit()


# Miner commands
@router.post("/miners/{miner_id}/commands", response_model=CommandResponse)
async def send_miner_command(
    miner_id: UUID,
    data: CommandCreate,
    current_user: OperatorUser,
    db: DbSession,
):
    """Send a command to a miner."""
    result = await db.execute(
        select(Miner).join(Site).where(
            Miner.id == miner_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    miner = result.scalar_one_or_none()
    if not miner:
        raise HTTPException(status_code=404, detail="Miner not found")
    
    if not miner.agent_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Miner has no assigned agent",
        )
    
    # Create command record
    command = Command(
        agent_id=miner.agent_id,
        miner_id=miner_id,
        command_type=data.command_type,
        parameters=json.dumps(data.parameters) if data.parameters else None,
        created_by=current_user.id,
    )
    db.add(command)
    await db.commit()
    await db.refresh(command)
    
    # Queue command in Redis for agent
    redis = await get_redis()
    await redis.enqueue_command(str(miner.agent_id), {
        "id": str(command.id),
        "miner_id": str(miner_id),
        "command_type": data.command_type.value,
        "parameters": data.parameters,
    })
    
    command.status = CommandStatus.QUEUED
    command.queued_at = datetime.now(timezone.utc)
    await db.commit()
    
    return command


@router.post("/miners/bulk-action", response_model=list[CommandResponse])
async def bulk_miner_action(
    data: MinerBulkAction,
    current_user: OperatorUser,
    db: DbSession,
):
    """Execute a command on multiple miners."""
    # Validate all miners belong to org using JOIN
    result = await db.execute(
        select(Miner)
        .join(Site)
        .where(
            Miner.id.in_(data.miner_ids),
            Site.organization_id == current_user.organization_id,
        )
    )
    miners = result.scalars().all()
    
    if len(miners) != len(data.miner_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some miners not found or not accessible",
        )
    
    commands = []
    redis = await get_redis()
    
    for miner in miners:
        if not miner.agent_id:
            continue
        
        command = Command(
            agent_id=miner.agent_id,
            miner_id=miner.id,
            command_type=data.action,
            parameters=json.dumps(data.parameters) if data.parameters else None,
            created_by=current_user.id,
            status=CommandStatus.QUEUED,
            queued_at=datetime.now(timezone.utc),
        )
        db.add(command)
        commands.append(command)
    
    await db.commit()

    # Queue commands - no refresh needed since UUID is generated client-side
    for command in commands:
        await redis.enqueue_command(str(command.agent_id), {
            "id": str(command.id),
            "miner_id": str(command.miner_id),
            "command_type": command.command_type.value,
            "parameters": data.parameters,
        })

    return commands


# Miner groups
@router.get("/miner-groups", response_model=list[dict])
async def list_miner_groups(current_user: CurrentUser, db: DbSession):
    """List miner groups."""
    # Use JOIN to filter by organization in a single query
    result = await db.execute(
        select(MinerGroup)
        .join(Site, MinerGroup.site_id == Site.id)
        .where(Site.organization_id == current_user.organization_id)
    )
    return [
        {
            "id": g.id,
            "site_id": g.site_id,
            "name": g.name,
            "description": g.description,
            "color": g.color,
        }
        for g in result.scalars().all()
    ]


@router.post("/miner-groups")
async def create_miner_group(
    site_id: UUID,
    name: str,
    description: str | None = None,
    color: str | None = None,
    current_user: OperatorUser = None,
    db: DbSession = None,
):
    """Create a miner group."""
    # Validate site
    result = await db.execute(
        select(Site).where(
            Site.id == site_id,
            Site.organization_id == current_user.organization_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Site not found")
    
    group = MinerGroup(
        site_id=site_id,
        name=name,
        description=description,
        color=color,
    )
    db.add(group)
    await db.commit()
    await db.refresh(group)
    
    return {"id": group.id, "name": group.name}
