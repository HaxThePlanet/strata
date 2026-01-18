"""Tests for miner simulator."""

import asyncio
import json
import socket

import pytest

from simulator.config import MinerConfig, MinerType, PowerMode, MinerState, PoolConfig
from simulator.miner import MinerSimulator
from simulator.power.state_machine import PowerStateMachine
from simulator.power.controller import PowerController
from simulator.metrics.generator import MetricsGenerator, MinerMetrics
from simulator.orchestrator import MinerOrchestrator, generate_fleet
from simulator.config import MINER_SPECS


class TestPowerStateMachine:
    """Test power state machine."""

    @pytest.fixture
    def specs(self):
        return MINER_SPECS[MinerType.ANTMINER_S19_PRO]

    @pytest.fixture
    def state_machine(self, specs):
        return PowerStateMachine(specs, boot_time=1, upfreq_time=2)

    @pytest.mark.asyncio
    async def test_initial_state(self, state_machine):
        """Test initial state is OFF."""
        assert state_machine.state.mode == PowerMode.NORMAL
        assert state_machine.state.current_power_watts == 0

    @pytest.mark.asyncio
    async def test_power_on(self, state_machine):
        """Test power on sequence."""
        # Start from OFF
        state_machine.state.mode = PowerMode.OFF
        state_machine.state.miner_state = MinerState.OFFLINE

        result = await state_machine.power_on()
        assert result is True
        assert state_machine.state.mode == PowerMode.STANDBY
        assert state_machine.state.miner_state == MinerState.BOOTING

    @pytest.mark.asyncio
    async def test_power_off(self, state_machine):
        """Test power off."""
        state_machine.state.mode = PowerMode.NORMAL
        state_machine.state.miner_state = MinerState.HASHING

        result = await state_machine.power_off()
        assert result is True
        assert state_machine.state.mode == PowerMode.OFF
        assert state_machine.state.miner_state == MinerState.OFFLINE

    @pytest.mark.asyncio
    async def test_set_power_mode(self, state_machine):
        """Test power mode changes."""
        state_machine.state.mode = PowerMode.NORMAL

        result = await state_machine.set_power_mode(PowerMode.LOW)
        assert result is True
        assert state_machine.state.mode == PowerMode.LOW

    @pytest.mark.asyncio
    async def test_curtailment(self, state_machine):
        """Test curtailment."""
        state_machine.state.mode = PowerMode.NORMAL

        result = await state_machine.start_curtailment(50.0, duration_seconds=60)
        assert result is True
        assert state_machine.state.mode == PowerMode.CURTAILED
        assert state_machine.state.curtailment_active is True
        assert state_machine.state.curtailment_target_pct == 50.0


class TestMetricsGenerator:
    """Test metrics generation."""

    @pytest.fixture
    def specs(self):
        return MINER_SPECS[MinerType.ANTMINER_S19_PRO]

    @pytest.fixture
    def generator(self, specs):
        return MetricsGenerator(specs, ambient_temp=25.0)

    @pytest.fixture
    def power_state(self):
        from simulator.power.state_machine import PowerState
        state = PowerState()
        state.mode = PowerMode.NORMAL
        state.miner_state = MinerState.HASHING
        state.current_hashrate_pct = 100.0
        state.current_power_watts = 3250.0
        state.uptime_seconds = 3600
        return state

    def test_generate_metrics(self, generator, power_state):
        """Test metrics generation."""
        metrics = generator.generate(power_state, elapsed=1.0)

        assert isinstance(metrics, MinerMetrics)
        assert metrics.hashrate_1s_ths > 0
        assert metrics.power_watts > 0
        assert len(metrics.boards) == 3  # S19 Pro has 3 boards
        assert len(metrics.fans) == 4    # S19 Pro has 4 fans

    def test_metrics_variance(self, generator, power_state):
        """Test that metrics have variance."""
        samples = [generator.generate(power_state, elapsed=1.0).hashrate_1s_ths for _ in range(10)]

        # Should have some variance
        assert len(set(samples)) > 1

    def test_offline_metrics(self, generator):
        """Test metrics when miner is offline."""
        from simulator.power.state_machine import PowerState
        state = PowerState()
        state.mode = PowerMode.OFF
        state.miner_state = MinerState.OFFLINE
        state.current_hashrate_pct = 0
        state.current_power_watts = 0

        metrics = generator.generate(state, elapsed=1.0)

        assert metrics.hashrate_1s_ths == 0
        assert metrics.power_watts == 0


class TestMinerSimulator:
    """Test full miner simulator."""

    @pytest.fixture
    def config(self):
        return MinerConfig(
            id="test-miner",
            miner_type=MinerType.ANTMINER_S19_PRO,
            ip_address="127.0.0.1",
            port=14028,  # Use different port for testing
            pools=[PoolConfig(url="stratum+tcp://test.pool:3333", user="test", password="x", priority=0)],
        )

    @pytest.mark.asyncio
    async def test_simulator_lifecycle(self, config):
        """Test simulator start/stop."""
        simulator = MinerSimulator(config)

        await simulator.start()
        assert simulator._running is True

        # Wait for metrics
        await asyncio.sleep(1.5)
        metrics = simulator.get_metrics()
        assert metrics is not None
        assert metrics.hashrate_1s_ths > 0

        await simulator.stop()
        assert simulator._running is False

    @pytest.mark.asyncio
    async def test_cgminer_api(self, config):
        """Test CGMiner API protocol."""
        simulator = MinerSimulator(config)
        await simulator.start()

        # Wait for startup
        await asyncio.sleep(1.5)

        try:
            # Connect and send summary command
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect(("127.0.0.1", config.port))
            sock.send(json.dumps({"command": "summary"}).encode())

            response = sock.recv(65535)
            sock.close()

            data = json.loads(response.decode().rstrip('\x00'))
            assert "SUMMARY" in data
            assert data["SUMMARY"][0]["MHS av"] > 0

        finally:
            await simulator.stop()

    @pytest.mark.asyncio
    async def test_power_control(self, config):
        """Test power control through simulator."""
        simulator = MinerSimulator(config)
        await simulator.start()

        # Wait for startup
        await asyncio.sleep(1.5)

        # Test power off
        await simulator.power_off()
        assert simulator.state == MinerState.OFFLINE

        # Test power on
        await simulator.power_on()
        assert simulator.state == MinerState.BOOTING

        await simulator.stop()


class TestOrchestrator:
    """Test miner orchestrator."""

    @pytest.mark.asyncio
    async def test_add_remove_miner(self):
        """Test adding and removing miners."""
        orchestrator = MinerOrchestrator()

        config = MinerConfig(
            id="test-001",
            miner_type=MinerType.ANTMINER_S19_PRO,
            port=14100,
        )

        await orchestrator.add_miner(config)
        assert "test-001" in orchestrator.miners

        await orchestrator.remove_miner("test-001")
        assert "test-001" not in orchestrator.miners

    @pytest.mark.asyncio
    async def test_fleet_generation(self):
        """Test fleet generation."""
        configs = generate_fleet(
            count=5,
            miner_types=[MinerType.ANTMINER_S19_PRO],
            base_ip="10.0.0",
            start_ip=10,
        )

        assert len(configs) == 5
        assert configs[0].ip_address == "10.0.0.10"
        assert configs[4].ip_address == "10.0.0.14"

    @pytest.mark.asyncio
    async def test_bulk_operations(self):
        """Test bulk power operations."""
        orchestrator = MinerOrchestrator()

        # Add some miners (use high ports to avoid conflicts)
        for i in range(3):
            config = MinerConfig(
                id=f"test-{i:03d}",
                miner_type=MinerType.ANTMINER_S19_PRO,
                port=14200 + i,
            )
            await orchestrator.add_miner(config)

        await orchestrator.start()
        await asyncio.sleep(1)

        # Bulk power off
        results = await orchestrator.bulk_power_off()
        assert all(r["success"] for r in results.values())

        await orchestrator.stop()

    @pytest.mark.asyncio
    async def test_fleet_summary(self):
        """Test fleet summary calculation."""
        orchestrator = MinerOrchestrator()

        # Add some miners
        for i in range(2):
            config = MinerConfig(
                id=f"test-{i:03d}",
                miner_type=MinerType.ANTMINER_S19_PRO,
                port=14300 + i,
            )
            await orchestrator.add_miner(config)

        await orchestrator.start()
        await asyncio.sleep(1.5)

        summary = orchestrator.get_fleet_summary()
        assert summary["total_miners"] == 2
        assert summary["total_hashrate_ths"] > 0

        await orchestrator.stop()


class TestProtocols:
    """Test different protocol implementations."""

    @pytest.mark.asyncio
    async def test_whatsminer_btminer(self):
        """Test BTMiner protocol (Whatsminer)."""
        config = MinerConfig(
            id="whatsminer-001",
            miner_type=MinerType.WHATSMINER_M50,
            ip_address="127.0.0.1",
            port=14400,
            password="admin",
        )

        simulator = MinerSimulator(config)
        await simulator.start()
        await asyncio.sleep(1.5)

        try:
            # Connect and send summary command
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect(("127.0.0.1", config.port))
            sock.send(json.dumps({"cmd": "summary"}).encode() + b'\n')

            response = sock.recv(65535)
            sock.close()

            data = json.loads(response.decode().strip())
            assert "SUMMARY" in data

        finally:
            await simulator.stop()

    @pytest.mark.asyncio
    async def test_whatsminer_get_token(self):
        """Test BTMiner token authentication."""
        config = MinerConfig(
            id="whatsminer-002",
            miner_type=MinerType.WHATSMINER_M50,
            ip_address="127.0.0.1",
            port=14401,
            password="admin",
        )

        simulator = MinerSimulator(config)
        await simulator.start()
        await asyncio.sleep(1.5)

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect(("127.0.0.1", config.port))
            sock.send(json.dumps({"cmd": "get_token"}).encode() + b'\n')

            response = sock.recv(65535)
            sock.close()

            data = json.loads(response.decode().strip())
            assert "Msg" in data
            # Token should have time, salt, newsalt
            msg = data["Msg"]
            assert "time" in msg
            assert "salt" in msg
            assert "newsalt" in msg

        finally:
            await simulator.stop()

    @pytest.mark.asyncio
    async def test_avalon_protocol(self):
        """Test Avalon protocol."""
        config = MinerConfig(
            id="avalon-001",
            miner_type=MinerType.AVALON_A1466,
            ip_address="127.0.0.1",
            port=14500,
        )

        simulator = MinerSimulator(config)
        await simulator.start()
        await asyncio.sleep(1.5)

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect(("127.0.0.1", config.port))
            sock.send(json.dumps({"command": "estats"}).encode())

            response = sock.recv(65535)
            sock.close()

            data = json.loads(response.decode().rstrip('\x00'))
            assert "ESTATS" in data

        finally:
            await simulator.stop()
