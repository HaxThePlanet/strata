"""Web dashboard for miner simulator control."""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Miner Simulator Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/alpinejs@3.x.x/dist/cdn.min.js" defer></script>
    <style>
        [x-cloak] { display: none !important; }
        .status-hashing { background-color: #22c55e; }
        .status-booting { background-color: #eab308; }
        .status-offline { background-color: #6b7280; }
        .status-error { background-color: #ef4444; }
    </style>
</head>
<body class="bg-gray-900 text-gray-100 min-h-screen" x-data="dashboard()" x-init="init()">
    <div class="container mx-auto px-4 py-8">
        <!-- Header -->
        <div class="flex justify-between items-center mb-8">
            <h1 class="text-3xl font-bold">Miner Simulator Dashboard</h1>
            <div class="flex gap-4">
                <span class="text-sm text-gray-400" x-text="'Last update: ' + lastUpdate"></span>
                <button @click="refresh()" class="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
                    Refresh
                </button>
            </div>
        </div>

        <!-- Fleet Summary -->
        <div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
            <div class="bg-gray-800 rounded-lg p-6">
                <div class="text-gray-400 text-sm mb-1">Total Miners</div>
                <div class="text-3xl font-bold" x-text="summary.total_miners || 0"></div>
                <div class="text-sm text-green-400" x-text="(summary.online || 0) + ' online'"></div>
            </div>
            <div class="bg-gray-800 rounded-lg p-6">
                <div class="text-gray-400 text-sm mb-1">Total Hashrate</div>
                <div class="text-3xl font-bold" x-text="(summary.total_hashrate_phs || 0).toFixed(2) + ' PH/s'"></div>
                <div class="text-sm text-gray-400" x-text="(summary.total_hashrate_ths || 0).toFixed(0) + ' TH/s'"></div>
            </div>
            <div class="bg-gray-800 rounded-lg p-6">
                <div class="text-gray-400 text-sm mb-1">Total Power</div>
                <div class="text-3xl font-bold" x-text="(summary.total_power_mw || 0).toFixed(2) + ' MW'"></div>
                <div class="text-sm text-gray-400" x-text="((summary.total_power_watts || 0) / 1000).toFixed(0) + ' kW'"></div>
            </div>
            <div class="bg-gray-800 rounded-lg p-6">
                <div class="text-gray-400 text-sm mb-1">Efficiency</div>
                <div class="text-3xl font-bold" x-text="(summary.efficiency_jth || 0).toFixed(1) + ' J/TH'"></div>
            </div>
        </div>

        <!-- Bulk Controls -->
        <div class="bg-gray-800 rounded-lg p-6 mb-8">
            <h2 class="text-xl font-semibold mb-4">Fleet Controls</h2>
            <div class="flex flex-wrap gap-4">
                <button @click="fleetAction('power-on')"
                        class="px-4 py-2 bg-green-600 hover:bg-green-700 rounded">
                    Power On All
                </button>
                <button @click="fleetAction('power-off')"
                        class="px-4 py-2 bg-red-600 hover:bg-red-700 rounded">
                    Power Off All
                </button>
                <button @click="fleetAction('reboot')"
                        class="px-4 py-2 bg-yellow-600 hover:bg-yellow-700 rounded">
                    Reboot All
                </button>
                <div class="flex items-center gap-2">
                    <select x-model="selectedMode" class="bg-gray-700 rounded px-3 py-2">
                        <option value="low">Low Power</option>
                        <option value="normal">Normal</option>
                        <option value="high">High Power</option>
                    </select>
                    <button @click="setFleetPowerMode()"
                            class="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded">
                        Set Mode
                    </button>
                </div>
                <div class="flex items-center gap-2">
                    <input type="number" x-model="curtailPct" min="0" max="100"
                           class="bg-gray-700 rounded px-3 py-2 w-20" placeholder="%">
                    <button @click="curtailFleet()"
                            class="px-4 py-2 bg-orange-600 hover:bg-orange-700 rounded">
                        Curtail
                    </button>
                    <button @click="releaseCurtailment()"
                            class="px-4 py-2 bg-gray-600 hover:bg-gray-700 rounded">
                        Release
                    </button>
                </div>
            </div>
        </div>

        <!-- Miners Table -->
        <div class="bg-gray-800 rounded-lg overflow-hidden">
            <div class="px-6 py-4 border-b border-gray-700 flex justify-between items-center">
                <h2 class="text-xl font-semibold">Miners</h2>
                <input type="text" x-model="searchQuery" placeholder="Search..."
                       class="bg-gray-700 rounded px-3 py-2 text-sm">
            </div>
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead class="bg-gray-700">
                        <tr>
                            <th class="px-4 py-3 text-left text-sm font-medium">ID</th>
                            <th class="px-4 py-3 text-left text-sm font-medium">Type</th>
                            <th class="px-4 py-3 text-left text-sm font-medium">Status</th>
                            <th class="px-4 py-3 text-left text-sm font-medium">Power Mode</th>
                            <th class="px-4 py-3 text-right text-sm font-medium">Hashrate</th>
                            <th class="px-4 py-3 text-right text-sm font-medium">Power</th>
                            <th class="px-4 py-3 text-right text-sm font-medium">Temp</th>
                            <th class="px-4 py-3 text-center text-sm font-medium">Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        <template x-for="miner in filteredMiners" :key="miner.id">
                            <tr class="border-b border-gray-700 hover:bg-gray-750">
                                <td class="px-4 py-3 text-sm font-mono" x-text="miner.id"></td>
                                <td class="px-4 py-3 text-sm" x-text="miner.model"></td>
                                <td class="px-4 py-3">
                                    <span class="px-2 py-1 rounded text-xs font-medium"
                                          :class="'status-' + miner.state"
                                          x-text="miner.state"></span>
                                </td>
                                <td class="px-4 py-3 text-sm" x-text="miner.power_mode"></td>
                                <td class="px-4 py-3 text-sm text-right"
                                    x-text="miner.hashrate_ths.toFixed(1) + ' TH/s'"></td>
                                <td class="px-4 py-3 text-sm text-right"
                                    x-text="miner.power_watts.toFixed(0) + ' W'"></td>
                                <td class="px-4 py-3 text-sm text-right"
                                    x-text="miner.temp_avg.toFixed(1) + ' °C'"></td>
                                <td class="px-4 py-3 text-center">
                                    <div class="flex gap-1 justify-center">
                                        <button @click="minerAction(miner.id, 'power-on')"
                                                class="p-1 hover:bg-gray-700 rounded" title="Power On">
                                            <svg class="w-4 h-4 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                                            </svg>
                                        </button>
                                        <button @click="minerAction(miner.id, 'power-off')"
                                                class="p-1 hover:bg-gray-700 rounded" title="Power Off">
                                            <svg class="w-4 h-4 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"/>
                                            </svg>
                                        </button>
                                        <button @click="minerAction(miner.id, 'reboot')"
                                                class="p-1 hover:bg-gray-700 rounded" title="Reboot">
                                            <svg class="w-4 h-4 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                                            </svg>
                                        </button>
                                        <button @click="showMinerDetails(miner.id)"
                                                class="p-1 hover:bg-gray-700 rounded" title="Details">
                                            <svg class="w-4 h-4 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                                            </svg>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        </template>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Miner Details Modal -->
        <div x-show="showModal" x-cloak
             class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-6 max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto"
                 @click.outside="showModal = false">
                <div class="flex justify-between items-center mb-4">
                    <h3 class="text-xl font-semibold" x-text="'Miner: ' + (selectedMiner?.id || '')"></h3>
                    <button @click="showModal = false" class="text-gray-400 hover:text-white">
                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                        </svg>
                    </button>
                </div>
                <template x-if="minerMetrics">
                    <div class="space-y-4">
                        <!-- Summary -->
                        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <div class="bg-gray-700 rounded p-3">
                                <div class="text-xs text-gray-400">Hashrate</div>
                                <div class="text-lg font-bold" x-text="minerMetrics.hashrate_ths.toFixed(1) + ' TH/s'"></div>
                            </div>
                            <div class="bg-gray-700 rounded p-3">
                                <div class="text-xs text-gray-400">Power</div>
                                <div class="text-lg font-bold" x-text="minerMetrics.power_watts.toFixed(0) + ' W'"></div>
                            </div>
                            <div class="bg-gray-700 rounded p-3">
                                <div class="text-xs text-gray-400">Efficiency</div>
                                <div class="text-lg font-bold" x-text="minerMetrics.efficiency_jth.toFixed(1) + ' J/TH'"></div>
                            </div>
                            <div class="bg-gray-700 rounded p-3">
                                <div class="text-xs text-gray-400">Uptime</div>
                                <div class="text-lg font-bold" x-text="formatUptime(minerMetrics.uptime_seconds)"></div>
                            </div>
                        </div>

                        <!-- Boards -->
                        <div class="bg-gray-700 rounded p-4">
                            <h4 class="font-medium mb-3">Hashboards</h4>
                            <div class="space-y-2">
                                <template x-for="board in minerMetrics.boards" :key="board.id">
                                    <div class="flex items-center justify-between bg-gray-600 rounded p-2">
                                        <span class="text-sm" x-text="'Board ' + board.id"></span>
                                        <span class="text-sm" x-text="board.hashrate_ths.toFixed(1) + ' TH/s'"></span>
                                        <span class="text-sm" x-text="board.temp_chip.toFixed(0) + ' °C'"></span>
                                        <span class="text-sm" x-text="board.frequency + ' MHz'"></span>
                                        <span class="text-xs px-2 py-1 rounded"
                                              :class="board.healthy ? 'bg-green-600' : 'bg-red-600'"
                                              x-text="board.healthy ? 'OK' : 'ERR'"></span>
                                    </div>
                                </template>
                            </div>
                        </div>

                        <!-- Fans -->
                        <div class="bg-gray-700 rounded p-4">
                            <h4 class="font-medium mb-3">Fans</h4>
                            <div class="flex gap-4">
                                <template x-for="fan in minerMetrics.fans" :key="fan.id">
                                    <div class="bg-gray-600 rounded p-2 flex-1">
                                        <div class="text-xs text-gray-400" x-text="'Fan ' + fan.id"></div>
                                        <div class="text-lg font-bold" x-text="fan.rpm + ' RPM'"></div>
                                    </div>
                                </template>
                            </div>
                        </div>

                        <!-- Shares -->
                        <div class="bg-gray-700 rounded p-4">
                            <h4 class="font-medium mb-3">Work Statistics</h4>
                            <div class="grid grid-cols-3 gap-4">
                                <div>
                                    <div class="text-xs text-gray-400">Accepted</div>
                                    <div class="text-lg text-green-400" x-text="minerMetrics.accepted_shares"></div>
                                </div>
                                <div>
                                    <div class="text-xs text-gray-400">Rejected</div>
                                    <div class="text-lg text-red-400" x-text="minerMetrics.rejected_shares"></div>
                                </div>
                                <div>
                                    <div class="text-xs text-gray-400">HW Errors</div>
                                    <div class="text-lg text-yellow-400" x-text="minerMetrics.hardware_errors"></div>
                                </div>
                            </div>
                        </div>
                    </div>
                </template>
            </div>
        </div>
    </div>

    <script>
        function dashboard() {
            return {
                miners: [],
                summary: {},
                searchQuery: '',
                selectedMode: 'normal',
                curtailPct: 50,
                lastUpdate: '',
                showModal: false,
                selectedMiner: null,
                minerMetrics: null,
                refreshInterval: null,

                async init() {
                    await this.refresh();
                    this.refreshInterval = setInterval(() => this.refresh(), 5000);
                },

                get filteredMiners() {
                    if (!this.searchQuery) return this.miners;
                    const q = this.searchQuery.toLowerCase();
                    return this.miners.filter(m =>
                        m.id.toLowerCase().includes(q) ||
                        m.model.toLowerCase().includes(q) ||
                        m.type.toLowerCase().includes(q)
                    );
                },

                async refresh() {
                    try {
                        const [minersRes, summaryRes] = await Promise.all([
                            fetch('/api/miners'),
                            fetch('/api/fleet/summary')
                        ]);
                        this.miners = await minersRes.json();
                        this.summary = await summaryRes.json();
                        this.lastUpdate = new Date().toLocaleTimeString();
                    } catch (e) {
                        console.error('Refresh failed:', e);
                    }
                },

                async fleetAction(action) {
                    await fetch(`/api/fleet/${action}`, { method: 'POST' });
                    await this.refresh();
                },

                async setFleetPowerMode() {
                    await fetch('/api/fleet/power-mode', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ mode: this.selectedMode })
                    });
                    await this.refresh();
                },

                async curtailFleet() {
                    await fetch('/api/fleet/curtail', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ target_pct: parseInt(this.curtailPct) })
                    });
                    await this.refresh();
                },

                async releaseCurtailment() {
                    await fetch('/api/fleet/release-curtailment', { method: 'POST' });
                    await this.refresh();
                },

                async minerAction(minerId, action) {
                    await fetch(`/api/miners/${minerId}/${action}`, { method: 'POST' });
                    await this.refresh();
                },

                async showMinerDetails(minerId) {
                    this.selectedMiner = this.miners.find(m => m.id === minerId);
                    try {
                        const res = await fetch(`/api/miners/${minerId}/metrics`);
                        this.minerMetrics = await res.json();
                    } catch (e) {
                        console.error('Failed to load metrics:', e);
                    }
                    this.showModal = true;
                },

                formatUptime(seconds) {
                    const hours = Math.floor(seconds / 3600);
                    const minutes = Math.floor((seconds % 3600) / 60);
                    return `${hours}h ${minutes}m`;
                }
            };
        }
    </script>
</body>
</html>
"""


def get_dashboard_html() -> str:
    """Return the dashboard HTML."""
    return DASHBOARD_HTML
