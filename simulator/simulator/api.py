"""Web control API for miner simulator."""

import asyncio
from typing import Optional

from aiohttp import web
import structlog

from .config import MinerConfig, MinerType, PoolConfig, PowerMode
from .orchestrator import MinerOrchestrator
from .dashboard import get_dashboard_html

logger = structlog.get_logger()


def create_app(orchestrator: MinerOrchestrator) -> web.Application:
    """Create the control API application."""
    app = web.Application()
    app["orchestrator"] = orchestrator

    # Add routes
    app.router.add_get("/", handle_index)
    app.router.add_get("/api/health", handle_health)

    # Fleet management
    app.router.add_get("/api/miners", handle_list_miners)
    app.router.add_post("/api/miners", handle_add_miner)
    app.router.add_get("/api/miners/{miner_id}", handle_get_miner)
    app.router.add_delete("/api/miners/{miner_id}", handle_remove_miner)

    # Fleet summary
    app.router.add_get("/api/fleet/summary", handle_fleet_summary)

    # Individual miner control
    app.router.add_post("/api/miners/{miner_id}/power-on", handle_miner_power_on)
    app.router.add_post("/api/miners/{miner_id}/power-off", handle_miner_power_off)
    app.router.add_post("/api/miners/{miner_id}/reboot", handle_miner_reboot)
    app.router.add_post("/api/miners/{miner_id}/power-mode", handle_miner_power_mode)
    app.router.add_post("/api/miners/{miner_id}/curtail", handle_miner_curtail)
    app.router.add_post("/api/miners/{miner_id}/release-curtailment", handle_miner_release)
    app.router.add_get("/api/miners/{miner_id}/metrics", handle_miner_metrics)

    # Bulk operations
    app.router.add_post("/api/fleet/power-on", handle_fleet_power_on)
    app.router.add_post("/api/fleet/power-off", handle_fleet_power_off)
    app.router.add_post("/api/fleet/reboot", handle_fleet_reboot)
    app.router.add_post("/api/fleet/power-mode", handle_fleet_power_mode)
    app.router.add_post("/api/fleet/curtail", handle_fleet_curtail)
    app.router.add_post("/api/fleet/release-curtailment", handle_fleet_release)

    # CORS middleware
    app.middlewares.append(cors_middleware)

    return app


@web.middleware
async def cors_middleware(request: web.Request, handler):
    """CORS middleware for browser access."""
    if request.method == "OPTIONS":
        response = web.Response()
    else:
        response = await handler(request)

    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"

    return response


async def run_api(app: web.Application, port: int):
    """Run the API server."""
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("Control API started", port=port)

    # Keep running
    while True:
        await asyncio.sleep(3600)


# Handlers

async def handle_index(request: web.Request) -> web.Response:
    """Serve the dashboard UI."""
    return web.Response(text=get_dashboard_html(), content_type="text/html")


async def handle_health(request: web.Request) -> web.Response:
    """Health check endpoint."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    return web.json_response({
        "status": "ok",
        "miners": len(orchestrator.miners),
    })


async def handle_list_miners(request: web.Request) -> web.Response:
    """List all miners."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    return web.json_response(orchestrator.list_miners())


async def handle_add_miner(request: web.Request) -> web.Response:
    """Add a new miner."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    try:
        data = await request.json()

        config = MinerConfig(
            id=data["id"],
            miner_type=MinerType(data.get("type", "antminer_s19_pro")),
            ip_address=data.get("ip", "0.0.0.0"),
            port=data.get("port", 4028),
            password=data.get("password", "admin"),
            pools=[
                PoolConfig(**p) for p in data.get("pools", [
                    {"url": "stratum+tcp://pool.example.com:3333", "user": "worker", "password": "x", "priority": 0}
                ])
            ],
        )

        await orchestrator.add_miner(config)
        return web.json_response({"status": "ok", "id": config.id})

    except Exception as e:
        return web.json_response({"status": "error", "message": str(e)}, status=400)


async def handle_get_miner(request: web.Request) -> web.Response:
    """Get miner details."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    return web.json_response(miner.get_status())


async def handle_remove_miner(request: web.Request) -> web.Response:
    """Remove a miner."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    success = await orchestrator.remove_miner(miner_id)
    if success:
        return web.json_response({"status": "ok"})
    else:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)


async def handle_fleet_summary(request: web.Request) -> web.Response:
    """Get fleet summary."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    return web.json_response(orchestrator.get_fleet_summary())


async def handle_miner_power_on(request: web.Request) -> web.Response:
    """Power on a miner."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    success = await miner.power_on()
    return web.json_response({"status": "ok" if success else "error"})


async def handle_miner_power_off(request: web.Request) -> web.Response:
    """Power off a miner."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    success = await miner.power_off()
    return web.json_response({"status": "ok" if success else "error"})


async def handle_miner_reboot(request: web.Request) -> web.Response:
    """Reboot a miner."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    success = await miner.reboot()
    return web.json_response({"status": "ok" if success else "error"})


async def handle_miner_power_mode(request: web.Request) -> web.Response:
    """Set miner power mode."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    data = await request.json()
    mode = data.get("mode", "normal")

    success = await miner.set_power_mode(mode)
    return web.json_response({"status": "ok" if success else "error"})


async def handle_miner_curtail(request: web.Request) -> web.Response:
    """Start miner curtailment."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    data = await request.json()
    target_pct = data.get("target_pct", 50)
    duration = data.get("duration")

    success = await miner.curtail(target_pct, duration)
    return web.json_response({"status": "ok" if success else "error"})


async def handle_miner_release(request: web.Request) -> web.Response:
    """Release miner curtailment."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    success = await miner.release_curtailment()
    return web.json_response({"status": "ok" if success else "error"})


async def handle_miner_metrics(request: web.Request) -> web.Response:
    """Get miner metrics."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]
    miner_id = request.match_info["miner_id"]

    miner = orchestrator.get_miner(miner_id)
    if not miner:
        return web.json_response({"status": "error", "message": "Miner not found"}, status=404)

    metrics = miner.get_metrics()
    if not metrics:
        return web.json_response({"status": "error", "message": "No metrics available"}, status=503)

    # Convert to JSON-serializable format
    return web.json_response({
        "timestamp": metrics.timestamp,
        "hashrate_ths": metrics.hashrate_5s_ths,
        "hashrate_avg_ths": metrics.hashrate_avg_ths,
        "power_watts": metrics.power_watts,
        "efficiency_jth": metrics.power_efficiency,
        "temp_avg": metrics.temp_avg,
        "temp_max": metrics.temp_max,
        "fan_speed_avg": metrics.fan_speed_avg,
        "uptime_seconds": metrics.uptime_seconds,
        "accepted_shares": metrics.accepted_shares,
        "rejected_shares": metrics.rejected_shares,
        "hardware_errors": metrics.hardware_errors,
        "state": metrics.miner_state.value,
        "power_mode": metrics.power_mode.value,
        "boards": [
            {
                "id": b.board_id,
                "hashrate_ths": b.hashrate_ths,
                "temp_pcb": b.temp_pcb,
                "temp_chip": b.temp_chip,
                "chips": b.chips_detected,
                "frequency": b.frequency_mhz,
                "healthy": b.is_healthy,
            }
            for b in metrics.boards
        ],
        "fans": [
            {"id": f.fan_id, "rpm": f.rpm, "healthy": f.is_healthy}
            for f in metrics.fans
        ],
    })


# Bulk operations

async def handle_fleet_power_on(request: web.Request) -> web.Response:
    """Power on fleet."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    try:
        data = await request.json()
        miner_ids = data.get("miner_ids")
    except:
        miner_ids = None

    results = await orchestrator.bulk_power_on(miner_ids)
    return web.json_response(results)


async def handle_fleet_power_off(request: web.Request) -> web.Response:
    """Power off fleet."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    try:
        data = await request.json()
        miner_ids = data.get("miner_ids")
    except:
        miner_ids = None

    results = await orchestrator.bulk_power_off(miner_ids)
    return web.json_response(results)


async def handle_fleet_reboot(request: web.Request) -> web.Response:
    """Reboot fleet."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    try:
        data = await request.json()
        miner_ids = data.get("miner_ids")
    except:
        miner_ids = None

    results = await orchestrator.bulk_reboot(miner_ids)
    return web.json_response(results)


async def handle_fleet_power_mode(request: web.Request) -> web.Response:
    """Set fleet power mode."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    data = await request.json()
    mode = data.get("mode", "normal")
    miner_ids = data.get("miner_ids")

    results = await orchestrator.bulk_set_power_mode(mode, miner_ids)
    return web.json_response(results)


async def handle_fleet_curtail(request: web.Request) -> web.Response:
    """Curtail fleet."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    data = await request.json()
    target_pct = data.get("target_pct", 50)
    duration = data.get("duration")
    miner_ids = data.get("miner_ids")

    results = await orchestrator.bulk_curtail(target_pct, duration, miner_ids)
    return web.json_response(results)


async def handle_fleet_release(request: web.Request) -> web.Response:
    """Release fleet curtailment."""
    orchestrator: MinerOrchestrator = request.app["orchestrator"]

    try:
        data = await request.json()
        miner_ids = data.get("miner_ids")
    except:
        miner_ids = None

    results = await orchestrator.bulk_release_curtailment(miner_ids)
    return web.json_response(results)
