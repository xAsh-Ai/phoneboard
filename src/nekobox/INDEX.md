# NekoBox Automation Index

## 📁 Folder Purpose
Core NekoBox VPN profile management and automation. Handles SOCKS5 profile creation, device deployment, and maintenance operations for 60-100 Android devices.

## 📄 File List

### profile_creator.py (CRITICAL - 100% Success Rate)
- **Purpose**: Create NekoBox SOCKS5 profiles with auto-confirm handling
- **Key Classes**: RobustNekoBoxAutomation, SafeConfirmHandler integration
- **Phase 6 Result**: 15/15 devices (100% success rate)
- **Dependencies**: src.utils.safe_confirm_handler
- **Used By**: deployment/parallel_deployer.py, deployment/batch_deployer.py
- **Status**: PRODUCTION - DO NOT MODIFY without thorough testing

### deployment/ (Subdirectory)
Contains parallel and batch deployment scripts for multi-device operations
- **parallel_deployer.py**: Concurrent deployment to multiple devices
- **batch_deployer.py**: Sequential batch deployment with error recovery
See [deployment/INDEX.md](deployment/INDEX.md) for details

### maintenance/ (Subdirectory)
Device verification and data management operations
- **verify_nekobox_profile.py**: Profile verification and validation
- **clear_nekobox_data.py**: Clean app data for fresh deployment
See [maintenance/INDEX.md](maintenance/INDEX.md) for details

### Other Files in This Directory
- **hybrid_nekobox_profile_creator.py**: Alternative implementation (experimental)
- **install_nekobox_all_devices.py**: APK installation automation
- **nekobox_downloader.py**: APK download utilities
- **ui_version_detector.py**: Detect UI variations across devices
- **verified_executor.py**: Execution verification framework

## 📝 Addition Guidelines

**Before Adding New Files Here:**
1. Check if functionality already exists in profile_creator.py
2. Consider if it belongs in deployment/ or maintenance/ subdirectories
3. Document dependencies and used-by relationships
4. Add entry to this INDEX.md

**Naming Conventions:**
- Core automation: `{function}_automation.py`
- Utilities: `{function}_helper.py` or `{function}_utils.py`
- Profiles/Configs: `{name}_profile_creator.py`

## ⚠️ Critical Notes
- **profile_creator.py** is the ONLY file with 100% success rate
- DO NOT create new variants without consulting deployment_final_results.md
- All 92 obsolete variants have been archived to _archived/development/
- Use this file for all new profile creation features
