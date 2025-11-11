# NekoBox Maintenance Index

## 📁 Folder Purpose
Device maintenance, verification, and troubleshooting operations for NekoBox profiles. Handles profile validation, data cleanup, and diagnostic operations.

## 📄 File List

### verify_nekobox_profile.py
- **Purpose**: Verify NekoBox profile configuration and connectivity
- **Key Functions**: Profile validation, SOCKS5 connection testing
- **Use Case**: Post-deployment verification, troubleshooting
- **Status**: PRODUCTION

### clear_nekobox_data.py
- **Purpose**: Clear NekoBox app data for clean reinstallation
- **Key Functions**: App data removal, settings reset
- **Use Case**: Reset device to clean state before redeployment
- **Status**: PRODUCTION
- **Warning**: Destructive operation - backs up data before clearing

## 📝 Addition Guidelines

**Before Adding Maintenance Scripts:**
1. Consider if operation should be in deployment/ (proactive) vs maintenance/ (reactive)
2. All operations should be reversible or have backups
3. Include detailed logging for troubleshooting
4. Test on single device before batch operations

**Naming Conventions:**
- Verification: `verify_{what}.py`
- Cleanup: `clear_{what}.py` or `reset_{what}.py`
- Diagnostics: `diagnose_{what}.py` or `check_{what}.py`

## ⚠️ Safety Guidelines
- Always test destructive operations on test device first
- Provide --dry-run flag for preview mode
- Log all changes for audit trail
- Include rollback procedures in documentation
