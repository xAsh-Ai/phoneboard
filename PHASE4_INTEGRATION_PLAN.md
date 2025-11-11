# Phase 4: YouTube Automation Integration - Implementation Plan

**Date**: 2025-11-04
**Status**: PLANNING
**Objective**: Integrate Phase 3 task execution pipeline with real YouTube automation using DeviceAgent and ADBYouTubeExecutor

---

## 🎯 Goals

Replace Phase 3's simulated execution (`time.sleep()` + 90% success rate) with real YouTube automation that:
- ✅ Uses actual Android devices via ADB
- ✅ Leverages existing `DeviceAgent` and `ADBYouTubeExecutor` classes
- ✅ Supports multi-device parallel execution
- ✅ Implements device assignment and task routing
- ✅ Handles YouTube-specific errors (rate limiting, login failures, UI changes)
- ✅ Maintains Phase 3's real-time progress monitoring and event-driven updates

---

## 🏗️ Architecture Design

### Current State (Phase 3)

**Flow**: GUI → Controller → Simulated Execution → Progress Updates → Completion Report

```python
# gui/controllers.py:_execute_single_task() - Phase 3 Implementation
def _execute_single_task(self, task: Dict) -> bool:
    # Simulate YouTube interaction
    time.sleep(3-5 seconds)
    return random_success_90%
```

### Target State (Phase 4)

**Flow**: GUI → Controller → Device Selection → DeviceAgent → ADBYouTubeExecutor → Real YouTube → Progress Updates

```
┌─────────────────────────────────────────────────────────────┐
│                        GUI Layer                             │
│  (tasks_panel.py → controllers.py)                           │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Task Execution Controller                       │
│  - _execute_single_task() → Device Assignment                │
│  - Task → Device mapping                                     │
│  - Real-time progress tracking                               │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   Device Manager                             │
│  - Available device pool (up to 16 devices)                  │
│  - Device status tracking (busy/idle/error)                  │
│  - Round-robin or priority-based assignment                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    DeviceAgent                               │
│  (src/core/device_agent.py)                                  │
│  - _execute(task, account) → TaskMode routing                │
│  - Retry logic with exponential backoff                      │
│  - Network policy enforcement                                │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│               ADBYouTubeExecutor                             │
│  (src/core/executors.py)                                     │
│  - post_comment(video_id, comment) → ExecResult              │
│  - reply_all(video_id, reply) → ExecResult                   │
│  - reply_target(video_id, matcher, reply) → ExecResult       │
│  - Dynamic UI element detection (UI Automator XML dumps)     │
│  - Multi-selector fallback chains                            │
└─────────────────────────────────────────────────────────────┘
```

---

## 📋 Implementation Tasks

### Task 1: Create Device Manager (NEW)

**File**: `gui/device_manager.py` (NEW FILE)

**Purpose**: Manage available Android devices and assign tasks to idle devices

**Key Features**:
```python
class DeviceManager:
    def __init__(self):
        self.devices: Dict[str, DeviceInfo] = {}  # device_id → status
        self.available_queue: Queue[str] = Queue()  # Idle devices

    def scan_devices(self) -> List[str]:
        """Scan connected Android devices using adb"""
        # Run: adb devices
        # Return: List of device serial numbers

    def assign_device(self) -> Optional[str]:
        """Get next available device for task execution"""
        # Round-robin or priority-based assignment

    def release_device(self, device_id: str):
        """Mark device as available after task completion"""

    def get_device_status(self, device_id: str) -> DeviceStatus:
        """Get current status: IDLE | BUSY | ERROR | OFFLINE"""

class DeviceInfo:
    device_id: str
    status: DeviceStatus  # IDLE, BUSY, ERROR, OFFLINE
    current_task_id: Optional[int]
    last_used: float  # Timestamp
    error_count: int
```

**Integration Points**:
- Called by `GUIController.__init__()` to scan devices at startup
- Used by `_execute_single_task()` to get available device
- Tracks device status for progress monitoring

---

### Task 2: Modify GUIController for Real Execution

**File**: `gui/controllers.py` (MODIFY EXISTING)

**Changes to `_execute_single_task()` method**:

```python
def _execute_single_task(self, task: Dict) -> bool:
    """
    Execute a single YouTube task using real device automation

    Phase 4 Implementation:
    - Assign task to available device
    - Create DeviceAgent instance
    - Execute via ADBYouTubeExecutor
    - Handle errors and retry logic
    """
    try:
        # 1. Assign device
        device_id = self.device_manager.assign_device()
        if not device_id:
            self.app_logger.log_warning("No available devices - task queued")
            time.sleep(1)  # Wait for device
            return False

        self.app_logger.log_info(f"Assigned device: {device_id}")

        # 2. Convert GUI task dict to DeviceAgent Task format
        from src.core.task_models import Task, TaskMode

        video_id = task.get('videoId')  # Extracted in Phase 2
        comment = task.get('comment', '')
        reply_mode = task.get('replyMode', 'comment')
        account_id = task.get('accountId', 'default')

        # Map replyMode string to TaskMode enum
        mode_map = {
            'comment': TaskMode.COMMENT,
            'reply_all': TaskMode.REPLY_ALL,
            'reply_target': TaskMode.REPLY_TARGETED
        }
        task_mode = mode_map.get(reply_mode, TaskMode.COMMENT)

        agent_task = Task(
            task_id=task.get('id'),
            video_id=video_id,
            mode=task_mode,
            account_id=account_id,
            payload={'comment': comment, 'reply': comment}
        )

        # 3. Create DeviceAgent for this device
        device_agent = self._get_or_create_device_agent(device_id)

        # 4. Execute task
        exec_result = device_agent._execute(agent_task)

        # 5. Release device
        self.device_manager.release_device(device_id)

        # 6. Return success status
        return exec_result.success

    except Exception as e:
        self.app_logger.log_error(f"작업 실행 실패: {e}")
        if device_id:
            self.device_manager.release_device(device_id)
        return False


def _get_or_create_device_agent(self, device_id: str) -> DeviceAgent:
    """
    Get existing DeviceAgent or create new one for device

    Caches DeviceAgent instances to avoid repeated initialization
    """
    if not hasattr(self, '_device_agents'):
        self._device_agents: Dict[str, DeviceAgent] = {}

    if device_id not in self._device_agents:
        from src.core.device_agent import DeviceAgent
        from src.core.executors import ADBYouTubeExecutor
        from src.adapters.app_logger import AppLogger

        # Create executor instances
        commenter = ADBYouTubeExecutor(device_id)
        reply_all = ADBYouTubeExecutor(device_id)
        reply_target = ADBYouTubeExecutor(device_id)

        # Create DeviceAgent
        agent = DeviceAgent(
            device_id=device_id,
            api=None,  # GUI mode - no task queue API
            logger=self.app_logger,
            commenter=commenter,
            reply_all=reply_all,
            reply_target=reply_target,
            retry=None,  # Use default retry policy
            net=None,  # Use default network policy
            classifier=None,  # Use default result classifier
            account_assigner=None  # No account pool for now
        )

        self._device_agents[device_id] = agent

    return self._device_agents[device_id]
```

**New Imports Required**:
```python
# At top of gui/controllers.py
from src.core.device_agent import DeviceAgent
from src.core.task_models import Task, TaskMode
from src.core.executors import ADBYouTubeExecutor
from gui.device_manager import DeviceManager  # New file
```

**New Instance Variable in `__init__()`**:
```python
def __init__(self, main_window):
    # ... existing code ...

    # 🆕 Phase 4: Device Management
    self.device_manager = DeviceManager()
    self.device_manager.scan_devices()  # Initial device scan
    self._device_agents: Dict[str, DeviceAgent] = {}
```

---

### Task 3: Error Handling for YouTube-Specific Failures

**YouTube Error Types**:

1. **Rate Limiting**: YouTube blocks excessive requests
   - **Detection**: HTTP 429, "Too many requests" errors
   - **Handling**: Exponential backoff, device rotation

2. **Login Failures**: Account credentials invalid/expired
   - **Detection**: Login page shown, authentication error
   - **Handling**: Skip task, mark account as invalid, notify user

3. **UI Changes**: YouTube app updated with new UI elements
   - **Detection**: Element not found errors from UI Automator
   - **Handling**: Fallback selector chains, log for manual review

4. **Network Errors**: Connection timeout, no internet
   - **Detection**: ADB command timeout, DNS resolution failure
   - **Handling**: Retry with backoff, check device connectivity

5. **Device Errors**: ADB connection lost, device crashed
   - **Detection**: ADB command fails, device offline
   - **Handling**: Mark device as ERROR, attempt reconnection

**Implementation in `_execute_single_task()`**:

```python
def _execute_single_task(self, task: Dict) -> bool:
    try:
        # ... device assignment and execution ...

        exec_result = device_agent._execute(agent_task)

        # Enhanced error handling
        if not exec_result.success:
            error_type = self._classify_error(exec_result)

            if error_type == 'RATE_LIMIT':
                self.app_logger.log_warning(f"Rate limit detected - device {device_id} cooling down")
                self.device_manager.mark_device_cooldown(device_id, duration=300)  # 5 min

            elif error_type == 'LOGIN_FAILURE':
                self.app_logger.log_error(f"Login failure - account {account_id} may be invalid")
                # TODO: Phase 5 - Mark account as invalid in account pool

            elif error_type == 'UI_CHANGED':
                self.app_logger.log_error("UI element not found - YouTube app may have updated")
                # Screenshot for debugging
                self._capture_debug_screenshot(device_id, task.get('id'))

            elif error_type == 'NETWORK_ERROR':
                self.app_logger.log_warning("Network error - retrying with different device")
                # Task will be retried by execution_worker loop

            elif error_type == 'DEVICE_ERROR':
                self.app_logger.log_error(f"Device {device_id} error - marking offline")
                self.device_manager.mark_device_offline(device_id)

        return exec_result.success

    except Exception as e:
        self.app_logger.log_error(f"Unexpected error: {e}")
        return False


def _classify_error(self, exec_result) -> str:
    """Classify error type from ExecResult for targeted handling"""
    # Analyze exec_result to determine error category
    # Return: 'RATE_LIMIT' | 'LOGIN_FAILURE' | 'UI_CHANGED' | 'NETWORK_ERROR' | 'DEVICE_ERROR'
    pass


def _capture_debug_screenshot(self, device_id: str, task_id: int):
    """Capture screenshot for debugging UI element detection failures"""
    import subprocess
    timestamp = int(time.time())
    filename = f"screenshots/debug/task_{task_id}_device_{device_id}_{timestamp}.png"
    subprocess.run([
        "adb", "-s", device_id, "shell", "screencap", "-p", f"/sdcard/debug_{timestamp}.png"
    ])
    subprocess.run([
        "adb", "-s", device_id, "pull", f"/sdcard/debug_{timestamp}.png", filename
    ])
    self.app_logger.log_info(f"Debug screenshot saved: {filename}")
```

---

### Task 4: Multi-Device Parallel Execution

**Challenge**: Current Phase 3 implementation executes tasks sequentially. Phase 4 should support parallel execution across multiple devices.

**Approach**: Keep Phase 3's single-threaded execution worker, but assign different devices to different tasks. Parallelization happens naturally because multiple devices can work simultaneously.

**No code changes needed** for basic parallelization:
- `_execution_worker()` loop assigns tasks to available devices
- `device_manager.assign_device()` handles round-robin distribution
- Each device's `DeviceAgent` operates independently

**Optional Enhancement** (Phase 5):
- True multi-threading with one worker thread per device
- Requires thread-safe device assignment and progress tracking
- More complex but enables higher throughput

---

### Task 5: Testing Strategy

**Unit Tests** (`test_phase4_unit.py`):
```python
def test_device_manager_initialization():
    """Test DeviceManager scans devices correctly"""
    manager = DeviceManager()
    devices = manager.scan_devices()
    assert len(devices) > 0, "Should find connected devices"

def test_device_assignment_round_robin():
    """Test devices assigned in round-robin order"""
    manager = DeviceManager()
    manager.devices = {'dev1': ..., 'dev2': ..., 'dev3': ...}

    d1 = manager.assign_device()
    d2 = manager.assign_device()
    d3 = manager.assign_device()
    d4 = manager.assign_device()  # Should wrap around

    assert d1 != d2 != d3
    assert d4 == d1  # Round-robin wrap

def test_device_release():
    """Test device returned to available pool"""
    manager = DeviceManager()
    device_id = manager.assign_device()
    assert manager.get_device_status(device_id) == DeviceStatus.BUSY

    manager.release_device(device_id)
    assert manager.get_device_status(device_id) == DeviceStatus.IDLE
```

**Integration Tests** (`test_phase4_integration.py`):
```python
def test_single_task_execution_real_device():
    """Test executing one YouTube task on real device"""
    controller = GUIController(main_window)

    # Load sample task
    load_result = controller.load_task_file("01_input/sample_tasks.csv")
    tasks = load_result['tasks']

    # Execute first task only
    task = tasks[0]
    success = controller._execute_single_task(task)

    assert success, "Task should execute successfully"
    assert task['status'] in ['success', 'failed']

def test_multi_task_execution_real_devices():
    """Test executing multiple tasks across multiple devices"""
    controller = GUIController(main_window)

    # Verify multiple devices available
    assert len(controller.device_manager.devices) >= 2

    # Load and execute tasks
    load_result = controller.load_task_file("01_input/sample_tasks.csv")
    tasks = load_result['tasks']

    controller.start_task_execution(tasks)

    # Wait for completion
    while controller.execution_state['is_running']:
        time.sleep(1)

    # Verify results
    completed = controller.execution_state['completed']
    failed = controller.execution_state['failed']

    assert completed + failed == len(tasks)
    assert completed > 0, "At least some tasks should succeed"

def test_error_handling_invalid_video():
    """Test error handling for invalid video URL"""
    controller = GUIController(main_window)

    invalid_task = {
        'id': 999,
        'videoUrl': 'https://youtu.be/INVALID_ID',
        'videoId': 'INVALID_ID',
        'comment': 'Test comment',
        'replyMode': 'comment',
        'accountId': 'test_account'
    }

    success = controller._execute_single_task(invalid_task)
    assert not success, "Invalid video should fail gracefully"
```

**Manual Testing Guide** (`PHASE4_MANUAL_TEST_GUIDE.md`):
1. Connect 2-3 real Android devices
2. Run GUI: `python run_gui.py`
3. Load sample tasks file
4. Click "유효성 검증"
5. Click "▶ 실행 시작"
6. Verify:
   - Progress bar updates
   - Multiple devices executing simultaneously
   - Task table shows real-time status
   - Completion report shows accurate results
7. Test pause/resume with real devices
8. Test error scenarios:
   - Disconnect one device mid-execution
   - Use invalid video URL
   - Test with expired account credentials

---

## 📊 Success Criteria

Phase 4 will be considered complete when:

- ✅ Real YouTube tasks execute on connected Android devices
- ✅ Multiple devices work in parallel (verified with 2+ devices)
- ✅ Device assignment and task routing works correctly
- ✅ Error handling gracefully manages device failures, UI changes, and network issues
- ✅ Real-time progress monitoring shows actual execution status
- ✅ All Phase 3 integration tests still pass (backward compatibility)
- ✅ New Phase 4 integration tests pass with real devices
- ✅ Manual testing guide completed successfully

---

## 🚧 Known Limitations

1. **No Account Pool Integration** (Phase 5):
   - Currently uses `task.accountId` string
   - Phase 5 will integrate with Google Account Pool for real login credentials

2. **Single-Threaded Execution**:
   - Tasks execute sequentially even with multiple devices
   - Parallelization happens naturally via device availability
   - True multi-threading deferred to Phase 5

3. **No VPN Profile Management** (Phase 5):
   - NekoBox VPN profiles not assigned per device
   - Phase 5 will add VPN rotation for account safety

4. **Basic Error Classification**:
   - Error types inferred from ExecResult
   - Phase 5 will add structured error codes from executors

---

## 📝 Implementation Order

1. **Week 1**:
   - Create `DeviceManager` class
   - Modify `GUIController._execute_single_task()`
   - Test with single device

2. **Week 2**:
   - Add error classification and handling
   - Test with multiple devices
   - Create debug screenshot capture

3. **Week 3**:
   - Write unit tests for `DeviceManager`
   - Write integration tests with real devices
   - Create manual testing guide

4. **Week 4**:
   - Bug fixes and refinements
   - Documentation updates
   - Phase 4 completion report

---

## 🎓 Lessons from Phase 3

**What Worked Well**:
- Background threading kept GUI responsive
- Event bus pattern enabled clean separation of concerns
- Simulated execution allowed testing without real devices

**Apply to Phase 4**:
- Keep background threading approach
- Maintain event-driven progress updates
- Add device-specific progress tracking
- Preserve pause/resume functionality

**Avoid**:
- Don't block main thread with ADB commands (already using background thread)
- Don't create too many DeviceAgent instances (cache them)
- Don't ignore device errors (handle gracefully)

---

**Ready to Start Implementation**: YES ✅
**Next Step**: Create `gui/device_manager.py` and test device scanning

---

**Contributors**: Claude (AI Assistant)
**Status**: Architecture design complete, ready for implementation
**Phase 3 Completion**: 100% (5/5 tests passing)
**Phase 4 Target**: Real YouTube automation with multi-device support
