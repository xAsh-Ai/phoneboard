# QUESTION_DETERMINE Phase - Implementation Roadmap

**Generated**: 2025-10-30
**Total Duration**: 40 minutes (35 if skipping Phase 8)
**Total Phases**: 9 (1 optional)

---

## Visual Execution Timeline

```
Phase 1 ━━━━━ 5min ━━━━━┐
                         ├──→ Phase 2 ━━━ 5min ━━━┐
Phase 1 ━━━━━━━━━━━━━━━━┤                         │
                         ├──→ Phase 3 ━ 10min ━━━┤
                         │                        ├──→ Phase 6 ━━ 5min ━━┐
                         ├──→ Phase 4 ━━━ 5min ━━┤                        │
                         │                        │                       │
                         └──→ Phase 5 ━━ 2min ━━━┘                       │
                                                                           │
Phase 8 (Optional) ━ 2min ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┤
                                                                           │
Phase 3 + Phase 6 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┤
                                                                           │
                           Phase 7 ━━━━━ 3min ━━━━━━━━━━━━━━━━━━━━━━━━━┤
                                                                           │
                                       Phase 9 ━━━━ 3min ━━━━━━━━━━━━━━━┘

TOTAL: 40 minutes (or 35 without Phase 8)
```

---

## Phase-by-Phase Roadmap

### ✅ Phase 1: Create Directory Structure (5 min) - FOUNDATION
**Dependencies**: None
**Risk**: 🟢 LOW
**Blocking**: Yes - all other phases depend on this

**Actions**:
1. Create `docs/` and 4 subdirectories
2. Create `screenshots/debug/`
3. Create `tools/scripts/`

**Success Criteria**:
- 7 directories exist
- No permission errors
- Structure verified

**Validation**:
```bash
ls -la docs/ docs/guides/ docs/reports/ docs/analysis/ docs/archive/ screenshots/debug/ tools/scripts/
```

**On Failure**: STOP - Cannot proceed without directory structure

---

### ✅ Phase 2: Move XML Dumps (5 min) - HIGH IMPACT
**Dependencies**: None (ui_dumps/ already exists)
**Risk**: 🟢 LOW
**Blocking**: No

**Actions**:
1. Move all `*.xml` files from root to `ui_dumps/`
2. Verify count (expect ~60 files)

**Success Criteria**:
- 0 XML files in root
- All XML in ui_dumps/
- No file loss

**Validation**:
```bash
find . -maxdepth 1 -name '*.xml' | wc -l  # expect 0
ls ui_dumps/*.xml | wc -l                  # expect 60+
```

**On Failure**: Rollback with `mv ui_dumps/*.xml ./`

**Impact**: Root directory -60 files (42% reduction)

---

### ✅ Phase 3: Move Markdown Docs (10 min) - HIGH IMPACT
**Dependencies**: Phase 1 (docs/ directories)
**Risk**: 🟡 MEDIUM (may need reference updates)
**Blocking**: Yes - Phase 7 depends on this

**Actions**:
1. Move 8 guides to `docs/guides/`
2. Move 8 reports to `docs/reports/`
3. Move 4 analysis docs to `docs/analysis/`
4. Move 20 archive docs to `docs/archive/`
5. Move 2 root-level docs to `docs/`

**Success Criteria**:
- Only 3 MD files in root (CLAUDE.md, README.md, CONTRIBUTING.md)
- All others categorized correctly
- File count matches plan

**Validation**:
```bash
find . -maxdepth 1 -name '*.md' | wc -l    # expect 3
ls docs/guides/*.md | wc -l                # expect 8
ls docs/reports/*.md | wc -l               # expect 8
```

**On Failure**: Move files back by category

**Impact**: Root directory -40 files (28% reduction)
**Note**: May break markdown links - verified in Phase 9

---

### ✅ Phase 4: Move Screenshots (5 min) - MEDIUM IMPACT
**Dependencies**: Phase 1 (screenshots/debug/)
**Risk**: 🟢 LOW
**Blocking**: No

**Actions**:
1. Move all `*.png` files from root to `screenshots/debug/`
2. Includes Korean filenames (`폰보드_*.png`)

**Success Criteria**:
- 0 PNG files in root
- All PNG in screenshots/debug/
- No file loss

**Validation**:
```bash
find . -maxdepth 1 -name '*.png' | wc -l   # expect 0
ls screenshots/debug/*.png | wc -l          # expect 15+
```

**On Failure**: Rollback with `mv screenshots/debug/*.png ./`

**Impact**: Root directory -15 files (10% reduction)

---

### ✅ Phase 5: Move Scripts & Data (2 min) - LOW IMPACT
**Dependencies**: Phase 1 (tools/scripts/)
**Risk**: 🟢 LOW
**Blocking**: No

**Actions**:
1. Move 2 `.bat` files to `tools/scripts/`
2. Move `proxy_test_results.json` to `03_output/`

**Success Criteria**:
- No .bat files in root
- Test data in output directory

**Validation**:
```bash
ls tools/scripts/*.bat                       # expect 2 files
ls 03_output/proxy_test_results.json        # expect 1 file
```

**On Failure**: Rollback by moving back

**Impact**: Root directory -3 files (2% reduction)

---

### ✅ Phase 6: Create INDEX.md Files (5 min) - NAVIGATION
**Dependencies**: Phase 3, Phase 4 (docs and screenshots moved)
**Risk**: 🟢 NONE (creating new files)
**Blocking**: No

**Actions**:
1. Create `docs/INDEX.md` (main catalog)
2. Create 4 category INDEX.md files (guides, reports, analysis, archive)
3. Create `screenshots/debug/INDEX.md`
4. Create `ui_dumps/README.md`

**Success Criteria**:
- All 7 files created
- Each contains proper listings
- Navigation instructions clear

**Validation**:
```bash
ls docs/INDEX.md docs/*/INDEX.md screenshots/debug/INDEX.md ui_dumps/README.md | wc -l  # expect 7
```

**On Failure**: Delete created files (safe - all new)

**Impact**: +7 files (documentation)
**Value**: Makes all files discoverable

---

### ✅ Phase 7: Update CLAUDE.md & README (3 min) - REFERENCES
**Dependencies**: Phase 3 (docs moved)
**Risk**: 🟢 LOW
**Blocking**: No

**Actions**:
1. Check if `README.md` exists
2. Rename `README_NEW.md` → `README.md` (if no conflict)
3. Add "Documentation Location" section to CLAUDE.md

**Success Criteria**:
- README.md is primary readme
- CLAUDE.md contains new file location info
- No duplicate READMEs

**Validation**:
```bash
ls README.md                                # expect exists
grep -q "Documentation Location" CLAUDE.md && echo "OK"
```

**On Failure**: Revert CLAUDE.md changes, rename README back

**Impact**: +1 section in CLAUDE.md, -1 file (README rename)

---

### ⭕ Phase 8: Clean Temp Files (2 min) - OPTIONAL CLEANUP
**Dependencies**: None
**Risk**: 🟢 NONE (temp files)
**Blocking**: No
**Skippable**: YES

**Actions**:
1. Delete `all_imports.txt`
2. Delete `all_python_files.txt`
3. Delete `ip.txt`
4. Delete `root_files.txt`
5. Delete `nul`
6. Delete `laixi_wsapi_demo.zip` (directory exists)

**Success Criteria**:
- Files deleted
- Continue even if some fail (locked files)

**Validation**:
```bash
! ls all_imports.txt ip.txt root_files.txt 2>/dev/null
```

**On Failure**: Report but continue

**Impact**: Root directory -6 files (4% reduction)
**Note**: Can skip this phase entirely if desired

---

### ✅ Phase 9: Verify No Broken Links (3 min) - FINAL CHECK
**Dependencies**: Phase 3 (docs moved), Phase 7 (references updated)
**Risk**: 🟢 NONE (verification only)
**Blocking**: No

**Actions**:
1. Grep all markdown files for relative links
2. Verify each linked file exists
3. Report any broken links

**Success Criteria**:
- All links verified
- 0 broken links found
- Clear report generated

**Validation**:
```bash
# Custom link checker (to be implemented)
find docs/ -name '*.md' -exec grep -H '\[.*\](.*\.md)' {} \;
```

**On Failure**: Report issues for manual fix

**Impact**: None (verification only)
**Value**: Confirms successful reorganization

---

## Dependency Graph

```
Phase 1 (Create Dirs)
  ├──→ Phase 2 (XML) ────────┐
  ├──→ Phase 3 (Markdown) ───┤
  │      └──→ Phase 6 (INDEX)│
  │      └──→ Phase 7 (Update)
  │             └──→ Phase 9 (Verify)
  ├──→ Phase 4 (Screenshots)─┤
  │      └──→ Phase 6 (INDEX)│
  └──→ Phase 5 (Scripts) ────┘

Phase 8 (Optional) ─────────── (No dependencies)
```

---

## Critical Path

**Longest Sequence**: Phase 1 → Phase 3 → Phase 7 → Phase 9
**Duration**: 5 + 10 + 3 + 3 = **21 minutes**

**Parallelizable Operations**:
- Phase 2 (XML) and Phase 4 (PNG) can run simultaneously after Phase 1
- Phase 5 (Scripts) independent
- Phase 8 (Cleanup) independent

**Potential Time Savings**: ~7 minutes if parallelized

---

## Risk Heatmap

```
Phase 1: 🟢 LOW       (Empty directory creation)
Phase 2: 🟢 LOW       (Read-only debug files)
Phase 3: 🟡 MEDIUM    (May affect references)
Phase 4: 🟢 LOW       (Read-only images)
Phase 5: 🟢 LOW       (Small count, simple moves)
Phase 6: 🟢 NONE      (New file creation)
Phase 7: 🟢 LOW       (Documentation update)
Phase 8: 🟢 NONE      (Temp file deletion)
Phase 9: 🟢 NONE      (Verification only)
```

**Overall Risk**: 🟢 **LOW** (only 1 medium-risk phase)

---

## Checkpoints & Validation Points

```
START
  │
  ├─ Checkpoint 1: After Phase 1
  │  └─ Verify: All directories created
  │
  ├─ Checkpoint 2: After Phase 2-5 (File Moves)
  │  └─ Verify: File counts match expectations
  │
  ├─ Checkpoint 3: After Phase 6 (INDEX Creation)
  │  └─ Verify: All catalogs exist
  │
  ├─ Checkpoint 4: After Phase 7 (Updates)
  │  └─ Verify: References correct
  │
  └─ FINAL: After Phase 9 (Verification)
     └─ Verify: All success criteria met
```

---

## Rollback Points

**Per-Phase Rollback**:
- Phase 2: `mv ui_dumps/*.xml ./`
- Phase 3: `mv docs/**/*.md ./`
- Phase 4: `mv screenshots/debug/*.png ./`
- Phase 5: `mv tools/scripts/*.bat ./ && mv 03_output/proxy_test_results.json ./`
- Phase 6: `rm docs/INDEX.md docs/*/INDEX.md screenshots/debug/INDEX.md ui_dumps/README.md`
- Phase 7: `git checkout CLAUDE.md && mv README.md README_NEW.md`
- Phase 8: Not applicable (files deleted)
- Phase 9: Not applicable (verification only)

**Complete Rollback**:
```bash
git reset --hard HEAD  # If git repo exists
# OR manually undo each phase in reverse order (9 → 1)
```

---

## Success Metrics Dashboard

| Metric | Before | After | Target | Status |
|--------|--------|-------|--------|--------|
| **Root File Count** | 140+ | TBD | 8-12 | ⏳ |
| **XML in Root** | 60+ | TBD | 0 | ⏳ |
| **MD in Root** | 40+ | TBD | 3 | ⏳ |
| **PNG in Root** | 15+ | TBD | 0 | ⏳ |
| **Docs Organized** | 0% | TBD | 100% | ⏳ |
| **INDEX Files** | 0 | TBD | 7 | ⏳ |
| **Broken Links** | ? | TBD | 0 | ⏳ |

---

## Execution Commands Quick Reference

### Phase 1 - Create Directories
```bash
mkdir -p docs/{guides,reports,analysis,archive}
mkdir -p screenshots/debug
mkdir -p tools/scripts
```

### Phase 2 - Move XML
```bash
mv *.xml ui_dumps/ 2>/dev/null || echo "No XML files or already moved"
```

### Phase 3 - Move Markdown (selective)
```bash
# Guides
mv AGENTS.md EASY_GUIDE.md GUI_README.md LAIXI_INTEGRATION_GUIDE.md docs/guides/
# ... (specific files per category)
```

### Phase 4 - Move Screenshots
```bash
mv *.png screenshots/debug/
```

### Phase 5 - Move Scripts
```bash
mv *.bat tools/scripts/
mv proxy_test_results.json 03_output/
```

### Phase 7 - Rename README
```bash
mv README_NEW.md README.md
```

### Phase 8 - Clean Temps
```bash
rm -f all_imports.txt all_python_files.txt ip.txt root_files.txt nul laixi_wsapi_demo.zip
```

---

**IMPLEMENTATION READY**: All phases documented, validated, and ready for execution.
