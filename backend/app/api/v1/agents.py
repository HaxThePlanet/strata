"""Agent endpoints for on-premise agent management."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, CurrentUser, AdminUser, CurrentAgent
from app.core.security import create_api_key
from app.core.redis import get_redis
from app.models.agent import Agent, AgentStatus
from app.models.site import Site
from app.schemas.agent import (
    AgentCreate, AgentUpdate, AgentResponse, 
    AgentHeartbeat, AgentRegistration,
)
from app.schemas.command import CommandResponse
from app.schemas.miner import MinerDiscovery

router = APIRouter()


@router.get("/agents", response_model=list[AgentResponse])
async def list_agents(current_user: CurrentUser, db: DbSession):
    """List all agents in the organization."""
    result = await db.execute(
        select(Agent).where(Agent.organization_id == current_user.organization_id)
    )
    agents = result.scalars().all()
    
    # Mask API keys for non-admin users
    for agent in agents:
        agent.api_key = agent.api_key[:8] + "..." + agent.api_key[-4:]
    
    return agents


@router.post("/agents", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(data: AgentCreate, current_user: AdminUser, db: DbSession):
    """Create a new agent (admin only). Returns the API key once."""
    # Validate site if provided
    if data.site_id:
        result = await db.execute(
            select(Site).where(
                Site.id == data.site_id,
                Site.organization_id == current_user.organization_id,
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Site not found")
    
    agent = Agent(
        organization_id=current_user.organization_id,
        site_id=data.site_id,
        name=data.name,
        description=data.description,
        api_key=create_api_key(),
        scan_interval=data.scan_interval,
        poll_interval=data.poll_interval,
        scan_subnets=str(data.scan_subnets) if data.scan_subnets else None,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    
    # Return with full API key (only time it's shown)
    return agent


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: UUID, current_user: CurrentUser, db: DbSession):
    """Get a specific agent."""
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Mask API key
    agent.api_key = agent.api_key[:8] + "..." + agent.api_key[-4:]
    return agent


@router.patch("/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    data: AgentUpdate,
    current_user: AdminUser,
    db: DbSession,
):
    """Update an agent (admin only)."""
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    update_data = data.model_dump(exclude_unset=True)
    
    # Handle scan_subnets specially
    if "scan_subnets" in update_data:
        update_data["scan_subnets"] = str(update_data["scan_subnets"])
    
    for field, value in update_data.items():
        setattr(agent, field, value)
    
    await db.commit()
    await db.refresh(agent)
    
    agent.api_key = agent.api_key[:8] + "..." + agent.api_key[-4:]
    return agent


@router.delete("/agents/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(agent_id: UUID, current_user: AdminUser, db: DbSession):
    """Delete an agent (admin only)."""
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    await db.delete(agent)
    await db.commit()


@router.post("/agents/{agent_id}/regenerate-key", response_model=AgentResponse)
async def regenerate_api_key(agent_id: UUID, current_user: AdminUser, db: DbSession):
    """Regenerate agent API key (admin only). Returns new key once."""
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent.api_key = create_api_key()
    await db.commit()
    await db.refresh(agent)
    
    return agent


# Agent-facing endpoints (authenticated by API key)
@router.post("/agent/register")
async def register_agent(data: AgentRegistration, db: DbSession):
    """Agent registration/authentication endpoint."""
    result = await db.execute(select(Agent).where(Agent.api_key == data.api_key))
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    
    if not agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agent is disabled",
        )
    
    # Update agent info
    agent.version = data.version
    agent.hostname = data.hostname
    agent.ip_address = data.ip_address
    agent.os_info = data.os_info
    agent.status = AgentStatus.ONLINE
    agent.last_heartbeat = datetime.now(timezone.utc)
    
    await db.commit()
    
    return {
        "agent_id": str(agent.id),
        "organization_id": str(agent.organization_id),
        "site_id": str(agent.site_id) if agent.site_id else None,
        "scan_interval": agent.scan_interval,
        "poll_interval": agent.poll_interval,
        "scan_subnets": agent.scan_subnets,
    }


@router.post("/agent/heartbeat")
async def agent_heartbeat(data: AgentHeartbeat, agent: CurrentAgent, db: DbSession):
    """Agent heartbeat to maintain connection status."""
    agent.version = data.version
    agent.hostname = data.hostname
    agent.ip_address = data.ip_address
    agent.os_info = data.os_info
    agent.miner_count = data.miner_count
    agent.status = AgentStatus.ONLINE
    agent.last_heartbeat = datetime.now(timezone.utc)
    
    await db.commit()
    
    # Check for pending commands
    redis = await get_redis()
    commands = await redis.get_pending_commands(str(agent.id))
    
    return {
        "status": "ok",
        "pending_commands": len(commands),
    }


@router.get("/agent/commands", response_model=list[CommandResponse])
async def get_agent_commands(agent: CurrentAgent, db: DbSession):
    """Get pending commands for the agent."""
    redis = await get_redis()
    commands = []
    
    # Get all pending commands
    while True:
        cmd = await redis.dequeue_command(str(agent.id))
        if cmd is None:
            break
        commands.append(cmd)
    
    return commands


@router.post("/agent/miners/discovered")
async def report_discovered_miners(
    miners: list[MinerDiscovery],
    agent: CurrentAgent,
    db: DbSession,
):
    """Report discovered miners from network scan."""
    from app.models.miner import Miner, MinerStatus
    
    created = 0
    updated = 0
    
    for miner_data in miners:
        # Check if miner already exists
        result = await db.execute(
            select(Miner).where(
                Miner.site_id == agent.site_id,
                Miner.ip_address == miner_data.ip_address,
            )
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            # Update existing miner
            existing.mac_address = miner_data.mac_address or existing.mac_address
            existing.manufacturer = miner_data.manufacturer
            existing.model = miner_data.model or existing.model
            existing.hostname = miner_data.hostname or existing.hostname
            existing.serial_number = miner_data.serial_number or existing.serial_number
            existing.firmware_version = miner_data.firmware_version or existing.firmware_version
            existing.agent_id = agent.id
            existing.status = MinerStatus.ONLINE
            existing.last_seen = datetime.now(timezone.utc)
            updated += 1
        else:
            # Create new miner
            miner = Miner(
                site_id=agent.site_id,
                agent_id=agent.id,
                ip_address=miner_data.ip_address,
                mac_address=miner_data.mac_address,
                manufacturer=miner_data.manufacturer,
                model=miner_data.model,
                hostname=miner_data.hostname,
                serial_number=miner_data.serial_number,
                firmware_version=miner_data.firmware_version,
                api_port=miner_data.api_port,
                status=MinerStatus.ONLINE,
                discovered_at=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
            )
            db.add(miner)
            created += 1
    
    agent.last_scan = datetime.now(timezone.utc)
    await db.commit()
    
    return {"created": created, "updated": updated}
