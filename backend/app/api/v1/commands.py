"""Command management endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status, Query
from sqlalchemy import select

from app.api.deps import DbSession, CurrentUser, OperatorUser, CurrentAgent
from app.core.redis import command_queue
from app.models.command import Command, CommandType, CommandStatus
from app.models.miner import Miner
from app.schemas.command import (
    CommandCreate,
    CommandResponse,
    CommandResult,
    CommandBatchStatus,
)

router = APIRouter()


@router.get("", response_model=list[CommandResponse])
async def list_commands(
    current_user: CurrentUser,
    db: DbSession,
    status: CommandStatus | None = None,
    miner_id: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
) -> list[Command]:
    """List recent commands."""
    query = select(Command).where(Command.org_id == current_user.org_id)

    if status:
        query = query.where(Command.status == status)
    if miner_id:
        query = query.where(Command.miner_id == miner_id)

    query = query.order_by(Command.created_at.desc()).limit(limit)

    result = await db.execute(query)
    return list(result.scalars().all())


@router.post("", response_model=CommandResponse, status_code=status.HTTP_201_CREATED)
async def create_command(
    cmd_data: CommandCreate,
    current_user: OperatorUser,
    db: DbSession,
) -> Command:
    """Create and queue a command."""
    # Determine target miners
    target_miners = []

    if cmd_data.miner_id:
        result = await db.execute(
            select(Miner).where(
                Miner.id == cmd_data.miner_id,
                Miner.org_id == current_user.org_id,
            )
        )
        miner = result.scalar_one_or_none()
        if not miner:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Miner not found",
            )
        target_miners = [miner]

    elif cmd_data.miner_ids:
        result = await db.execute(
            select(Miner).where(
                Miner.id.in_(cmd_data.miner_ids),
                Miner.org_id == current_user.org_id,
            )
        )
        target_miners = list(result.scalars().all())

    elif cmd_data.site_id:
        result = await db.execute(
            select(Miner).where(
                Miner.site_id == cmd_data.site_id,
                Miner.org_id == current_user.org_id,
            )
        )
        target_miners = list(result.scalars().all())

    elif cmd_data.group_id:
        from app.models.miner import MinerGroupAssignment
        result = await db.execute(
            select(Miner)
            .join(MinerGroupAssignment)
            .where(
                MinerGroupAssignment.group_id == cmd_data.group_id,
                Miner.org_id == current_user.org_id,
            )
        )
        target_miners = list(result.scalars().all())

    if not target_miners:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No target miners specified or found",
        )

    # For single miner, create direct command
    if len(target_miners) == 1:
        miner = target_miners[0]
        if not miner.agent_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Miner has no associated agent",
            )

        command = Command(
            org_id=current_user.org_id,
            agent_id=miner.agent_id,
            miner_id=miner.id,
            command_type=cmd_data.command_type,
            params=cmd_data.params,
            created_by=current_user.id,
        )
        db.add(command)
        await db.commit()
        await db.refresh(command)

        # Queue command
        await command_queue.enqueue(miner.agent_id, {
            "id": command.id,
            "type": cmd_data.command_type.value,
            "miner_id": miner.id,
            "miner_ip": miner.ip_address,
            "api_type": miner.api_type,
            "api_port": miner.api_port,
            "params": cmd_data.params,
        })

        return command

    # For multiple miners, this would create a batch
    # (simplified - would need batch tracking)
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Use /miners/bulk/action for multiple miners",
    )


@router.get("/{command_id}", response_model=CommandResponse)
async def get_command(
    command_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> Command:
    """Get command by ID."""
    result = await db.execute(
        select(Command).where(
            Command.id == command_id,
            Command.org_id == current_user.org_id,
        )
    )
    command = result.scalar_one_or_none()

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found",
        )

    return command


@router.post("/{command_id}/cancel", response_model=CommandResponse)
async def cancel_command(
    command_id: str,
    current_user: OperatorUser,
    db: DbSession,
) -> Command:
    """Cancel a pending command."""
    result = await db.execute(
        select(Command).where(
            Command.id == command_id,
            Command.org_id == current_user.org_id,
        )
    )
    command = result.scalar_one_or_none()

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found",
        )

    if command.status not in [CommandStatus.PENDING, CommandStatus.QUEUED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel command in status: {command.status.value}",
        )

    command.status = CommandStatus.CANCELLED
    command.completed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(command)

    return command


@router.get("/batch/{batch_id}", response_model=CommandBatchStatus)
async def get_batch_status(
    batch_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> CommandBatchStatus:
    """Get status of a command batch."""
    result = await db.execute(
        select(Command).where(
            Command.batch_id == batch_id,
            Command.org_id == current_user.org_id,
        )
    )
    commands = list(result.scalars().all())

    if not commands:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch not found",
        )

    return CommandBatchStatus(
        batch_id=batch_id,
        total=len(commands),
        pending=sum(1 for c in commands if c.status == CommandStatus.PENDING),
        executing=sum(1 for c in commands if c.status == CommandStatus.EXECUTING),
        success=sum(1 for c in commands if c.status == CommandStatus.SUCCESS),
        failed=sum(1 for c in commands if c.status == CommandStatus.FAILED),
        commands=commands,
    )


# Agent-facing endpoints


@router.post("/result")
async def report_command_result(
    result_data: CommandResult,
    agent: CurrentAgent,
    db: DbSession,
) -> dict:
    """Report command execution result from agent."""
    result = await db.execute(
        select(Command).where(
            Command.id == result_data.command_id,
            Command.agent_id == agent.id,
        )
    )
    command = result.scalar_one_or_none()

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found",
        )

    command.status = result_data.status
    command.result = result_data.result
    command.error_message = result_data.error_message
    command.completed_at = result_data.executed_at

    # Update batch progress if applicable
    if command.batch_id:
        batch_result = await db.execute(
            select(Command).where(Command.batch_id == command.batch_id)
        )
        batch_commands = list(batch_result.scalars().all())
        completed = sum(1 for c in batch_commands if c.status in [
            CommandStatus.SUCCESS, CommandStatus.FAILED, CommandStatus.TIMEOUT
        ])
        for c in batch_commands:
            c.batch_completed = completed

    await db.commit()

    # Report to Redis for real-time updates
    await command_queue.report_result(command.id, {
        "status": result_data.status.value,
        "result": result_data.result,
        "error": result_data.error_message,
    })

    return {"status": "ok"}
