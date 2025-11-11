# NekoBox Deployment Index

## 📁 Folder Purpose
Parallel and batch deployment orchestration for NekoBox profiles across 60-100 devices. Handles concurrent operations, error recovery, and deployment verification.

## 📄 File List

### parallel_deployer.py
- **Purpose**: Deploy profiles to multiple devices concurrently using ThreadPoolExecutor
- **Key Classes**: AutoParallelDeployer
- **Dependencies**: ..profile_creator (RobustNekoBoxAutomation)
- **Max Workers**: 5 concurrent deployments
- **Status**: PRODUCTION - Tested with 15 devices

### batch_deployer.py
- **Purpose**: Sequential batch deployment with detailed logging
- **Key Classes**: BatchNekoBoxDeployment
- **Dependencies**: ..profile_creator, src.utils.safe_confirm_handler
- **Use Case**: When parallelization causes issues or detailed logs needed
- **Status**: PRODUCTION

### deploy_all_devices.py
- **Purpose**: High-level deployment coordinator
- **Dependencies**: To be documented
- **Status**: To be reviewed

### parallel_deploy_all.py
- **Purpose**: Alternative parallel deployment implementation
- **Dependencies**: To be documented
- **Status**: To be reviewed

## 📝 Addition Guidelines

**Before Adding Deployment Scripts:**
1. Check if parallel_deployer.py or batch_deployer.py can be extended
2. Deployment scripts should use profile_creator.py (NOT create new variants)
3. Always include error handling and rollback strategies
4. Document max concurrency limits and device compatibility

**Testing Requirements:**
- Test with 1 device first
- Then 5 devices in parallel
- Full scale test with 15+ devices
- Document success rate in deployment_final_results.md

## 🔧 Configuration
- Max workers: 5 (optimal for 16-device USB hub)
- Profile config: server, port, username, password
- Timeout per device: ~235 seconds (~4 minutes)
- Expected success rate: ≥93% (15/15 target: 100%)
