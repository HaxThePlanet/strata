"""Command-line interface for miner simulator."""

import asyncio
import json
import signal
import sys
from pathlib import Path
from typing import Optional

import click
import structlog
from rich.console import Console
from rich.table import Table
from rich.live import Live

from .config import MinerConfig, MinerType, SimulatorSettings, PoolConfig
from .miner import MinerSimulator
from .orchestrator import MinerOrchestrator, generate_fleet, create_demo_fleet

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer() if True else structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

console = Console()
logger = structlog.get_logger()


@click.group()
@click.option("--log-level", default="INFO", help="Log level")
@click.pass_context
def main(ctx, log_level: str):
    """ASIC Miner Simulator - Test your mining management platform."""
    import logging
    logging.basicConfig(level=getattr(logging, log_level.upper()))
    ctx.ensure_object(dict)


@main.command()
@click.option("--type", "-t", "miner_type", default="antminer_s19_pro",
              type=click.Choice([t.value for t in MinerType]),
              help="Miner type to simulate")
@click.option("--ip", "-i", default="0.0.0.0", help="IP address to bind")
@click.option("--port", "-p", default=4028, help="Port to listen on")
@click.option("--id", "miner_id", default="sim-001", help="Miner ID")
@click.option("--pool", default="stratum+tcp://pool.example.com:3333", help="Pool URL")
@click.option("--worker", default="worker.001", help="Pool worker name")
@click.option("--password", default="admin", help="API password (for BTMiner)")
def single(miner_type: str, ip: str, port: int, miner_id: str, pool: str, worker: str, password: str):
    """Run a single miner simulator."""
    config = MinerConfig(
        id=miner_id,
        miner_type=MinerType(miner_type),
        ip_address=ip,
        port=port,
        password=password,
        pools=[PoolConfig(url=pool, user=worker, password="x", priority=0)],
    )

    console.print(f"[bold green]Starting miner simulator[/bold green]")
    console.print(f"  Type: {config.miner_type.value}")
    console.print(f"  Address: {ip}:{port}")
    console.print(f"  Pool: {pool}")

    async def run():
        simulator = MinerSimulator(config)

        # Handle shutdown
        loop = asyncio.get_event_loop()
        stop_event = asyncio.Event()

        def signal_handler():
            console.print("\n[yellow]Shutting down...[/yellow]")
            stop_event.set()

        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, signal_handler)

        await simulator.start()

        console.print(f"[green]Miner simulator running. Press Ctrl+C to stop.[/green]")

        # Wait for shutdown
        await stop_event.wait()
        await simulator.stop()

    asyncio.run(run())


@main.command()
@click.option("--count", "-n", default=10, help="Number of miners to simulate")
@click.option("--types", "-t", multiple=True, help="Miner types to include")
@click.option("--base-ip", default="192.168.1", help="Base IP prefix")
@click.option("--start-ip", default=100, help="Starting IP last octet")
@click.option("--pool", default="stratum+tcp://pool.example.com:3333", help="Pool URL")
@click.option("--worker", default="worker", help="Base worker name")
@click.option("--control-port", default=8080, help="Control API port")
@click.option("--state-file", default=None, help="State file for persistence")
def fleet(count: int, types: tuple, base_ip: str, start_ip: int, pool: str, worker: str, control_port: int, state_file: Optional[str]):
    """Run a fleet of miner simulators."""
    miner_types = [MinerType(t) for t in types] if types else None

    console.print(f"[bold green]Starting miner fleet[/bold green]")
    console.print(f"  Count: {count}")
    console.print(f"  IP Range: {base_ip}.{start_ip} - {base_ip}.{start_ip + count - 1}")
    console.print(f"  Control API: http://0.0.0.0:{control_port}")

    async def run():
        settings = SimulatorSettings(control_api_port=control_port)
        orchestrator = MinerOrchestrator(settings)

        # Load state or generate fleet
        if state_file and Path(state_file).exists():
            await orchestrator.load_state(state_file)
        else:
            configs = generate_fleet(
                count=count,
                miner_types=miner_types,
                base_ip=base_ip,
                start_ip=start_ip,
                pool_url=pool,
                pool_user=worker,
            )
            for config in configs:
                await orchestrator.add_miner(config)

        # Handle shutdown
        loop = asyncio.get_event_loop()
        stop_event = asyncio.Event()

        def signal_handler():
            console.print("\n[yellow]Shutting down...[/yellow]")
            stop_event.set()

        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, signal_handler)

        await orchestrator.start()

        # Start control API
        from .api import create_app, run_api
        app = create_app(orchestrator)
        api_task = asyncio.create_task(run_api(app, control_port))

        console.print(f"[green]Fleet running with {len(orchestrator.miners)} miners. Press Ctrl+C to stop.[/green]")

        # Wait for shutdown
        await stop_event.wait()

        # Save state
        if state_file:
            await orchestrator.save_state(state_file)

        api_task.cancel()
        await orchestrator.stop()

    asyncio.run(run())


@main.command()
@click.option("--control-port", default=8080, help="Control API port")
def demo(control_port: int):
    """Run a demo fleet with mixed miner types."""
    console.print(f"[bold green]Starting demo fleet[/bold green]")
    console.print(f"  Control API: http://0.0.0.0:{control_port}")

    async def run():
        settings = SimulatorSettings(control_api_port=control_port)
        orchestrator = MinerOrchestrator(settings)

        await create_demo_fleet(orchestrator, count=10)

        # Handle shutdown
        loop = asyncio.get_event_loop()
        stop_event = asyncio.Event()

        def signal_handler():
            console.print("\n[yellow]Shutting down...[/yellow]")
            stop_event.set()

        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, signal_handler)

        await orchestrator.start()

        # Start control API
        from .api import create_app, run_api
        app = create_app(orchestrator)
        api_task = asyncio.create_task(run_api(app, control_port))

        console.print(f"[green]Demo fleet running. Press Ctrl+C to stop.[/green]")

        # Print summary periodically
        while not stop_event.is_set():
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=10.0)
            except asyncio.TimeoutError:
                summary = orchestrator.get_fleet_summary()
                console.print(
                    f"Fleet: {summary['online']}/{summary['total_miners']} online | "
                    f"{summary['total_hashrate_phs']:.2f} PH/s | "
                    f"{summary['total_power_mw']:.2f} MW"
                )

        api_task.cancel()
        await orchestrator.stop()

    asyncio.run(run())


@main.command()
@click.argument("config_file", type=click.Path(exists=True))
@click.option("--control-port", default=8080, help="Control API port")
def config(config_file: str, control_port: int):
    """Run simulators from a configuration file."""
    data = json.loads(Path(config_file).read_text())

    console.print(f"[bold green]Loading configuration from {config_file}[/bold green]")

    async def run():
        settings = SimulatorSettings(control_api_port=control_port)
        orchestrator = MinerOrchestrator(settings)

        for miner_data in data.get("miners", []):
            config = MinerConfig(
                id=miner_data["id"],
                miner_type=MinerType(miner_data["type"]),
                ip_address=miner_data.get("ip", "0.0.0.0"),
                port=miner_data.get("port", 4028),
                password=miner_data.get("password", "admin"),
                pools=[
                    PoolConfig(**p) for p in miner_data.get("pools", [])
                ],
            )
            await orchestrator.add_miner(config)

        # Handle shutdown
        loop = asyncio.get_event_loop()
        stop_event = asyncio.Event()

        def signal_handler():
            stop_event.set()

        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, signal_handler)

        await orchestrator.start()

        from .api import create_app, run_api
        app = create_app(orchestrator)
        api_task = asyncio.create_task(run_api(app, control_port))

        console.print(f"[green]Running {len(orchestrator.miners)} miners. Press Ctrl+C to stop.[/green]")

        await stop_event.wait()

        api_task.cancel()
        await orchestrator.stop()

    asyncio.run(run())


@main.command("list-types")
def list_types():
    """List available miner types."""
    from .config import MINER_SPECS

    table = Table(title="Available Miner Types")
    table.add_column("Type", style="cyan")
    table.add_column("Model", style="green")
    table.add_column("Manufacturer")
    table.add_column("Hashrate (TH/s)", justify="right")
    table.add_column("Power (W)", justify="right")
    table.add_column("Efficiency (J/TH)", justify="right")

    for miner_type, specs in MINER_SPECS.items():
        efficiency = specs.power_watts / specs.hashrate_th
        table.add_row(
            miner_type.value,
            specs.model,
            specs.manufacturer,
            f"{specs.hashrate_th:.0f}",
            f"{specs.power_watts}",
            f"{efficiency:.1f}",
        )

    console.print(table)


if __name__ == "__main__":
    main()
