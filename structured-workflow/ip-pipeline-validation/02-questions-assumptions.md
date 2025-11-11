# QUESTION_DETERMINE Phase: Questions & Assumptions

**Phase**: QUESTION_DETERMINE  
**Date**: 2025-10-31  
**Workflow**: IP Pipeline Validation Feature

---

## 1. Questions Identified

### Q1: Health Check Implementation Details
**Question**: What timeout and retry count should be used for SOCKS5 health checks?

**Answer/Decision**: 
- Timeout: 3 seconds per device
- Retry count: 2 retries with 1s delay between attempts
- Total max time per device: 3s + 1s + 3s + 1s + 3s = 11s (worst case)
- Parallel execution required to meet < 2s target for 16 devices

**Rationale**: 
- 3s timeout balances between catching slow proxies and not blocking pipeline
- 2 retries handle transient network issues without excessive delay
- ThreadPoolExecutor with 16 workers ensures parallel execution

### Q2: Error Logging Location
**Question**: Where should validation errors be logged?

**Answer/Decision**: 
- Primary log: `logs/ip_validation.log` (rotating file handler, 10MB max, 5 backups)
- GUI display: Tooltip on error badge shows last error message
- Console output: ERROR level to stderr for immediate visibility

**Rationale**:
- Separate validation log file makes troubleshooting easier
- Rotating handler prevents disk space issues
- GUI tooltip provides user-friendly error visibility

### Q3: GUI Badge Styling
**Question**: How should validation status badges be displayed in device panel?

**Answer/Decision**:
- Success (✓): Green text `#00AA00`
- Warning (⚠️): Orange text `#FF8800` (partial failure, retry available)
- Failure (✗): Red text `#CC0000`
- Badge placement: Inline after proxy IP:PORT display
- Tooltip: Shows detailed error message on hover

**Rationale**:
- Color coding + icon provides instant visual feedback
- Inline placement keeps TreeView compact
- Tooltip avoids cluttering main display

### Q4: Backward Compatibility
**Question**: How to handle existing `proxy_assignments.json` without validation fields?

**Answer/Decision**:
- Use `.get()` with defaults in `ProfileTracker.get_profile()`
- Default values: `validation_status="unknown"`, `health_check_passed=None`, `validation_error=None`
- Migration script: Optional `migrate_proxy_assignments.py` to re-validate existing entries

**Rationale**:
- Graceful degradation prevents breaking existing deployments
- Unknown status clearly distinguishes legacy vs new entries
- Migration script allows re-validation when needed

---

## 2. Assumptions

### A1: SOCKS5 Health Check Protocol
**Assumption**: Health check will use simple TCP connection test to proxy server, not full SOCKS5 handshake

**Impact**: Lower overhead, faster checks, but less comprehensive validation

**Alternative**: Full SOCKS5 handshake with echo server test would be more thorough but slower

**Decision**: Start with TCP connection, upgrade to full handshake if issues arise

### A2: OneDrive File Lock Handling
**Assumption**: Max 3 retry attempts with exponential backoff (0.1s, 0.2s, 0.4s) is sufficient

**Impact**: Total max retry time = 0.7s, acceptable for 2s target

**Alternative**: Longer retry with more attempts would be more robust but slower

**Decision**: Start with 3 retries, monitor failure rate in production

### A3: UTF-8-sig BOM Handling
**Assumption**: Only UTF-8 with BOM needs special handling, other encodings not supported

**Impact**: Excel-exported CSV files will work correctly, but non-UTF-8 files will fail

**Alternative**: Support multiple encodings (UTF-8, UTF-16, EUC-KR) with auto-detection

**Decision**: UTF-8-sig only for initial implementation, extend if users report issues

### A4: Comment Line Detection
**Assumption**: Lines starting with `#` or containing only `ip` and `port` keywords are treated as headers/comments

**Impact**: Simple regex-based detection, may miss edge cases

**Alternative**: More sophisticated parsing with configurable comment patterns

**Decision**: Simple detection first, enhance based on user feedback

### A5: Parallel Health Check Safety
**Assumption**: Running 16 concurrent SOCKS5 connections is safe and won't trigger rate limiting

**Impact**: Achieves < 2s performance target, but may stress network infrastructure

**Alternative**: Batch processing with smaller concurrency (e.g., 5 at a time)

**Decision**: Start with 16 concurrent, implement rate limiting if issues occur

### A6: Proxy Reuse Across Devices
**Assumption**: Single proxy can be assigned to multiple devices simultaneously (no 1:1 constraint)

**Impact**: Allows flexible proxy pool management, matches existing behavior

**Alternative**: Enforce 1:1 mapping to prevent proxy overload

**Decision**: Allow reuse to maintain backward compatibility

---

## 3. Clarifications

### C1: Source of Truth
**Clarified**: `ip.txt` is the single source of truth for proxy list
- Any changes to proxies must be made in `ip.txt` and reloaded
- `proxy_assignments.json` tracks deployment state, not proxy list

### C2: Validation Failure Behavior
**Clarified**: Failed validation means proxy is NOT added to pool
- Invalid format → Not added, error logged
- Failed health check → Not added, error logged
- GUI displays only successfully validated proxies

### C3: Performance Target
**Clarified**: < 2 seconds is average case, not worst case
- Target: 90% of validation runs complete in < 2s
- Acceptable: Worst case (all retries) up to 5s
- Parallel execution is REQUIRED to meet target

### C4: GUI Update Timing
**Clarified**: GUI updates after validation completes, not during
- Loading indicator shows "Validating proxies..." during check
- TreeView updates only after all devices validated
- Prevents UI flicker and partial states

---

## 4. Risk Mitigation

### R1: Health Check Network Failures
**Risk**: Network issues cause all health checks to fail
**Mitigation**: 
- Implement circuit breaker pattern (skip health checks after 5 consecutive failures)
- Fallback to format-only validation if health checks consistently fail
- Log network errors separately from proxy errors

### R2: OneDrive Sync Conflicts
**Risk**: OneDrive sync creates conflicted copies of `ip.txt`
**Mitigation**:
- Check for `*conflicted copy*` pattern in filename during load
- Warn user if conflicted copy detected
- Prefer original file over conflicted copy

### R3: Performance Regression
**Risk**: Adding validation slows down existing workflows
**Mitigation**:
- Make health checks optional via config flag `enable_health_checks: true`
- Measure and log validation duration
- Alert if validation takes > 3s on average

### R4: GUI Clutter
**Risk**: Validation badges make device panel too crowded
**Mitigation**:
- Use compact icons (single character: ✓/⚠️/✗)
- Make badge display configurable in settings
- Default to showing only errors/warnings (hide success badges)

---

## 5. Configuration Decisions

### Health Check Configuration
```python
HEALTH_CHECK_CONFIG = {
    "enabled": True,
    "timeout_seconds": 3,
    "retry_count": 2,
    "retry_delay_seconds": 1,
    "parallel_workers": 16,
    "circuit_breaker_threshold": 5
}
```

### IP Loader Configuration
```python
IP_LOADER_CONFIG = {
    "encoding": "utf-8-sig",
    "retry_attempts": 3,
    "retry_base_delay": 0.1,  # Exponential: 0.1, 0.2, 0.4
    "comment_patterns": ["^#", "^\\s*ip\\s+port"],
    "allow_blank_lines": True
}
```

### GUI Badge Configuration
```python
GUI_BADGE_CONFIG = {
    "show_success_badges": False,  # Only show errors/warnings
    "success_color": "#00AA00",
    "warning_color": "#FF8800",
    "error_color": "#CC0000",
    "tooltip_max_length": 200
}
```

---

## Summary

- **Total Questions**: 4 (all answered)
- **Total Assumptions**: 6 (documented with alternatives)
- **Total Clarifications**: 4 (requirements finalized)
- **Total Risks**: 4 (mitigation strategies defined)

**Readiness for Implementation**: ✅ Ready to proceed to WRITE_OR_REFACTOR phase
