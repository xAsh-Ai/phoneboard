# Archived Files

This directory contains obsolete files that have been replaced by production implementations but are preserved for historical reference and learning purposes.

## 📂 Directory Structure

### debug/ (24 files)
Debug and analysis scripts used during development. These were helpful for understanding UI patterns and device behaviors but are no longer needed in production.

**File Patterns:**
- `analyze_*.py` - UI analysis and pattern discovery
- `check_*.py` - Device state and configuration checks
- `debug_*.py` - Step-by-step debugging scripts
- `compare_*.py` - UI comparison across devices
- `collect_*.py` - Data collection and logging

**Why Archived:**
- Served their purpose during development phases 1-5
- UI patterns now documented in production code
- Replaced by verified_executor.py and ui_version_detector.py

### development/ (58+ files)
Experimental implementations and development iterations. Contains 40+ variants of NekoBox automation attempting to achieve reliable profile creation.

**Key File Patterns:**
- `nekobox_*_flow.py` - Various automation flow attempts
- `create_profile_*.py` - Profile creation variants
- `fix_*.py` - Bug fix attempts
- `*_e2e.py` - End-to-end test implementations
- `*_complete.py` - "Final" versions (that weren't final)

**The Winner:**
Only `profile_creator.py` (formerly `create_profile_with_autoconfirm.py`) achieved 100% success rate in Phase 6 testing. All other variants failed or had lower success rates.

**Why Archived:**
- Iterative development created many experimental files
- Only 1 out of 40+ variants succeeded
- Valuable learning history but not production-ready
- Should NOT be used - use profile_creator.py instead

### obsolete_tests/ (10 files)
Old test files that tested obsolete implementations or used outdated approaches.

**File Patterns:**
- `test_actual_menu.py` - Tested specific UI patterns no longer used
- `test_fixed_profile_creator.py` - Tested non-working variant
- `test_*_flow.py` - Tested obsolete flow implementations

**Why Archived:**
- Tests for code that no longer exists
- Replaced by tests in tests/nekobox/ and tests/laixi/
- Passing these tests didn't correlate with production success

## 🔍 How to Search Archives

If you need to reference old implementations:

```bash
# Search for specific patterns
grep -r "pattern" _archived/

# Find files related to specific feature
find _archived/ -name "*keyword*"

# View file that might have useful code
cat _archived/development/nekobox_some_variant.py
```

## ⚠️ Important Notes

1. **DO NOT Copy Code from Archives**
   - These implementations FAILED in production
   - Use profile_creator.py instead
   - If you need similar functionality, extend profile_creator.py

2. **Learning Value Only**
   - Good for understanding what didn't work
   - Shows evolution of the solution
   - Documents dead ends to avoid

3. **Not Maintained**
   - Code may have import errors after reorganization
   - No guarantees of functionality
   - Preserved "as-is" for reference

4. **Success Rate History**
   - Phase 1-5: Various attempts, all <100% success
   - Phase 6: profile_creator.py achieved 15/15 (100%)
   - See deployment_final_results.md for details

## 📈 Development Timeline

- **Phases 1-5**: Iterative development, created 92 files
- **Phase 6**: Testing identified profile_creator.py as the winner
- **Reorganization**: Archived 92 files, promoted 1 to production
- **Result**: 105 files → 3 in root, 18 in src/, 6 in tests/, 92 archived

## 🎯 Future Guideline

When solving similar automation problems:
1. ✅ Start with existing working code (profile_creator.py)
2. ✅ Extend rather than rewrite
3. ✅ Test at scale (15+ devices) before considering "complete"
4. ❌ Don't create 40 variants - iterate on one implementation
5. ❌ Don't assume it works - measure success rate
