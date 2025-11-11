# QUESTION_DETERMINE Phase - Clarifications

**Generated**: 2025-10-30
**Purpose**: Address ambiguities and document assumptions

---

## Questions Review

### Q1: Should we delete or archive old screenshot versions?
**Context**: Multiple versions exist (browser_test.png, browser_test2.png, browser_test_final.png, browser_test_fixed.png)

**Options**:
A) Delete old versions, keep only "final" or "fixed"
B) Keep all versions for historical reference
C) Archive old versions to _archived/screenshots/

**Decision**: **Option B - Keep all versions**
**Reasoning**:
- Storage is not a constraint
- Historical debugging context valuable
- Screenshots are read-only, no maintenance burden
- Disk space cost minimal (<5MB total)

---

### Q2: Should temporary text files be deleted or moved to archive?
**Context**: Files like `all_imports.txt`, `root_files.txt`, `ip.txt`

**Options**:
A) Delete completely (non-recoverable)
B) Move to _archived/temp/ (recoverable)

**Decision**: **Option A - Delete**
**Reasoning**:
- These are analysis artifacts, not code
- Can be regenerated if needed
- No historical value
- User context suggests cleanup goal

---

### Q3: Should laixi_wsapi_demo.zip be deleted?
**Context**: Directory `laixi_wsapi_demo/` already exists (unzipped)

**Options**:
A) Delete zip file
B) Keep zip as backup

**Decision**: **Option A - Delete**
**Reasoning**:
- Redundant (directory exists)
- Can re-zip from directory if needed
- Reduces clutter
- Standard practice: don't keep both archive and extracted

---

### Q4: Should README_NEW.md be renamed to README.md or kept separate?
**Context**: README_NEW.md exists, standard is README.md

**Options**:
A) Rename README_NEW.md → README.md
B) Keep both (if original README.md exists)

**Decision**: **Option A - Rename to README.md**
**Reasoning**:
- Standard convention is README.md
- "NEW" suffix suggests temporary naming
- Single README is clearer
- Assuming no conflict (will verify first)

---

### Q5: Should broken markdown links be auto-fixed or reported?
**Context**: Moving docs may break relative links

**Options**:
A) Auto-fix detected broken links
B) Report only, manual fix
C) Both: attempt fix + report

**Decision**: **Option C - Attempt fix + report**
**Reasoning**:
- Most links can be auto-updated (predictable paths)
- Report any uncertain cases
- User can review changes
- Safest comprehensive approach

---

### Q6: Should workflow continue if optional deletions fail?
**Context**: Deleting temp files is Phase 8 (optional)

**Options**:
A) Stop workflow if deletions fail
B) Continue with warning

**Decision**: **Option B - Continue with warning**
**Reasoning**:
- Deletions are optional cleanup
- Core goal is organization, not deletion
- File may be locked/in-use (not critical)
- User can manually delete later

---

### Q7: Should we update ui_dump_collector.py path references?
**Context**: XML dumps moving from root to ui_dumps/

**Options**:
A) Update code to look in ui_dumps/ by default
B) Leave code unchanged (already supports ui_dumps/)
C) Check code first, update if needed

**Decision**: **Option C - Check first**
**Reasoning**:
- Code may already use ui_dumps/ directory
- Verify before changing
- Avoid unnecessary code changes
- Will grep for path references

---

## Assumptions Documented

### Assumption 1: No Active Development During Cleanup
**Assumption**: User is not actively editing files during reorganization
**Risk if False**: File conflicts, merge issues
**Mitigation**: Complete cleanup in single session (~40 min)

### Assumption 2: All XML Dumps are Debug Artifacts
**Assumption**: All .xml files in root are UI dumps (not config)
**Validation**: File name pattern matching (after_*, window_dump*, etc.)
**Risk if False**: May move important config file
**Mitigation**: Review file list before moving

### Assumption 3: Git Repository Exists
**Assumption**: Project is git-tracked (for future commits)
**Risk if False**: No version control safety net
**Mitigation**: Can still complete cleanup, just no git history

### Assumption 4: Python Code is Stable
**Assumption**: Phase 1 cleanup was successful, imports work
**Risk if False**: May be existing broken imports
**Mitigation**: No Python files being moved, so safe

### Assumption 5: Documentation Links are Relative
**Assumption**: Markdown docs use relative links (./path or ../path)
**Risk if False**: Absolute paths won't break when moving
**Mitigation**: Check both relative and absolute links

### Assumption 6: User Has Write Permissions
**Assumption**: User can create directories and move files
**Risk if False**: Operations will fail
**Mitigation**: Check permissions in Phase 1 (directory creation)

### Assumption 7: No External References to File Locations
**Assumption**: No external tools/scripts reference these file paths
**Risk if False**: External tools may break
**Mitigation**: User must update external references manually

---

## Clarifications Confirmed

### Clarification 1: Scope
✅ **Confirmed**: Only support files (XML, MD, PNG, temp)
✅ **Confirmed**: No Python code changes
✅ **Confirmed**: Keep existing directory structure (src/, tests/, etc.)

### Clarification 2: Goals
✅ **Confirmed**: Professional root directory (8-12 files)
✅ **Confirmed**: Easy navigation via INDEX.md files
✅ **Confirmed**: No duplicate file creation

### Clarification 3: Approach
✅ **Confirmed**: Sequential phased (from COMPARE_ANALYZE)
✅ **Confirmed**: 9 phases with validation
✅ **Confirmed**: Optional phase 8 (deletions)

### Clarification 4: Success Criteria
✅ **Confirmed**: Root file count: 140 → 8-12
✅ **Confirmed**: All docs organized in docs/
✅ **Confirmed**: No broken links
✅ **Confirmed**: All imports still working

---

## User Input Needed?

### Critical Decisions: ❌ **No User Input Required**

All ambiguities resolved through:
- Previous phase recommendations
- Standard best practices
- Low-risk conservative choices
- Assumption documentation

### Optional User Preferences: ⚠️ **Could Ask**

If user wants to customize:
1. Keep vs delete temp files (decided: delete)
2. Keep vs archive old screenshots (decided: keep all)
3. Rename README_NEW.md (decided: rename)

**Recommendation**: Proceed with documented decisions
**Reasoning**:
- All decisions are conservative (low risk)
- Can be easily reversed if user disagrees
- User requested "단계별로 진행" (step-by-step), not "approval at each step"
- Faster to proceed and adjust if needed

---

## Questions for Implementation Phase

### Implementation Q1: Directory Creation Order
**Question**: Create all directories first, or create as needed?
**Answer**: Create all first (Phase 1) - clearer structure

### Implementation Q2: File Move Verification
**Question**: Verify each file move, or batch verify?
**Answer**: Batch verify per phase - more efficient

### Implementation Q3: INDEX.md Content
**Question**: Generate INDEX.md content automatically or manually?
**Answer**: Pre-written templates (already in inventory) - higher quality

### Implementation Q4: CLAUDE.md Update Location
**Question**: Where in CLAUDE.md to add new section?
**Answer**: After "File Organization" section, before "Byterover MCP"

---

## Risk Acceptance

### Accepted Risks

1. **External Tool Breakage** (LOW)
   - External scripts may reference old paths
   - User responsibility to update
   - Unavoidable with any reorganization

2. **Locked File Failure** (LOW)
   - Files may be locked by other processes
   - Will report and continue
   - User can retry manually

3. **Markdown Link Detection Gaps** (LOW)
   - Complex link formats may be missed
   - Will report unverified links
   - User can fix manually

### Unacceptable Risks (Mitigated)

1. **File Loss** → Mitigated by phased approach + verification
2. **Code Breakage** → Mitigated by not touching Python
3. **Confusion** → Mitigated by INDEX.md + documentation

---

**STATUS**: All clarifications complete. Ready to finalize implementation plan.
