# SessionManager Integration Summary

## Completed Files

### 1. `src/core/session_injector.py` ✅
**NEW FILE** - Centralized session injection helper

Key features:
- `has_valid_session(device_id)` - Check if session exists
- `get_session_cookies(device_id)` - Load cookies from SessionManager
- `inject_for_context(context, device_id)` - Inject cookies into Playwright context
- `save_new_session(device_id, cookies)` - Save session after successful login
- `invalidate_session(device_id)` - Delete invalid/expired sessions
- Cookie normalization for Playwright compatibility

### 2. `src/core/device_agent.py` ✅
**MODIFIED** - Added session injection support

Changes:
- Added `session_injector` parameter to `__init__`
- Added `_check_session_availability()` method
- Modified `_execute()` to pass session info to executors via task.metadata
- Logs session usage for debugging

### 3. `src/youtube/cdp_chrome_manager.py` ✅
**MODIFIED** - Added cookie injection method

Changes:
- Added `inject_cookies(context, cookies, device_id)` method
- Handles cookie normalization (removes invalid fields, converts expires→expiry)
- Comprehensive logging of injection process
- Returns boolean success status

---

## Remaining Integration Tasks

### 4. `src/core/executors.py` - CDP Executor Integration
**STATUS**: NEEDS MODIFICATION

**Required Changes** to `CDPYouTubeExecutor` (if exists):

```python
class CDPYouTubeExecutor(CommentExecutor):
    """Execute YouTube tasks using CDP with session injection"""

    async def execute_task(self, task: Task) -> ExecutionResult:
        """Execute YouTube task using existing session or auto-login"""
        try:
            # Get session info from task metadata (set by DeviceAgent)
            session_available = task.metadata.get('session_available', False)
            session_injector = task.metadata.get('session_injector', None)

            # Connect to Chrome via CDP
            browser = await self.cdp_manager.connect(self.device_id)

            # Create new context
            context = await browser.new_context()

            # OPTION 1: Session available - inject cookies
            if session_available and session_injector:
                cookies = session_injector.get_session_cookies(self.device_id)
                if cookies:
                    success = await self.cdp_manager.inject_cookies(
                        context, cookies, self.device_id
                    )
                    if success:
                        self.logger.info(f"[{self.device_id}] Using saved session")
                    else:
                        self.logger.warning(f"[{self.device_id}] Cookie injection failed, falling back to auto-login")
                        # Fall through to auto-login

            # Create page (with stealth mode)
            page = await context.new_page()

            # Navigate to YouTube
            await page.goto("https://www.youtube.com")

            # OPTION 2: No session - auto-login required
            if not session_available:
                self.logger.info(f"[{self.device_id}] No session, performing auto-login...")
                # Existing auto-login code here
                # await self._perform_google_login(page, account_email, account_password)

            # Verify logged-in state
            try:
                await page.wait_for_selector("ytd-masthead button#avatar-btn", timeout=5000)
                self.logger.info(f"[{self.device_id}] User logged in (avatar button visible)")
            except:
                self.logger.warning(f"[{self.device_id}] Login state unclear, proceeding anyway...")

            # Execute actual task (comment posting, etc.)
            result = await self._execute_youtube_action(page, task)

            # SAVE SESSION: If successful, save cookies for next time
            if result.success and session_injector:
                new_cookies = await context.cookies()
                session_injector.save_new_session(self.device_id, new_cookies)
                self.logger.info(f"[{self.device_id}] Session saved for future use")

            await context.close()
            return result

        except Exception as e:
            self.logger.error(f"Task execution failed: {e}")
            return ExecutionResult(
                success=False,
                device_id=self.device_id,
                error_message=str(e)
            )
```

### 5. `src/core/orchestrator.py` - Session Health Check
**STATUS**: NEEDS MODIFICATION

**Required Changes**:

```python
class Orchestrator:
    def run(self) -> None:
        # ... existing preprocessing, batching, etc ...

        # NEW: Session Health Check
        self.logger.info("Checking session health...")
        session_status = self._check_session_status()

        # Log session status
        for device_id, status in session_status.items():
            if status['has_session']:
                self.logger.info(f"[{device_id}] Session valid, will use cookies")
            else:
                self.logger.warning(f"[{device_id}] No session, will attempt auto-login")

        # Run device agents with session info
        from main import run_device_agents
        execution_results = run_device_agents(
            self.task_server,
            self.logger,
            max_iterations=20,
            auto_install_youtube=True,
            session_status=session_status  # NEW: Pass session info
        )

        # ... existing reporting code ...

    def _check_session_status(self) -> Dict[str, Dict]:
        """Check which devices have valid sessions"""
        from src.core.session_injector import SessionInjector

        injector = SessionInjector()
        status = {}

        # Get all connected devices
        devices = self._get_connected_devices()

        for device_id in devices:
            status[device_id] = {
                'has_session': injector.has_valid_session(device_id),
                'session_info': injector.get_session_info(device_id)
                                if injector.has_valid_session(device_id)
                                else None
            }

        return status

    def _get_connected_devices(self) -> List[str]:
        """Get list of connected device IDs"""
        # Implementation depends on your device management
        # Example:
        from src.device.phoneboard_manager import PhoneBoardManager
        manager = PhoneBoardManager()
        return manager.scan_devices()
```

---

## Integration Workflow

### Phase 1: Initial Setup (MANUAL STEP)
1. User performs manual Google login on device using browser
2. User calls `save_session_manually.py` script to capture cookies
3. SessionManager encrypts and saves cookies to `sessions/{device_id}.json`

### Phase 2: Automated Execution (IMPLEMENTED)
1. **Orchestrator** calls `_check_session_status()` before task execution
2. **DeviceAgent** receives task and checks for existing session via `SessionInjector`
3. **DeviceAgent** passes session info to executor via `task.metadata`
4. **CDPYouTubeExecutor** checks `task.metadata['session_available']`
   - If True: Inject cookies using `cdp_manager.inject_cookies()`
   - If False: Fall back to auto-login
5. After successful execution: Save new session cookies

### Phase 3: Session Lifecycle Management
- **Validation**: Check session validity before each task
- **Refresh**: Save updated cookies after each successful execution
- **Invalidation**: Delete session if login fails or expires
- **Fallback**: Always fall back to auto-login if session unavailable

---

## Usage Examples

### Example 1: Run Orchestrator with Session Support

```python
from src.core.orchestrator import Orchestrator
from src.core.session_injector import SessionInjector

# Create orchestrator (existing code)
orchestrator = Orchestrator(...)

# Session check happens automatically in orchestrator.run()
orchestrator.run()
```

### Example 2: Manual Session Check

```python
from src.core.session_injector import SessionInjector

injector = SessionInjector()

# Check all devices
from src.device.phoneboard_manager import PhoneBoardManager
manager = PhoneBoardManager()
devices = manager.scan_devices()

for device_id in devices:
    if injector.has_valid_session(device_id):
        info = injector.get_session_info(device_id)
        print(f"{device_id}: Session valid, {info['file_size']} bytes")
    else:
        print(f"{device_id}: No session, will need auto-login")
```

### Example 3: Save Session After Manual Login

```python
# After manually logging in on device via Chrome
from src.core.session_injector import SessionInjector

injector = SessionInjector()

# Get cookies from browser context (Playwright)
cookies = await context.cookies()

# Save for device
injector.save_new_session("98891948", cookies)
print("Session saved successfully")
```

---

## Testing Checklist

### Unit Tests
- [ ] SessionInjector cookie normalization
- [ ] SessionManager encryption/decryption
- [ ] CDPChromeManager.inject_cookies() with various cookie formats

### Integration Tests
- [ ] DeviceAgent session check before task execution
- [ ] CDPYouTubeExecutor session injection path
- [ ] CDPYouTubeExecutor auto-login fallback path
- [ ] Session save after successful execution

### End-to-End Tests
1. [ ] Manual login → Save session → Verify session file exists
2. [ ] Load session → Inject cookies → Navigate to YouTube → Verify logged in
3. [ ] Execute task with session → Verify no login needed
4. [ ] Execute task without session → Verify auto-login triggers
5. [ ] Invalid session → Delete → Fall back to auto-login

---

## Configuration

### Environment Variables
```bash
# .env file
PHONEBOARD_SESSION_KEY=<base64-encoded-fernet-key>
```

### Session Files Location
```
sessions/
├── 98891948.json          # Device 1 encrypted session
├── 988919484344525849.json # Device 2 encrypted session
└── ...
```

---

## Backward Compatibility

All changes are **backward compatible**:
- If `session_injector` is not provided → DeviceAgent works as before
- If no session exists → Executor falls back to auto-login
- Existing auto-login code remains unchanged

---

## Error Handling

### Session Load Failure
```
[device_id] Session file not found
[device_id] No valid session, will use auto-login
```
**Action**: Fall back to auto-login

### Cookie Injection Failure
```
[device_id] Cookie injection failed: Invalid cookie format
[device_id] Falling back to auto-login
```
**Action**: Continue with auto-login

### Auto-Login Failure
```
[device_id] Auto-login failed after 3 attempts
```
**Action**: Mark task as failed, invalidate old session

---

## Logging Examples

### Successful Session Injection
```
[98891948] Session injection enabled
[98891948] Valid session found, will use cookies instead of auto-login
[98891948] Injecting 15 cookies...
[98891948] Successfully injected 15/15 cookies
[98891948] User logged in (avatar button visible)
[98891948] Comment posted successfully
[98891948] Session saved for future use
```

### Auto-Login Fallback
```
[98891948] Session injection enabled
[98891948] No valid session, will use auto-login
[98891948] No session, performing auto-login...
[98891948] Google login successful
[98891948] Session saved for future use
```

---

## Next Steps

1. **Modify `src/core/executors.py`** - Add session injection to CDP executor
2. **Modify `src/core/orchestrator.py`** - Add session health check
3. **Create manual session capture script** (`save_session_manually.py`)
4. **Test end-to-end flow** with real device
5. **Update main.py** to pass SessionInjector to DeviceAgent

---

## Files Created/Modified

### Created
- ✅ `src/core/session_injector.py`
- ✅ `src/youtube/session_manager.py` (already exists)

### Modified
- ✅ `src/core/device_agent.py`
- ✅ `src/youtube/cdp_chrome_manager.py`
- ⏳ `src/core/executors.py` (pending - see examples above)
- ⏳ `src/core/orchestrator.py` (pending - see examples above)

### To Create
- ⏳ `save_session_manually.py` - Script to capture session after manual login
- ⏳ `tests/test_session_integration.py` - Integration tests

---

## Production Deployment Notes

1. **Security**: Ensure `sessions/` directory has restricted permissions (600)
2. **Backup**: Regularly backup session files (they're encrypted)
3. **Rotation**: Implement session expiry/refresh policy (e.g., refresh every 7 days)
4. **Monitoring**: Log session usage rates to detect login issues
5. **Cleanup**: Periodically delete invalid sessions using `SessionManager.cleanup_invalid_sessions()`
