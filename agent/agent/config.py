"""Agent configuration."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentConfig(BaseSettings):
    """Agent configuration loaded from environment or config file."""

    model_config = SettingsConfigDict(
        env_prefix="AGENT_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    # Agent identification
    api_key: str = Field(..., description="API key for cloud authentication")
    
    # Cloud connection
    cloud_url: str = Field(
        default="https://api.strata.example.com",
        description="Cloud API base URL",
    )
    cloud_timeout: int = Field(default=30, description="API request timeout in seconds")
    
    # Scanning
    scan_enabled: bool = Field(default=True, description="Enable network scanning")
    scan_interval: int = Field(default=300, description="Scan interval in seconds")
    scan_subnets: list[str] = Field(
        default_factory=list,
        description="Subnets to scan (CIDR notation)",
    )
    scan_ports: list[int] = Field(
        default=[4028, 4029, 8080],
        description="Ports to scan for miners",
    )
    scan_timeout: float = Field(default=3.0, description="Per-miner scan timeout")
    
    # Polling
    poll_interval: int = Field(default=60, description="Metrics poll interval in seconds")
    poll_batch_size: int = Field(default=100, description="Miners to poll concurrently")
    poll_timeout: float = Field(default=10.0, description="Per-miner poll timeout")
    
    # Command execution
    command_check_interval: int = Field(default=5, description="Command check interval in seconds")
    command_timeout: float = Field(default=30.0, description="Command execution timeout")
    
    # Heartbeat
    heartbeat_interval: int = Field(default=30, description="Heartbeat interval in seconds")
    
    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_file: Path | None = None
    
    # Data directory
    data_dir: Path = Field(default=Path("/var/lib/strata-agent"), description="Data directory")


def load_config() -> AgentConfig:
    """Load agent configuration."""
    return AgentConfig()
