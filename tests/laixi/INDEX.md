# Laixi Integration Tests Index

## 📁 Folder Purpose
Test suite for Laixi platform integration. Validates Python-JavaScript bridge, WebSocket communication, and Laixi API interactions.

## 📄 File List

### test_laixi_integration.py
- **Purpose**: Test Laixi automation bridge end-to-end
- **Coverage**: Python-JavaScript communication, script execution
- **Dependencies**: src.laixi.laixi_automation_bridge
- **Requirements**: Laixi platform installed on test device
- **Status**: ACTIVE

### test_laixi_list_api.py
- **Purpose**: Test Laixi device listing API
- **Coverage**: Device discovery, status queries, device mapping
- **Dependencies**: src.laixi API clients
- **Requirements**: Laixi server accessible
- **Status**: ACTIVE

### test_laixi_websocket.py
- **Purpose**: Test Laixi WebSocket real-time communication
- **Coverage**: WebSocket connection, message passing, event handling
- **Dependencies**: src.laixi.websocket modules
- **Requirements**: Laixi WebSocket server running
- **Status**: ACTIVE

## 📝 Testing Guidelines

**Before Adding Laixi Tests:**
1. Verify Laixi platform is installed and configured
2. Mock Laixi server for unit tests when possible
3. Use real Laixi instance for integration tests
4. Document Laixi version compatibility

**Laixi Test Environment Setup:**
```bash
# Start Laixi server (if testing locally)
laixi-server start

# Verify connection
curl http://localhost:7860/api/devices

# Run tests
pytest tests/laixi/
```

**Test Categories:**
- Unit tests: Mocked Laixi responses
- Integration tests: Real Laixi instance, 1-2 devices
- System tests: Full Laixi deployment, multiple devices

## 🔌 Laixi Platform Integration

**Key Capabilities:**
- JavaScript automation script execution
- Real-time device control via WebSocket
- Device discovery and management
- Alternative to pure ADB approach

**When to Use Laixi:**
- Complex UI interactions beyond ADB capabilities
- Real-time monitoring requirements
- JavaScript-based automation preferred
- Hybrid ADB + Laixi workflows

## ⚠️ Known Limitations
- Requires Laixi platform installation
- Additional latency vs pure ADB
- Platform-specific dependencies
- Not all devices may support Laixi

## 📊 Test Coverage Goals
- API integration: 90%
- WebSocket communication: 85%
- Error handling: 80%
- Device compatibility: 70%
