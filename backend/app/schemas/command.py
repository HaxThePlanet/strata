"""Command schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.command import CommandType, CommandStatus


class CommandCreate(BaseModel):
    """Command creation schema."""
    miner_id: UUID | None = None  # Optional for agent-level commands
    command_type: CommandType
    parameters: dict | None = None


class CommandResponse(BaseModel):
    """Command response schema."""
    id: UUID
    agent_id: UUID
    miner_id: UUID | None
    command_type: CommandType
    parameters: dict | None
    status: CommandStatus
    error_message: str | None
    result: dict | None
    created_by: UUID | None
    created_at: datetime
    queued_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None

    class Config:
        from_attributes = True


class CommandResult(BaseModel):
    """Command execution result from agent."""
    command_id: UUID
    status: CommandStatus
    result: dict | None = None
    error_message: str | None = None


class PoolUpdateParams(BaseModel):
    """Parameters for pool update command."""
    pool1_url: str
    pool1_worker: str
    pool1_password: str = "x"
    pool2_url: str | None = None
    pool2_worker: str | None = None
    pool2_password: str | None = None
    pool3_url: str | None = None
    pool3_worker: str | None = None
    pool3_password: str | None = None


class PowerModeParams(BaseModel):
    """Parameters for power mode command."""
    mode: str  # "low", "normal", "high"


class FirmwareUpdateParams(BaseModel):
    """Parameters for firmware update command."""
    firmware_url: str
    version: str | None = None
    force: bool = False
