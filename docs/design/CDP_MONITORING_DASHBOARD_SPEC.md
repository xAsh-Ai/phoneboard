# CDP Monitoring Dashboard Specification

## Overview

Real-time monitoring dashboard for CDP (Chrome DevTools Protocol) automation across 16 Samsung Galaxy devices. Provides at-a-glance health status, alerts, and debugging tools.

**Design Philosophy**: Minimal but essential. Show what operators need to know, hide what they don't.

---

## Dashboard Layout

### Screen Layout (1920x1080)

```
┌─────────────────────────────────────────────────────────────────────┐
│ PhoneBoard CDP Monitor                               🟢 16/16 Online │
├─────────────────────────────────────────────────────────────────────┤
│ System Metrics (Top Bar)                                            │
│ ┌────────────┬────────────┬────────────┬────────────┬────────────┐ │
│ │ Success    │ Bot Detect │ Avg Speed  │ Active     │ Errors     │ │
│ │ 96.2%      │ 0.0%       │ 12.3s      │ 14/16      │ 3 (1h)     │ │
│ │ 🟢         │ 🟢         │ 🟢         │ 🟡         │ 🟡         │ │
│ └────────────┴────────────┴────────────┴────────────┴────────────┘ │
├─────────────────────────────────────────────────────────────────────┤
│ Device Grid (4x4 = 16 devices)                                      │
│ ┌──────────┬──────────┬──────────┬──────────┐                      │
│ │ Device 1 │ Device 2 │ Device 3 │ Device 4 │                      │
│ │ 🟢 98.5% │ 🟢 97.2% │ 🟡 89.1% │ 🟢 99.0% │                      │
│ │ ...4950  │ ...5849  │ ...3039  │ ...????  │                      │
│ └──────────┴──────────┴──────────┴──────────┘                      │
│ ┌──────────┬──────────┬──────────┬──────────┐                      │
│ │ Device 5 │ Device 6 │ Device 7 │ Device 8 │                      │
│ │ 🟢 96.8% │ 🔴 72.3% │ 🟢 95.4% │ 🟢 98.1% │                      │
│ └──────────┴──────────┴──────────┴──────────┘                      │
│ ... (Rows 3-4)                                                      │
├─────────────────────────────────────────────────────────────────────┤
│ Detail Panel (Bottom) - Click device to expand                     │
│ Selected: Device 6 (...?????) - 🔴 ATTENTION NEEDED                │
│ ┌─────────────────────────────────────────────────────────────────┐ │
│ │ CDP Status: ❌ Disconnected (3 drops in 1h)                     │ │
│ │ Chrome PID: 12345 → 12789 (crashed & restarted)                │ │
│ │ Port: 9227                                                      │ │
│ │ Last Action: 45 seconds ago (timeout)                          │ │
│ │ Errors: Session drop x3, Chrome crash x1                       │ │
│ │                                                                 │ │
│ │ [Reconnect CDP] [Restart Chrome] [View Screenshot] [Export Log]│ │
│ └─────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Component Specifications

### 1. System Metrics Bar

**Purpose**: At-a-glance system health

**Metrics**:

| Metric | Formula | Thresholds |
|--------|---------|------------|
| **Success Rate** | Successful actions / Total actions (1h window) | 🟢 ≥95%, 🟡 90-95%, 🔴 <90% |
| **Bot Detection Rate** | Bot blocks / Total logins (1h window) | 🟢 0%, 🟡 <1%, 🔴 ≥1% |
| **Avg Login Speed** | Avg time from start to verified (1h window) | 🟢 <15s, 🟡 15-30s, 🔴 >30s |
| **Active Sessions** | Devices with active CDP connection | 🟢 ≥14/16, 🟡 12-13/16, 🔴 <12/16 |
| **Error Count** | Total errors in last hour | 🟢 <5, 🟡 5-10, 🔴 >10 |

**Update Frequency**: Every 2 seconds (WebSocket push)

**Color Coding**:
- 🟢 Green: Healthy, no action needed
- 🟡 Yellow: Warning, monitor closely
- 🔴 Red: Critical, immediate action required

---

### 2. Device Status Cards (16 Cards)

**Card Layout (180x120px each)**:

```
┌────────────────┐
│ Device 3       │  ← Device index + last 4 of serial
│ 🟡 89.1%       │  ← Status icon + success rate
│ ...3039        │  ← Device ID last 4 digits
│ Port: 9224     │  ← Assigned CDP port
│ PID: 12345     │  ← Chrome process ID
│ 2s ago         │  ← Last successful action timestamp
│ [View Details] │  ← Click to expand
└────────────────┘
```

**Status Icon Logic**:
```python
def get_device_status_icon(device: Device) -> str:
    # Disconnected = highest priority
    if not device.cdp_connected:
        return "🔴"

    # Chrome crashed
    if device.chrome_crashed:
        return "🔴"

    # Low success rate
    if device.success_rate_1h < 0.90:
        return "🔴"

    # Warning conditions
    if device.success_rate_1h < 0.95:
        return "🟡"

    if device.session_drops_1h > 2:
        return "🟡"

    # All good
    return "🟢"
```

**Card Click Behavior**:
- Single click → Expand detail panel at bottom
- Double click → Open device-specific debug view (new tab)

**Refresh Rate**: Every 2 seconds

---

### 3. Device Detail Panel

**Triggered by**: Clicking a device card

**Content**:

```
Selected: Device 6 (...?????) - 🔴 ATTENTION NEEDED
├─ CDP Status: ❌ Disconnected (3 drops in 1h)
├─ Chrome Process:
│  ├─ PID: 12345 → 12789 (crashed & restarted at 14:23:45)
│  └─ Version: 120.0.6099.144 (frozen)
├─ Port Forwarding: ✅ Active (tcp:9227 → chrome_devtools_remote_12789)
├─ Last Successful Action: 45 seconds ago
├─ Current Action: page.click("text=로그인") - TIMEOUT
├─ Recent Errors (Last 1 hour):
│  ├─ 14:23:40 - CDP session drop (recovered)
│  ├─ 14:23:45 - Chrome crash (recovered)
│  ├─ 14:25:12 - CDP session drop (recovered)
│  └─ 14:26:30 - CDP session drop (recovery in progress...)
├─ Performance (Last 1 hour):
│  ├─ Success Rate: 72.3% (47/65 actions)
│  ├─ Avg Action Time: 3.2s
│  └─ Timeouts: 8
└─ Quick Actions:
   [Reconnect CDP] [Restart Chrome] [View Screenshot] [Export Debug Log]
```

**Quick Action Buttons**:

| Button | Action | Confirmation |
|--------|--------|--------------|
| Reconnect CDP | Close + reconnect Playwright session | No |
| Restart Chrome | Kill Chrome, restart, reconnect CDP | Yes ("This will interrupt current task") |
| View Screenshot | Capture + display current screen | No |
| Export Debug Log | Download last 100 CDP commands + errors | No |

---

### 4. Real-Time Alerts (Toast Notifications)

**Alert Types**:

| Priority | Icon | Title | Trigger Condition | Auto-Dismiss |
|----------|------|-------|-------------------|--------------|
| 🔴 Critical | ❌ | CDP Session Drop | Session disconnected | No (manual) |
| 🔴 Critical | 💥 | Chrome Crashed | Chrome process killed | No (manual) |
| 🟡 Warning | ⚠️ | High Error Rate | >5 errors in 5 minutes | 30 seconds |
| 🟡 Warning | 🐌 | Slow Performance | Action time >30s | 20 seconds |
| 🟢 Info | ✅ | Device Recovered | Auto-recovery successful | 10 seconds |

**Alert Layout**:

```
┌─────────────────────────────────────────────┐
│ 🔴 CDP Session Drop                        │
│ Device 6 (...?????) - Port 9227             │
│ Session dropped at 14:26:30                 │
│ Auto-recovery in progress...                │
│ [View Details] [Dismiss]                    │
└─────────────────────────────────────────────┘
```

**Alert Position**: Top-right corner, stack vertically

**Max Simultaneous**: 5 alerts (oldest auto-dismissed)

---

## Data Model

### Device State Schema

```json
{
  "device_id": "988919484344525849",
  "device_index": 1,
  "cdp_connection": {
    "status": "connected",  // connected, disconnected, reconnecting
    "port": 9222,
    "socket": "chrome_devtools_remote_12345",
    "websocket_url": "ws://localhost:9222/devtools/...",
    "connected_at": "2025-01-06T14:00:00Z",
    "session_drops_1h": 0,
    "last_health_check": "2025-01-06T14:30:00Z"
  },
  "chrome_process": {
    "pid": 12345,
    "version": "120.0.6099.144",
    "crashed": false,
    "last_crash_at": null,
    "restarts_1h": 0
  },
  "performance": {
    "success_rate_1h": 0.982,  // 98.2%
    "total_actions_1h": 67,
    "successful_actions_1h": 66,
    "failed_actions_1h": 1,
    "avg_action_time_1h": 2.3,  // seconds
    "timeouts_1h": 1
  },
  "current_task": {
    "action": "page.click(\"text=로그인\")",
    "started_at": "2025-01-06T14:29:55Z",
    "status": "executing",  // idle, executing, timeout, error
    "timeout_threshold": 10.0
  },
  "last_action": {
    "action": "page.goto(\"https://www.google.com\")",
    "completed_at": "2025-01-06T14:29:53Z",
    "duration": 1.2,  // seconds
    "success": true
  },
  "errors": [
    {
      "timestamp": "2025-01-06T14:23:40Z",
      "type": "CDP_SESSION_DROP",
      "message": "CDP session timeout after 10s",
      "recovered": true,
      "recovery_time": 8.5  // seconds
    }
  ]
}
```

### System State Schema

```json
{
  "timestamp": "2025-01-06T14:30:00Z",
  "total_devices": 16,
  "online_devices": 15,
  "offline_devices": 1,
  "system_metrics": {
    "success_rate_1h": 0.962,
    "bot_detection_rate_1h": 0.0,
    "avg_login_time_1h": 12.3,
    "total_actions_1h": 1024,
    "total_errors_1h": 3
  },
  "alerts": [
    {
      "id": "alert-12345",
      "priority": "critical",
      "type": "CDP_SESSION_DROP",
      "device_id": "...3039",
      "message": "CDP session dropped",
      "timestamp": "2025-01-06T14:26:30Z",
      "dismissed": false
    }
  ]
}
```

---

## WebSocket Event Schema

**Server → Client (Push Updates)**:

```javascript
// Device state update (every 2s per device)
{
  "event": "device_update",
  "device_id": "988919484344525849",
  "data": {
    "cdp_connected": true,
    "chrome_pid": 12345,
    "success_rate_1h": 0.982,
    "last_action_timestamp": "2025-01-06T14:29:53Z",
    "status_icon": "🟢"
  }
}

// System metrics update (every 2s)
{
  "event": "system_metrics_update",
  "data": {
    "success_rate_1h": 0.962,
    "bot_detection_rate_1h": 0.0,
    "avg_login_time_1h": 12.3,
    "active_sessions": 14,
    "errors_1h": 3
  }
}

// Alert push (real-time when triggered)
{
  "event": "alert",
  "data": {
    "priority": "critical",
    "type": "CDP_SESSION_DROP",
    "device_id": "...3039",
    "message": "CDP session dropped on Device 3",
    "timestamp": "2025-01-06T14:26:30Z"
  }
}

// Recovery notification (real-time)
{
  "event": "device_recovered",
  "device_id": "...3039",
  "message": "Device 3 recovered from CDP session drop",
  "recovery_time": 8.5  // seconds
}
```

**Client → Server (Actions)**:

```javascript
// Request device details
{
  "action": "get_device_details",
  "device_id": "988919484344525849"
}

// Trigger manual reconnect
{
  "action": "reconnect_cdp",
  "device_id": "988919484344525849"
}

// Restart Chrome
{
  "action": "restart_chrome",
  "device_id": "988919484344525849"
}

// Capture screenshot
{
  "action": "capture_screenshot",
  "device_id": "988919484344525849"
}

// Export debug log
{
  "action": "export_debug_log",
  "device_id": "988919484344525849",
  "lines": 100  // Last N lines
}
```

---

## Integration with PhoneBoard Backend

### Backend Components

**1. WebSocket Server** (`src/monitoring/websocket_server.py`)

```python
class CDPMonitoringWebSocketServer:
    """WebSocket server for real-time dashboard updates"""

    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.connected_clients: Set[WebSocket] = set()
        self.device_states: Dict[str, DeviceState] = {}

    async def start(self):
        """Start WebSocket server"""
        async with websockets.serve(self.handler, self.host, self.port):
            logger.info(f"Monitoring WebSocket server started on ws://{self.host}:{self.port}")
            await asyncio.Future()  # Run forever

    async def handler(self, websocket: WebSocket, path: str):
        """Handle client connection"""
        self.connected_clients.add(websocket)
        logger.info(f"Dashboard client connected: {websocket.remote_address}")

        try:
            # Send initial state
            await self.send_initial_state(websocket)

            # Listen for client actions
            async for message in websocket:
                await self.handle_client_action(websocket, message)

        finally:
            self.connected_clients.remove(websocket)
            logger.info(f"Dashboard client disconnected")

    async def send_initial_state(self, websocket: WebSocket):
        """Send current state of all devices"""
        for device_id, state in self.device_states.items():
            await websocket.send(json.dumps({
                "event": "device_update",
                "device_id": device_id,
                "data": state.to_dict()
            }))

    async def broadcast_device_update(self, device_id: str, state: DeviceState):
        """Broadcast device state update to all clients"""
        message = json.dumps({
            "event": "device_update",
            "device_id": device_id,
            "data": state.to_dict()
        })

        # Send to all connected clients
        await asyncio.gather(
            *[client.send(message) for client in self.connected_clients],
            return_exceptions=True
        )

    async def broadcast_alert(self, alert: Alert):
        """Broadcast alert to all clients"""
        message = json.dumps({
            "event": "alert",
            "data": alert.to_dict()
        })

        await asyncio.gather(
            *[client.send(message) for client in self.connected_clients],
            return_exceptions=True
        )
```

**2. State Collector** (`src/monitoring/state_collector.py`)

```python
class DeviceStateCollector:
    """Collect device states and push to WebSocket server"""

    def __init__(self, cdp_manager: CDPChromeManager, ws_server: CDPMonitoringWebSocketServer):
        self.cdp_manager = cdp_manager
        self.ws_server = ws_server

    async def collect_loop(self):
        """Collect device states every 2 seconds"""
        while True:
            for device in active_devices:
                # Collect current state
                state = await self.collect_device_state(device.id)

                # Update state in server
                self.ws_server.device_states[device.id] = state

                # Broadcast to clients
                await self.ws_server.broadcast_device_update(device.id, state)

            await asyncio.sleep(2)

    async def collect_device_state(self, device_id: str) -> DeviceState:
        """Collect comprehensive device state"""
        return DeviceState(
            device_id=device_id,
            cdp_connected=await self.cdp_manager.is_connected(device_id),
            chrome_pid=self.get_chrome_pid(device_id),
            success_rate_1h=self.calculate_success_rate(device_id, window_hours=1),
            last_action_timestamp=self.get_last_action_time(device_id),
            errors=self.get_recent_errors(device_id, window_hours=1)
        )
```

---

## Frontend Implementation

### Technology Stack

**Recommended**: Lightweight, no heavy frameworks

- **HTML5 + CSS3**: Layout and styling
- **Vanilla JavaScript**: Logic and WebSocket handling
- **WebSocket API**: Real-time communication
- **Chart.js** (optional): If adding graphs later

**Why not React/Vue?**:
- Overkill for this use case
- Adds build complexity
- Slower initial load
- We only need simple DOM updates

### File Structure

```
src/monitoring/dashboard/
├── index.html           # Main dashboard page
├── style.css            # Styling
├── dashboard.js         # WebSocket + UI logic
└── components/
    ├── device-card.js   # Device status card component
    ├── metrics-bar.js   # System metrics component
    └── detail-panel.js  # Device detail panel component
```

### Core JavaScript (Simplified)

```javascript
// dashboard.js

class CDPDashboard {
    constructor() {
        this.ws = null;
        this.devices = {};
        this.systemMetrics = {};
        this.alerts = [];
        this.selectedDeviceId = null;
    }

    connect() {
        // Connect to WebSocket server
        this.ws = new WebSocket('ws://localhost:8765');

        this.ws.onopen = () => {
            console.log('Connected to monitoring server');
        };

        this.ws.onmessage = (event) => {
            const message = JSON.parse(event.data);
            this.handleMessage(message);
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };

        this.ws.onclose = () => {
            console.log('Disconnected from monitoring server');
            // Auto-reconnect after 5 seconds
            setTimeout(() => this.connect(), 5000);
        };
    }

    handleMessage(message) {
        switch (message.event) {
            case 'device_update':
                this.updateDevice(message.device_id, message.data);
                break;

            case 'system_metrics_update':
                this.updateSystemMetrics(message.data);
                break;

            case 'alert':
                this.showAlert(message.data);
                break;

            case 'device_recovered':
                this.showRecoveryNotification(message);
                break;
        }
    }

    updateDevice(deviceId, data) {
        // Update device state
        this.devices[deviceId] = data;

        // Update device card UI
        const card = document.getElementById(`device-${deviceId}`);
        card.querySelector('.status-icon').textContent = data.status_icon;
        card.querySelector('.success-rate').textContent =
            `${(data.success_rate_1h * 100).toFixed(1)}%`;
        card.querySelector('.last-action').textContent =
            this.formatTimestamp(data.last_action_timestamp);

        // If this device is selected, update detail panel
        if (this.selectedDeviceId === deviceId) {
            this.updateDetailPanel(deviceId, data);
        }
    }

    updateSystemMetrics(data) {
        this.systemMetrics = data;

        // Update metrics bar UI
        document.getElementById('success-rate').textContent =
            `${(data.success_rate_1h * 100).toFixed(1)}%`;
        document.getElementById('bot-detection').textContent =
            `${(data.bot_detection_rate_1h * 100).toFixed(1)}%`;
        document.getElementById('avg-speed').textContent =
            `${data.avg_login_time_1h.toFixed(1)}s`;
        document.getElementById('active-sessions').textContent =
            `${data.active_sessions}/16`;
        document.getElementById('errors').textContent =
            `${data.errors_1h} (1h)`;
    }

    showAlert(alert) {
        // Create toast notification
        const toast = document.createElement('div');
        toast.className = `alert alert-${alert.priority}`;
        toast.innerHTML = `
            <div class="alert-icon">${this.getAlertIcon(alert.type)}</div>
            <div class="alert-content">
                <div class="alert-title">${alert.type.replace(/_/g, ' ')}</div>
                <div class="alert-message">Device ${alert.device_id.slice(-4)} - ${alert.message}</div>
            </div>
            <button onclick="dashboard.dismissAlert('${alert.id}')">×</button>
        `;

        document.getElementById('alerts-container').appendChild(toast);

        // Auto-dismiss after timeout (if not critical)
        if (alert.priority !== 'critical') {
            setTimeout(() => this.dismissAlert(alert.id), 30000);
        }
    }

    // Quick actions
    reconnectCDP(deviceId) {
        this.ws.send(JSON.stringify({
            action: 'reconnect_cdp',
            device_id: deviceId
        }));
    }

    restartChrome(deviceId) {
        if (confirm('Restart Chrome? This will interrupt the current task.')) {
            this.ws.send(JSON.stringify({
                action: 'restart_chrome',
                device_id: deviceId
            }));
        }
    }

    captureScreenshot(deviceId) {
        this.ws.send(JSON.stringify({
            action: 'capture_screenshot',
            device_id: deviceId
        }));
    }
}

// Initialize dashboard
const dashboard = new CDPDashboard();
dashboard.connect();
```

---

## Deployment

### Running the Dashboard

**Step 1: Start WebSocket Server**
```bash
python -m src.monitoring.websocket_server
# Output: Monitoring WebSocket server started on ws://localhost:8765
```

**Step 2: Start State Collector**
```bash
python -m src.monitoring.state_collector
# Output: State collector started, pushing updates every 2s
```

**Step 3: Open Dashboard**
```bash
# Windows
start src/monitoring/dashboard/index.html

# Or serve via Python HTTP server
python -m http.server 8080 --directory src/monitoring/dashboard
# Then navigate to: http://localhost:8080
```

### Production Setup

**Embed in Orchestrator**:
```python
# src/core/orchestrator.py

class Orchestrator:
    def __init__(self):
        # ... existing initialization

        # Add monitoring
        self.ws_server = CDPMonitoringWebSocketServer()
        self.state_collector = DeviceStateCollector(
            cdp_manager=self.cdp_manager,
            ws_server=self.ws_server
        )

    async def run(self):
        # Start monitoring server
        asyncio.create_task(self.ws_server.start())
        asyncio.create_task(self.state_collector.collect_loop())

        # ... existing orchestration logic
```

---

## Future Enhancements (Post-MVP)

**Phase 2 (Optional)**:
- 📊 Historical graphs (success rate over time)
- 📈 Performance charts (action latency trends)
- 🔍 Advanced filtering (show only failing devices)
- 📱 Mobile-responsive layout
- 🔔 Email/SMS alerts for critical failures
- 📊 Weekly performance reports (auto-generated)

**Phase 3 (Advanced)**:
- 🤖 Anomaly detection (ML-based)
- 🔮 Predictive alerts (session drop prediction)
- 🗂️ Multi-project support (manage different automation campaigns)
- 👥 Multi-user access control
- 📦 Export metrics to Prometheus/Grafana

---

## Conclusion

**Dashboard Status**: ✅ **SPECIFICATION COMPLETE**

**Implementation Effort**: ~2-3 days (basic version)

**Critical Features**:
1. ✅ Real-time device status (2s refresh)
2. ✅ At-a-glance health indicators
3. ✅ Quick action buttons (reconnect, restart, screenshot)
4. ✅ Alert system for critical failures

**Next Steps**:
1. Implement WebSocket server backend
2. Create HTML/CSS/JS frontend
3. Test with PoC device (988919484344525849)
4. Refine based on operator feedback

---

**Document Version**: 1.0
**Last Updated**: 2025-01-06
**Status**: Ready for Implementation